from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass(slots=True)
class ChannelConfig:
    username: str
    label: str
    enabled: bool = True
    default_department: Optional[str] = None


@dataclass(slots=True)
class RemoteSourceConfig:
    id: str
    label: str
    source_type: str
    url: str
    fallback_url: Optional[str] = None
    enabled: bool = True
    max_posts: int = 10
    default_department: Optional[str] = "Remote Jobs"


@dataclass(slots=True)
class DepartmentConfig:
    id: str
    name: str
    emoji: str
    strong_keywords: list[str] = field(default_factory=list)
    keywords: list[str] = field(default_factory=list)
    broadcast_channel: Optional[str] = None


@dataclass(slots=True)
class RawPost:
    channel_username: str
    channel_label: str
    message_id: int
    post_url: str
    raw_text: str
    posted_at: str
    default_department: Optional[str] = None
    apply_url: Optional[str] = None
    candidate_urls: list[str] = field(default_factory=list)
    is_remote: bool = False


@dataclass(slots=True)
class ClassifiedJob:
    channel_username: str
    channel_label: str
    message_id: int
    post_url: str
    content_hash: str
    raw_text: str
    title: str
    department: str
    experience_level: str  # "Entry / Junior", "Mid-Level", "Senior", "Any"
    min_years: Optional[int]
    requirements: list[str]
    skills: list[str]
    location: Optional[str]
    deadline: Optional[str]
    posted_at: str
    is_job_post: bool = True
    confidence: float = 0.0
    job_id: Optional[int] = None
    apply_url: Optional[str] = None
    is_remote: bool = False


@dataclass(slots=True)
class UserProfile:
    telegram_id: int
    username: Optional[str]
    full_name: str
    departments: list[str] = field(default_factory=list)
    experience_level: str = "Any"
    keywords: list[str] = field(default_factory=list)
    is_active: bool = True
