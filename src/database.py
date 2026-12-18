from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from src.classifier import user_matches_job
from src.models import ClassifiedJob, UserProfile

logger = logging.getLogger(__name__)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _normalize_pg_url(url: str) -> str:
    url = url.strip()
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://") :]
    return url


class Database:
    """Dual-backend async database: uses Supabase/PostgreSQL when DATABASE_URL is set, else local SQLite."""

    def __init__(self, db_path: Path, database_url: str = "") -> None:
        self.db_path = db_path
        self.database_url = _normalize_pg_url(database_url) if database_url else ""
        self.is_postgres = bool(self.database_url)
        self._sqlite_conn: Any = None
        self._pg_pool: Any = None

    async def connect(self) -> None:
        if self.is_postgres:
            import asyncpg

            # statement_cache_size=0 ensures compatibility with Supabase Transaction & Session Poolers
            self._pg_pool = await asyncpg.create_pool(
                dsn=self.database_url,
                min_size=1,
                max_size=5,
                statement_cache_size=0,
            )
            logger.info("Connected to PostgreSQL (Supabase) database.")
            await self._create_postgres_schema()
        else:
            import aiosqlite

            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            self._sqlite_conn = await aiosqlite.connect(self.db_path)
            self._sqlite_conn.row_factory = aiosqlite.Row
            await self._sqlite_conn.execute("PRAGMA journal_mode=WAL;")
            await self._sqlite_conn.execute("PRAGMA foreign_keys=ON;")
            logger.info("Connected to local SQLite database at %s.", self.db_path)
            await self._create_sqlite_schema()

    async def close(self) -> None:
        if self._pg_pool is not None:
            await self._pg_pool.close()
            self._pg_pool = None
        if self._sqlite_conn is not None:
            await self._sqlite_conn.close()
            self._sqlite_conn = None

    async def _create_sqlite_schema(self) -> None:
        await self._sqlite_conn.executescript(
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
                apply_url TEXT,
                is_remote INTEGER NOT NULL DEFAULT 0,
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

            CREATE TABLE IF NOT EXISTS channel_deliveries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                channel_username TEXT NOT NULL,
                job_id INTEGER NOT NULL,
                delivered_at TEXT NOT NULL,
                UNIQUE(channel_username, job_id),
                FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS user_cvs (
                telegram_id INTEGER PRIMARY KEY,
                template TEXT NOT NULL DEFAULT 'ats_classic',
                cv_json TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            """
        )
        # Idempotent migrations for existing SQLite DBs
        async with self._sqlite_conn.execute("PRAGMA table_info(jobs)") as cur:
            cols = {row["name"] for row in await cur.fetchall()}
        if "apply_url" not in cols:
            await self._sqlite_conn.execute("ALTER TABLE jobs ADD COLUMN apply_url TEXT")
        if "is_remote" not in cols:
            await self._sqlite_conn.execute("ALTER TABLE jobs ADD COLUMN is_remote INTEGER NOT NULL DEFAULT 0")
        await self._sqlite_conn.commit()

    async def _create_postgres_schema(self) -> None:
        statements = [
            """
            CREATE TABLE IF NOT EXISTS jobs (
                id BIGSERIAL PRIMARY KEY,
                channel_username TEXT NOT NULL,
                channel_label TEXT NOT NULL,
                message_id BIGINT NOT NULL,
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
                apply_url TEXT,
                is_remote INTEGER NOT NULL DEFAULT 0,
                UNIQUE(channel_username, message_id)
            )
            """,
            "ALTER TABLE jobs ADD COLUMN IF NOT EXISTS apply_url TEXT",
            "ALTER TABLE jobs ADD COLUMN IF NOT EXISTS is_remote INTEGER NOT NULL DEFAULT 0",
            "CREATE INDEX IF NOT EXISTS idx_jobs_department ON jobs(department)",
            "CREATE INDEX IF NOT EXISTS idx_jobs_created_at ON jobs(created_at DESC)",
            """
            CREATE TABLE IF NOT EXISTS users (
                telegram_id BIGINT PRIMARY KEY,
                username TEXT,
                full_name TEXT NOT NULL,
                departments_json TEXT NOT NULL DEFAULT '[]',
                experience_level TEXT NOT NULL DEFAULT 'Any',
                keywords_json TEXT NOT NULL DEFAULT '[]',
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS deliveries (
                id BIGSERIAL PRIMARY KEY,
                user_id BIGINT NOT NULL REFERENCES users(telegram_id) ON DELETE CASCADE,
                job_id BIGINT NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
                delivered_at TEXT NOT NULL,
                UNIQUE(user_id, job_id)
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS channel_state (
                channel_username TEXT PRIMARY KEY,
                last_message_id BIGINT NOT NULL,
                last_scraped_at TEXT NOT NULL
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS channel_deliveries (
                id BIGSERIAL PRIMARY KEY,
                channel_username TEXT NOT NULL,
                job_id BIGINT NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
                delivered_at TEXT NOT NULL,
                UNIQUE(channel_username, job_id)
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS user_cvs (
                telegram_id BIGINT PRIMARY KEY,
                template TEXT NOT NULL DEFAULT 'ats_classic',
                cv_json TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """,
        ]
        async with self._pg_pool.acquire() as conn:
            for stmt in statements:
                await conn.execute(stmt)

    # ---------- Channel state ----------

    async def get_last_message_id(self, channel_username: str) -> Optional[int]:
        if self.is_postgres:
            async with self._pg_pool.acquire() as conn:
                val = await conn.fetchval(
                    "SELECT last_message_id FROM channel_state WHERE channel_username = $1",
                    channel_username,
                )
                return int(val) if val is not None else None

        async with self._sqlite_conn.execute(
            "SELECT last_message_id FROM channel_state WHERE channel_username = ?",
            (channel_username,),
        ) as cur:
            row = await cur.fetchone()
            return int(row["last_message_id"]) if row else None

    async def update_last_message_id(self, channel_username: str, last_message_id: int) -> None:
        now = _utc_now()
        if self.is_postgres:
            async with self._pg_pool.acquire() as conn:
                await conn.execute(
                    """
                    INSERT INTO channel_state (channel_username, last_message_id, last_scraped_at)
                    VALUES ($1, $2, $3)
                    ON CONFLICT(channel_username) DO UPDATE SET
                        last_message_id = GREATEST(channel_state.last_message_id, EXCLUDED.last_message_id),
                        last_scraped_at = EXCLUDED.last_scraped_at
                    """,
                    channel_username,
                    last_message_id,
                    now,
                )
            return

        await self._sqlite_conn.execute(
            """
            INSERT INTO channel_state (channel_username, last_message_id, last_scraped_at)
            VALUES (?, ?, ?)
            ON CONFLICT(channel_username) DO UPDATE SET
                last_message_id = MAX(channel_state.last_message_id, excluded.last_message_id),
                last_scraped_at = excluded.last_scraped_at
            """,
            (channel_username, last_message_id, now),
        )
        await self._sqlite_conn.commit()

    # ---------- Jobs ----------

    async def save_job(self, job: ClassifiedJob) -> Optional[int]:
        reqs_json = json.dumps(job.requirements, ensure_ascii=False)
        skills_json = json.dumps(job.skills, ensure_ascii=False)
        now = _utc_now()

        if self.is_postgres:
            async with self._pg_pool.acquire() as conn:
                new_id = await conn.fetchval(
                    """
                    INSERT INTO jobs (
                        channel_username, channel_label, message_id, post_url, content_hash,
                        raw_text, title, department, experience_level, min_years,
                        requirements_json, skills_json, location, deadline, posted_at, created_at,
                        apply_url, is_remote
                    ) VALUES (
                        $1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, $16, $17, $18
                    )
                    ON CONFLICT DO NOTHING
                    RETURNING id
                    """,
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
                    reqs_json,
                    skills_json,
                    job.location,
                    job.deadline,
                    job.posted_at,
                    now,
                    job.apply_url,
                    1 if job.is_remote else 0,
                )
                if new_id is None:
                    return None
                job.job_id = int(new_id)
                return job.job_id

        import aiosqlite

        try:
            cur = await self._sqlite_conn.execute(
                """
                INSERT INTO jobs (
                    channel_username, channel_label, message_id, post_url, content_hash,
                    raw_text, title, department, experience_level, min_years,
                    requirements_json, skills_json, location, deadline, posted_at, created_at,
                    apply_url, is_remote
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
                    reqs_json,
                    skills_json,
                    job.location,
                    job.deadline,
                    job.posted_at,
                    now,
                    job.apply_url,
                    1 if job.is_remote else 0,
                ),
            )
            await self._sqlite_conn.commit()
            job.job_id = cur.lastrowid
            return job.job_id
        except aiosqlite.IntegrityError:
            return None

    def _row_to_job(self, row: Any) -> ClassifiedJob:
        keys = row.keys() if hasattr(row, "keys") else []
        apply_url = row["apply_url"] if "apply_url" in keys else None
        is_remote_raw = row["is_remote"] if "is_remote" in keys else 0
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
            apply_url=apply_url,
            is_remote=bool(is_remote_raw),
        )

    async def search_jobs(
        self,
        query: str,
        departments: Optional[list[str]] = None,
        limit: int = 5,
    ) -> list[ClassifiedJob]:
        like = f"%{query.strip()}%"
        if self.is_postgres:
            async with self._pg_pool.acquire() as conn:
                if departments:
                    rows = await conn.fetch(
                        """
                        SELECT * FROM jobs
                        WHERE (title ILIKE $1 OR raw_text ILIKE $1 OR skills_json ILIKE $1 OR department ILIKE $1)
                          AND department = ANY($2::text[])
                        ORDER BY id DESC LIMIT $3
                        """,
                        like,
                        departments,
                        limit,
                    )
                else:
                    rows = await conn.fetch(
                        """
                        SELECT * FROM jobs
                        WHERE (title ILIKE $1 OR raw_text ILIKE $1 OR skills_json ILIKE $1 OR department ILIKE $1)
                        ORDER BY id DESC LIMIT $2
                        """,
                        like,
                        limit,
                    )
                return [self._row_to_job(r) for r in rows]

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

        async with self._sqlite_conn.execute(sql, params) as cur:
            rows = await cur.fetchall()
            return [self._row_to_job(r) for r in rows]

    async def list_jobs(
        self,
        department: Optional[str] = None,
        experience_level: Optional[str] = None,
        query: Optional[str] = None,
        remote_only: Optional[bool] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[ClassifiedJob], int]:
        if self.is_postgres:
            where_clauses: list[str] = []
            params: list[Any] = []

            if department:
                params.append(department)
                where_clauses.append(f"department = ${len(params)}")
            if experience_level:
                params.append(experience_level)
                where_clauses.append(f"experience_level = ${len(params)}")
            if remote_only is True:
                where_clauses.append("(is_remote = 1 OR department = 'Remote Jobs' OR LOWER(COALESCE(location, '')) LIKE '%remote%')")
            elif remote_only is False:
                where_clauses.append("is_remote = 0")
            if query:
                params.append(f"%{query.strip()}%")
                idx = len(params)
                where_clauses.append(
                    f"(title ILIKE ${idx} OR raw_text ILIKE ${idx} OR skills_json ILIKE ${idx} OR department ILIKE ${idx})"
                )

            where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
            async with self._pg_pool.acquire() as conn:
                total = int(await conn.fetchval(f"SELECT COUNT(*) FROM jobs {where_sql}", *params) or 0)
                limit_idx = len(params) + 1
                offset_idx = len(params) + 2
                rows = await conn.fetch(
                    f"SELECT * FROM jobs {where_sql} ORDER BY id DESC LIMIT ${limit_idx} OFFSET ${offset_idx}",
                    *params,
                    limit,
                    offset,
                )
                return [self._row_to_job(r) for r in rows], total

        where_clauses = []
        params = []
        if department:
            where_clauses.append("department = ?")
            params.append(department)
        if experience_level:
            where_clauses.append("experience_level = ?")
            params.append(experience_level)
        if remote_only is True:
            where_clauses.append("(is_remote = 1 OR department = 'Remote Jobs' OR LOWER(COALESCE(location, '')) LIKE '%remote%')")
        elif remote_only is False:
            where_clauses.append("is_remote = 0")
        if query:
            like = f"%{query.strip()}%"
            where_clauses.append("(title LIKE ? OR raw_text LIKE ? OR skills_json LIKE ? OR department LIKE ?)")
            params.extend([like, like, like, like])

        where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
        async with self._sqlite_conn.execute(f"SELECT COUNT(*) AS cnt FROM jobs {where_sql}", params) as cur:
            row = await cur.fetchone()
            total = int(row["cnt"]) if row else 0

        async with self._sqlite_conn.execute(
            f"SELECT * FROM jobs {where_sql} ORDER BY id DESC LIMIT ? OFFSET ?",
            [*params, limit, offset],
        ) as cur:
            rows = await cur.fetchall()
            return [self._row_to_job(r) for r in rows], total

    async def get_department_counts(self) -> dict[str, int]:
        if self.is_postgres:
            async with self._pg_pool.acquire() as conn:
                rows = await conn.fetch("SELECT department, COUNT(*) AS cnt FROM jobs GROUP BY department")
                return {str(r["department"]): int(r["cnt"]) for r in rows}

        async with self._sqlite_conn.execute(
            "SELECT department, COUNT(*) AS cnt FROM jobs GROUP BY department"
        ) as cur:
            rows = await cur.fetchall()
            return {str(r["department"]): int(r["cnt"]) for r in rows}

    async def get_latest_jobs_for_user(self, user: UserProfile, limit: int = 5) -> list[ClassifiedJob]:
        if self.is_postgres:
            async with self._pg_pool.acquire() as conn:
                rows = await conn.fetch("SELECT * FROM jobs ORDER BY id DESC LIMIT 100")
        else:
            async with self._sqlite_conn.execute("SELECT * FROM jobs ORDER BY id DESC LIMIT 100") as cur:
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
        if self.is_postgres:
            async with self._pg_pool.acquire() as conn:
                return int(await conn.fetchval("SELECT COUNT(*) FROM jobs") or 0)

        async with self._sqlite_conn.execute("SELECT COUNT(*) AS cnt FROM jobs") as cur:
            row = await cur.fetchone()
            return int(row["cnt"]) if row else 0

    async def get_job_by_id(self, job_id: int) -> Optional[ClassifiedJob]:
        if self.is_postgres:
            async with self._pg_pool.acquire() as conn:
                row = await conn.fetchrow("SELECT * FROM jobs WHERE id = $1", job_id)
                return self._row_to_job(row) if row else None

        async with self._sqlite_conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)) as cur:
            row = await cur.fetchone()
            return self._row_to_job(row) if row else None

    # ---------- Users ----------

    async def upsert_user(self, telegram_id: int, username: Optional[str], full_name: str) -> UserProfile:
        now = _utc_now()
        if self.is_postgres:
            async with self._pg_pool.acquire() as conn:
                await conn.execute(
                    """
                    INSERT INTO users (telegram_id, username, full_name, created_at, updated_at)
                    VALUES ($1, $2, $3, $4, $5)
                    ON CONFLICT(telegram_id) DO UPDATE SET
                        username = EXCLUDED.username,
                        full_name = EXCLUDED.full_name,
                        updated_at = EXCLUDED.updated_at
                    """,
                    telegram_id,
                    username,
                    full_name,
                    now,
                    now,
                )
        else:
            await self._sqlite_conn.execute(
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
            await self._sqlite_conn.commit()

        user = await self.get_user(telegram_id)
        assert user is not None
        return user

    async def get_user(self, telegram_id: int) -> Optional[UserProfile]:
        if self.is_postgres:
            async with self._pg_pool.acquire() as conn:
                row = await conn.fetchrow("SELECT * FROM users WHERE telegram_id = $1", telegram_id)
                return self._row_to_user(row) if row else None

        async with self._sqlite_conn.execute(
            "SELECT * FROM users WHERE telegram_id = ?",
            (telegram_id,),
        ) as cur:
            row = await cur.fetchone()
            return self._row_to_user(row) if row else None

    async def get_active_users(self) -> list[UserProfile]:
        if self.is_postgres:
            async with self._pg_pool.acquire() as conn:
                rows = await conn.fetch("SELECT * FROM users WHERE is_active = 1")
                return [self._row_to_user(r) for r in rows]

        async with self._sqlite_conn.execute("SELECT * FROM users WHERE is_active = 1") as cur:
            rows = await cur.fetchall()
            return [self._row_to_user(r) for r in rows]

    async def update_user_departments(self, telegram_id: int, departments: list[str]) -> None:
        payload = json.dumps(departments, ensure_ascii=False)
        now = _utc_now()
        if self.is_postgres:
            async with self._pg_pool.acquire() as conn:
                await conn.execute(
                    "UPDATE users SET departments_json = $1, updated_at = $2 WHERE telegram_id = $3",
                    payload,
                    now,
                    telegram_id,
                )
            return

        await self._sqlite_conn.execute(
            "UPDATE users SET departments_json = ?, updated_at = ? WHERE telegram_id = ?",
            (payload, now, telegram_id),
        )
        await self._sqlite_conn.commit()

    async def update_user_experience(self, telegram_id: int, experience_level: str) -> None:
        now = _utc_now()
        if self.is_postgres:
            async with self._pg_pool.acquire() as conn:
                await conn.execute(
                    "UPDATE users SET experience_level = $1, updated_at = $2 WHERE telegram_id = $3",
                    experience_level,
                    now,
                    telegram_id,
                )
            return

        await self._sqlite_conn.execute(
            "UPDATE users SET experience_level = ?, updated_at = ? WHERE telegram_id = ?",
            (experience_level, now, telegram_id),
        )
        await self._sqlite_conn.commit()

    async def update_user_keywords(self, telegram_id: int, keywords: list[str]) -> None:
        payload = json.dumps(keywords, ensure_ascii=False)
        now = _utc_now()
        if self.is_postgres:
            async with self._pg_pool.acquire() as conn:
                await conn.execute(
                    "UPDATE users SET keywords_json = $1, updated_at = $2 WHERE telegram_id = $3",
                    payload,
                    now,
                    telegram_id,
                )
            return

        await self._sqlite_conn.execute(
            "UPDATE users SET keywords_json = ?, updated_at = ? WHERE telegram_id = ?",
            (payload, now, telegram_id),
        )
        await self._sqlite_conn.commit()

    async def set_user_active(self, telegram_id: int, is_active: bool) -> None:
        val = 1 if is_active else 0
        now = _utc_now()
        if self.is_postgres:
            async with self._pg_pool.acquire() as conn:
                await conn.execute(
                    "UPDATE users SET is_active = $1, updated_at = $2 WHERE telegram_id = $3",
                    val,
                    now,
                    telegram_id,
                )
            return

        await self._sqlite_conn.execute(
            "UPDATE users SET is_active = ?, updated_at = ? WHERE telegram_id = ?",
            (val, now, telegram_id),
        )
        await self._sqlite_conn.commit()

    def _row_to_user(self, row: Any) -> UserProfile:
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
        if self.is_postgres:
            async with self._pg_pool.acquire() as conn:
                val = await conn.fetchval(
                    "SELECT 1 FROM deliveries WHERE user_id = $1 AND job_id = $2",
                    user_id,
                    job_id,
                )
                return val is not None

        async with self._sqlite_conn.execute(
            "SELECT 1 FROM deliveries WHERE user_id = ? AND job_id = ?",
            (user_id, job_id),
        ) as cur:
            return (await cur.fetchone()) is not None

    async def record_delivery(self, user_id: int, job_id: int) -> None:
        now = _utc_now()
        if self.is_postgres:
            async with self._pg_pool.acquire() as conn:
                await conn.execute(
                    """
                    INSERT INTO deliveries (user_id, job_id, delivered_at)
                    VALUES ($1, $2, $3)
                    ON CONFLICT DO NOTHING
                    """,
                    user_id,
                    job_id,
                    now,
                )
            return

        await self._sqlite_conn.execute(
            "INSERT OR IGNORE INTO deliveries (user_id, job_id, delivered_at) VALUES (?, ?, ?)",
            (user_id, job_id, now),
        )
        await self._sqlite_conn.commit()

    # ---------- Channel Broadcast Deliveries ----------

    async def has_been_broadcasted(self, channel_username: str, job_id: int) -> bool:
        if self.is_postgres:
            async with self._pg_pool.acquire() as conn:
                val = await conn.fetchval(
                    "SELECT 1 FROM channel_deliveries WHERE channel_username = $1 AND job_id = $2",
                    channel_username,
                    job_id,
                )
                return val is not None

        async with self._sqlite_conn.execute(
            "SELECT 1 FROM channel_deliveries WHERE channel_username = ? AND job_id = ?",
            (channel_username, job_id),
        ) as cur:
            return (await cur.fetchone()) is not None

    async def record_broadcast(self, channel_username: str, job_id: int) -> None:
        now = _utc_now()
        if self.is_postgres:
            async with self._pg_pool.acquire() as conn:
                await conn.execute(
                    """
                    INSERT INTO channel_deliveries (channel_username, job_id, delivered_at)
                    VALUES ($1, $2, $3)
                    ON CONFLICT DO NOTHING
                    """,
                    channel_username,
                    job_id,
                    now,
                )
            return

        await self._sqlite_conn.execute(
            "INSERT OR IGNORE INTO channel_deliveries (channel_username, job_id, delivered_at) VALUES (?, ?, ?)",
            (channel_username, job_id, now),
        )
        await self._sqlite_conn.commit()

    # ---------- User CVs ----------

    async def save_user_cv(self, telegram_id: int, cv_data: dict[str, Any], template: str = "ats_classic") -> None:
        payload = json.dumps(cv_data, ensure_ascii=False)
        now = _utc_now()
        if self.is_postgres:
            async with self._pg_pool.acquire() as conn:
                await conn.execute(
                    """
                    INSERT INTO user_cvs (telegram_id, template, cv_json, updated_at)
                    VALUES ($1, $2, $3, $4)
                    ON CONFLICT(telegram_id) DO UPDATE SET
                        template = EXCLUDED.template,
                        cv_json = EXCLUDED.cv_json,
                        updated_at = EXCLUDED.updated_at
                    """,
                    telegram_id,
                    template,
                    payload,
                    now,
                )
            return

        await self._sqlite_conn.execute(
            """
            INSERT INTO user_cvs (telegram_id, template, cv_json, updated_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(telegram_id) DO UPDATE SET
                template = excluded.template,
                cv_json = excluded.cv_json,
                updated_at = excluded.updated_at
            """,
            (telegram_id, template, payload, now),
        )
        await self._sqlite_conn.commit()

    async def get_user_cv(self, telegram_id: int) -> Optional[dict[str, Any]]:
        if self.is_postgres:
            async with self._pg_pool.acquire() as conn:
                row = await conn.fetchrow("SELECT template, cv_json, updated_at FROM user_cvs WHERE telegram_id = $1", telegram_id)
                if not row:
                    return None
                data = json.loads(row["cv_json"])
                data["template"] = row["template"]
                data["updated_at"] = row["updated_at"]
                return data

        async with self._sqlite_conn.execute(
            "SELECT template, cv_json, updated_at FROM user_cvs WHERE telegram_id = ?",
            (telegram_id,),
        ) as cur:
            row = await cur.fetchone()
            if not row:
                return None
            data = json.loads(row["cv_json"])
            data["template"] = row["template"]
            data["updated_at"] = row["updated_at"]
            return data
