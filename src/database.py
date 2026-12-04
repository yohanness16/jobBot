from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import aiosqlite

from src.classifier import user_matches_job
from src.models import ClassifiedJob, UserProfile


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class Database:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self._conn: Optional[aiosqlite.Connection] = None

    async def connect(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = await aiosqlite.connect(self.db_path)
        self._conn.row_factory = aiosqlite.Row
        await self._conn.execute("PRAGMA journal_mode=WAL;")
        await self._conn.execute("PRAGMA foreign_keys=ON;")
        await self._create_schema()

    async def close(self) -> None:
        if self._conn:
            await self._conn.close()
            self._conn = None

    @property
    def conn(self) -> aiosqlite.Connection:
        if self._conn is None:
            raise RuntimeError("Database is not connected. Call await db.connect() first.")
        return self._conn

    async def _create_schema(self) -> None:
        await self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                channel_username TEXT NOT NULL,
                channel_label TEXT NOT NULL,
                message_id INTEGER NOT NULL,
                post_url TEXT NOT NULL,
                content_hash TEXT NOT NULL UNIQUE,
                raw_text TEXT NOT NULL,
                title TEXT NOT NULL,
                department TEXT NOT NULL,
                experience_level TEXT NOT NULL,
                min_years INTEGER,
                requirements_json TEXT NOT NULL,
                skills_json TEXT NOT NULL,
                location TEXT,
                deadline TEXT,
                posted_at TEXT NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE(channel_username, message_id)
            );

            CREATE INDEX IF NOT EXISTS idx_jobs_department ON jobs(department);
            CREATE INDEX IF NOT EXISTS idx_jobs_created_at ON jobs(created_at DESC);

            CREATE TABLE IF NOT EXISTS users (
                telegram_id INTEGER PRIMARY KEY,
                username TEXT,
                full_name TEXT NOT NULL,
                departments_json TEXT NOT NULL DEFAULT '[]',
                experience_level TEXT NOT NULL DEFAULT 'Any',
                keywords_json TEXT NOT NULL DEFAULT '[]',
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS deliveries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                job_id INTEGER NOT NULL,
                delivered_at TEXT NOT NULL,
                UNIQUE(user_id, job_id),
                FOREIGN KEY (user_id) REFERENCES users(telegram_id) ON DELETE CASCADE,
                FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS channel_state (
                channel_username TEXT PRIMARY KEY,
                last_message_id INTEGER NOT NULL,
                last_scraped_at TEXT NOT NULL
            );
            """
        )
        await self.conn.commit()

    # ---------- Channel state ----------

    async def get_last_message_id(self, channel_username: str) -> Optional[int]:
        async with self.conn.execute(
            "SELECT last_message_id FROM channel_state WHERE channel_username = ?",
            (channel_username,),
        ) as cur:
            row = await cur.fetchone()
            return int(row["last_message_id"]) if row else None

    async def update_last_message_id(self, channel_username: str, last_message_id: int) -> None:
        await self.conn.execute(
            """
            INSERT INTO channel_state (channel_username, last_message_id, last_scraped_at)
            VALUES (?, ?, ?)
            ON CONFLICT(channel_username) DO UPDATE SET
                last_message_id = MAX(channel_state.last_message_id, excluded.last_message_id),
                last_scraped_at = excluded.last_scraped_at
            """,
            (channel_username, last_message_id, _utc_now()),
        )
        await self.conn.commit()

    # ---------- Jobs ----------

    async def save_job(self, job: ClassifiedJob) -> Optional[int]:
        """Insert a job if neither (channel, message_id) nor content_hash already exists."""
        try:
            cur = await self.conn.execute(
                """
                INSERT INTO jobs (
                    channel_username, channel_label, message_id, post_url, content_hash,
                    raw_text, title, department, experience_level, min_years,
                    requirements_json, skills_json, location, deadline, posted_at, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    job.channel_username,
                    job.channel_label,
                    job.message_id,
                    job.post_url,
                    job.content_hash,
                    job.raw_text,
                    job.title,
                    job.department,
                    job.experience_level,
                    job.min_years,
                    json.dumps(job.requirements, ensure_ascii=False),
                    json.dumps(job.skills, ensure_ascii=False),
                    job.location,
                    job.deadline,
                    job.posted_at,
                    _utc_now(),
                ),
            )
            await self.conn.commit()
            job.job_id = cur.lastrowid
            return job.job_id
        except aiosqlite.IntegrityError:
            return None

    def _row_to_job(self, row: aiosqlite.Row) -> ClassifiedJob:
        return ClassifiedJob(
            job_id=int(row["id"]),
            channel_username=row["channel_username"],
            channel_label=row["channel_label"],
            message_id=int(row["message_id"]),
            post_url=row["post_url"],
            content_hash=row["content_hash"],
            raw_text=row["raw_text"],
            title=row["title"],
            department=row["department"],
            experience_level=row["experience_level"],
            min_years=row["min_years"],
            requirements=json.loads(row["requirements_json"]),
            skills=json.loads(row["skills_json"]),
            location=row["location"],
            deadline=row["deadline"],
            posted_at=row["posted_at"],
        )

    async def search_jobs(
        self,
        query: str,
        departments: Optional[list[str]] = None,
        limit: int = 5,
    ) -> list[ClassifiedJob]:
        like = f"%{query.strip()}%"
        sql = """
            SELECT * FROM jobs
            WHERE (title LIKE ? OR raw_text LIKE ? OR skills_json LIKE ? OR department LIKE ?)
        """
        params: list[object] = [like, like, like, like]
        if departments:
            placeholders = ",".join("?" for _ in departments)
            sql += f" AND department IN ({placeholders})"
            params.extend(departments)
        sql += " ORDER BY id DESC LIMIT ?"
        params.append(limit)

        async with self.conn.execute(sql, params) as cur:
            rows = await cur.fetchall()
            return [self._row_to_job(r) for r in rows]

    async def list_jobs(
        self,
        department: Optional[str] = None,
        experience_level: Optional[str] = None,
        query: Optional[str] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[ClassifiedJob], int]:
        """Paginated job listing with optional department, experience, and search filters for the HTML job board."""
        where_clauses: list[str] = []
        params: list[object] = []

        if department:
            where_clauses.append("department = ?")
            params.append(department)
        if experience_level:
            where_clauses.append("experience_level = ?")
            params.append(experience_level)
        if query:
            like = f"%{query.strip()}%"
            where_clauses.append("(title LIKE ? OR raw_text LIKE ? OR skills_json LIKE ? OR department LIKE ?)")
            params.extend([like, like, like, like])

        where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

        async with self.conn.execute(f"SELECT COUNT(*) AS cnt FROM jobs {where_sql}", params) as cur:
            row = await cur.fetchone()
            total = int(row["cnt"]) if row else 0

        async with self.conn.execute(
            f"SELECT * FROM jobs {where_sql} ORDER BY id DESC LIMIT ? OFFSET ?",
            [*params, limit, offset],
        ) as cur:
            rows = await cur.fetchall()
            return [self._row_to_job(r) for r in rows], total

    async def get_department_counts(self) -> dict[str, int]:
        async with self.conn.execute(
            "SELECT department, COUNT(*) AS cnt FROM jobs GROUP BY department"
        ) as cur:
            rows = await cur.fetchall()
            return {str(r["department"]): int(r["cnt"]) for r in rows}

    async def get_latest_jobs_for_user(self, user: UserProfile, limit: int = 5) -> list[ClassifiedJob]:
        async with self.conn.execute("SELECT * FROM jobs ORDER BY id DESC LIMIT 100") as cur:
            rows = await cur.fetchall()
        matched: list[ClassifiedJob] = []
        for row in rows:
            job = self._row_to_job(row)
            if user_matches_job(user, job):
                matched.append(job)
                if len(matched) >= limit:
                    break
        return matched

    async def count_jobs(self) -> int:
        async with self.conn.execute("SELECT COUNT(*) AS cnt FROM jobs") as cur:
            row = await cur.fetchone()
            return int(row["cnt"]) if row else 0

    # ---------- Users ----------

    async def upsert_user(self, telegram_id: int, username: Optional[str], full_name: str) -> UserProfile:
        now = _utc_now()
        await self.conn.execute(
            """
            INSERT INTO users (telegram_id, username, full_name, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(telegram_id) DO UPDATE SET
                username = excluded.username,
                full_name = excluded.full_name,
                updated_at = excluded.updated_at
            """,
            (telegram_id, username, full_name, now, now),
        )
        await self.conn.commit()
        user = await self.get_user(telegram_id)
        assert user is not None
        return user

    async def get_user(self, telegram_id: int) -> Optional[UserProfile]:
        async with self.conn.execute(
            "SELECT * FROM users WHERE telegram_id = ?",
            (telegram_id,),
        ) as cur:
            row = await cur.fetchone()
            return self._row_to_user(row) if row else None

    async def get_active_users(self) -> list[UserProfile]:
        async with self.conn.execute("SELECT * FROM users WHERE is_active = 1") as cur:
            rows = await cur.fetchall()
            return [self._row_to_user(r) for r in rows]

    async def update_user_departments(self, telegram_id: int, departments: list[str]) -> None:
        await self.conn.execute(
            "UPDATE users SET departments_json = ?, updated_at = ? WHERE telegram_id = ?",
            (json.dumps(departments, ensure_ascii=False), _utc_now(), telegram_id),
        )
        await self.conn.commit()

    async def update_user_experience(self, telegram_id: int, experience_level: str) -> None:
        await self.conn.execute(
            "UPDATE users SET experience_level = ?, updated_at = ? WHERE telegram_id = ?",
            (experience_level, _utc_now(), telegram_id),
        )
        await self.conn.commit()

    async def update_user_keywords(self, telegram_id: int, keywords: list[str]) -> None:
        await self.conn.execute(
            "UPDATE users SET keywords_json = ?, updated_at = ? WHERE telegram_id = ?",
            (json.dumps(keywords, ensure_ascii=False), _utc_now(), telegram_id),
        )
        await self.conn.commit()

    async def set_user_active(self, telegram_id: int, is_active: bool) -> None:
        await self.conn.execute(
            "UPDATE users SET is_active = ?, updated_at = ? WHERE telegram_id = ?",
            (1 if is_active else 0, _utc_now(), telegram_id),
        )
        await self.conn.commit()

    def _row_to_user(self, row: aiosqlite.Row) -> UserProfile:
        return UserProfile(
            telegram_id=int(row["telegram_id"]),
            username=row["username"],
            full_name=row["full_name"],
            departments=json.loads(row["departments_json"]),
            experience_level=row["experience_level"],
            keywords=json.loads(row["keywords_json"]),
            is_active=bool(row["is_active"]),
        )

    # ---------- Deliveries ----------

    async def has_been_delivered(self, user_id: int, job_id: int) -> bool:
        async with self.conn.execute(
            "SELECT 1 FROM deliveries WHERE user_id = ? AND job_id = ?",
            (user_id, job_id),
        ) as cur:
            return (await cur.fetchone()) is not None

    async def record_delivery(self, user_id: int, job_id: int) -> None:
        await self.conn.execute(
            "INSERT OR IGNORE INTO deliveries (user_id, job_id, delivered_at) VALUES (?, ?, ?)",
            (user_id, job_id, _utc_now()),
        )
        await self.conn.commit()
