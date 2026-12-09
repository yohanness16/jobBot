from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

from src.models import ChannelConfig, DepartmentConfig


def normalize_channel_username(raw: str) -> str:
    """Normalize '@channel', 'https://t.me/s/channel', or 'channel' -> 'channel'."""
    value = raw.strip()
    value = re.sub(r"^https?://(www\.)?(t\.me|telegram\.me)/(s/)?", "", value, flags=re.IGNORECASE)
    value = value.lstrip("@").strip("/")
    if "/" in value:
        value = value.split("/")[0]
    return value


@dataclass(slots=True)
class Settings:
    telegram_bot_token: str
    classifier_mode: str
    gemini_api_key: str
    gemini_model: str
    scrape_interval_seconds: int
    channel_request_delay_seconds: float
    max_posts_per_channel: int
    max_job_age_days: int
    silent_initial_sync: bool
    database_url: str
    database_path: Path
    channels_config_path: Path
    departments_config_path: Path
    log_level: str


def load_settings(env_path: str | Path | None = None) -> Settings:
    if env_path:
        load_dotenv(env_path)
    else:
        load_dotenv()

    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    mode = os.getenv("CLASSIFIER_MODE", "rules").strip().lower()
    if mode not in {"rules", "ai", "hybrid"}:
        mode = "rules"

    return Settings(
        telegram_bot_token=token,
        classifier_mode=mode,
        gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip(),
        scrape_interval_seconds=max(30, int(os.getenv("SCRAPE_INTERVAL_SECONDS", "180"))),
        channel_request_delay_seconds=max(0.5, float(os.getenv("CHANNEL_REQUEST_DELAY_SECONDS", "2.0"))),
        max_posts_per_channel=max(5, int(os.getenv("MAX_POSTS_PER_CHANNEL", "20"))),
        max_job_age_days=max(0, int(os.getenv("MAX_JOB_AGE_DAYS", "7"))),
        silent_initial_sync=os.getenv("SILENT_INITIAL_SYNC", "true").strip().lower() in {"1", "true", "yes"},
        database_url=os.getenv("DATABASE_URL", "").strip(),
        database_path=Path(os.getenv("DATABASE_PATH", "data/jobs.db")),
        channels_config_path=Path(os.getenv("CHANNELS_CONFIG_PATH", "config/channels.json")),
        departments_config_path=Path(os.getenv("DEPARTMENTS_CONFIG_PATH", "config/departments.json")),
        log_level=os.getenv("LOG_LEVEL", "INFO").strip().upper(),
    )


def load_channels(path: Path) -> list[ChannelConfig]:
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    raw_items = data.get("channels", []) if isinstance(data, dict) else data
    channels: list[ChannelConfig] = []
    seen: set[str] = set()
    for item in raw_items:
        if isinstance(item, str):
            username = normalize_channel_username(item)
            label = f"@{username}"
            enabled = True
            default_dept = None
        else:
            username = normalize_channel_username(str(item.get("username", "")))
            label = str(item.get("label") or f"@{username}").strip()
            enabled = bool(item.get("enabled", True))
            default_dept = item.get("default_department") or None

        if not username or username.startswith("example_"):
            continue
        if username.lower() in seen:
            continue
        seen.add(username.lower())
        channels.append(
            ChannelConfig(
                username=username,
                label=label,
                enabled=enabled,
                default_department=default_dept,
            )
        )
    return channels


def _normalize_broadcast_channel(raw: str | None) -> str | None:
    if not raw:
        return None
    username = normalize_channel_username(str(raw))
    return f"@{username}" if username else None


def load_departments(path: Path) -> tuple[list[DepartmentConfig], DepartmentConfig]:
    data = json.loads(path.read_text(encoding="utf-8"))
    departments = [
        DepartmentConfig(
            id=item["id"],
            name=item["name"],
            emoji=item.get("emoji", "📌"),
            strong_keywords=[k.lower() for k in item.get("strong_keywords", [])],
            keywords=[k.lower() for k in item.get("keywords", [])],
            broadcast_channel=_normalize_broadcast_channel(item.get("broadcast_channel")),
        )
        for item in data.get("departments", [])
    ]
    fb = data.get("fallback_department", {"id": "general", "name": "General / Other", "emoji": "📌"})
    fallback = DepartmentConfig(
        id=fb["id"],
        name=fb["name"],
        emoji=fb.get("emoji", "📌"),
        broadcast_channel=_normalize_broadcast_channel(fb.get("broadcast_channel")),
    )
    return departments, fallback
