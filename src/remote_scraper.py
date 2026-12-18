from __future__ import annotations

import hashlib
import logging
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import TYPE_CHECKING, Any, Optional
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from src.link_resolver import DEFAULT_RESOLVER_HEADERS, extract_candidate_urls
from src.models import RawPost, RemoteSourceConfig

if TYPE_CHECKING:
    import aiohttp

logger = logging.getLogger(__name__)


def stable_remote_message_id(source_id: str, unique_key: str) -> int:
    """Produce a deterministic positive 63-bit integer ID from source + URL/GUID."""
    digest = hashlib.sha256(f"{source_id}:{unique_key}".encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big") & ((1 << 62) - 1)


def _html_to_text(raw_html: str) -> str:
    if not raw_html:
        return ""
    soup = BeautifulSoup(raw_html, "html.parser")
    for br in soup.find_all(["br", "p", "li", "h1", "h2", "h3", "h4"]):
        if br.name == "li":
            br.insert_before("\n- ")
        else:
            br.append("\n")
    text = soup.get_text(" ", strip=False)
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in text.splitlines()]
    return "\n".join(ln for ln in lines if ln)[:4000]


def _parse_iso_or_rfc_date(raw: str | None) -> str:
    if not raw:
        return datetime.now(timezone.utc).isoformat()
    cleaned = raw.strip()
    try:
        dt = datetime.fromisoformat(cleaned.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.isoformat()
    except ValueError:
        pass
    try:
        dt = parsedate_to_datetime(cleaned)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.isoformat()
    except Exception:
        return datetime.now(timezone.utc).isoformat()


def _build_remote_raw_text(
    title: str,
    company: str = "",
    location: str = "Remote",
    category: str = "",
    tags: Optional[list[str]] = None,
    description: str = "",
    apply_hint: str = "",
) -> str:
    lines = [f"Position: {title.strip()}"]
    if company:
        lines.append(f"Company: {company.strip()}")
    lines.append(f"Location: {location.strip() or 'Remote'} (Remote)")
    if category:
        lines.append(f"Category: {category.strip()}")
    if tags:
        lines.append(f"Skills: {', '.join(t.strip() for t in tags[:10] if t.strip())}")
    if description:
        lines.append("")
        lines.append(description.strip())
    if apply_hint:
        lines.append("")
        lines.append(f"Apply: {apply_hint.strip()}")
    return "\n".join(lines).strip()


def parse_rss_feed(xml_text: str, source: RemoteSourceConfig, limit: int = 10) -> list[RawPost]:
    """Parse RSS 2.0 / Atom feeds (e.g., We Work Remotely, Djinni RSS) into RawPost objects."""
    if not xml_text.strip():
        return []
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        logger.warning("Failed to parse RSS XML for %s: %s", source.id, exc)
        return []

    items = root.findall(".//item")
    if not items:
        # Try Atom <entry>
        items = root.findall(".//{http://www.w3.org/2005/Atom}entry")

    posts: list[RawPost] = []
    for item in items[:limit]:
        title = (item.findtext("title") or item.findtext("{http://www.w3.org/2005/Atom}title") or "").strip()
        link = (item.findtext("link") or "").strip()
        if not link:
            atom_link = item.find("{http://www.w3.org/2005/Atom}link")
            if atom_link is not None:
                link = str(atom_link.get("href") or "").strip()
        guid = (item.findtext("guid") or link or title).strip()
        pub_raw = (
            item.findtext("pubDate")
            or item.findtext("{http://www.w3.org/2005/Atom}updated")
            or item.findtext("{http://www.w3.org/2005/Atom}published")
        )
        desc_html = (
            item.findtext("description")
            or item.findtext("{http://purl.org/rss/1.0/modules/content/}encoded")
            or item.findtext("{http://www.w3.org/2005/Atom}summary")
            or ""
        )
        region = (item.findtext("region") or "").strip()
        category = (item.findtext("category") or "").strip()

        if not title or not link:
            continue

        # WWR titles often look like "Company: Role Title"
        company = ""
        clean_title = title
        if source.id == "weworkremotely" and ":" in title:
            parts = title.split(":", 1)
            if 2 <= len(parts[0].strip()) <= 50 and len(parts[1].strip()) >= 3:
                company, clean_title = parts[0].strip(), parts[1].strip()

        desc_text = _html_to_text(desc_html)
        soup = BeautifulSoup(desc_html, "html.parser")
        anchor_urls = [str(a.get("href") or "").strip() for a in soup.find_all("a", href=True)]
        candidates = extract_candidate_urls(desc_text, extra_urls=[*anchor_urls, link])

        location = region or "Remote"
        raw_text = _build_remote_raw_text(
            title=clean_title,
            company=company,
            location=location,
            category=category,
            description=desc_text,
            apply_hint=link,
        )

        posts.append(
            RawPost(
                channel_username=f"remote_{source.id}",
                channel_label=source.label,
                message_id=stable_remote_message_id(source.id, guid),
                post_url=link,
                raw_text=raw_text,
                posted_at=_parse_iso_or_rfc_date(pub_raw),
                default_department=source.default_department or "Remote Jobs",
                apply_url=candidates[0] if candidates else link,
                candidate_urls=candidates or [link],
                is_remote=True,
            )
        )
    return posts


def parse_djinni_html(html: str, source: RemoteSourceConfig, limit: int = 10) -> list[RawPost]:
    """Fallback HTML parser for Djinni remote job listings (https://djinni.co/jobs/?employment=remote)."""
    soup = BeautifulSoup(html, "html.parser")
    base = "https://djinni.co"
    cards = soup.select("li[id^='job-item-'], .job-list-item, article")
    posts: list[RawPost] = []
    seen_links: set[str] = set()

    for card in cards:
        title_link = card.select_one("a.job-item__title-link, a.job-list-item__link, a[href*='/jobs/']")
        if not title_link:
            continue
        href = str(title_link.get("href") or "").strip()
        if not href or "/jobs/" not in href:
            continue
        post_url = urljoin(base, href)
        if post_url in seen_links:
            continue
        seen_links.add(post_url)

        title = title_link.get_text(" ", strip=True)
        if not title:
            continue

        desc_el = card.select_one(".js-truncated-text, .job-item__description, .job-list-item__description, p")
        desc_text = desc_el.get_text(" ", strip=True) if desc_el else ""
        company_el = card.select_one("a[href*='/jobs/company-'], .job-item__company, .text-muted")
        company = company_el.get_text(" ", strip=True) if company_el else ""

        raw_text = _build_remote_raw_text(
            title=title,
            company=company,
            location="Remote",
            category="Tech / Engineering",
            description=desc_text,
            apply_hint=post_url,
        )
        posts.append(
            RawPost(
                channel_username=f"remote_{source.id}",
                channel_label=source.label,
                message_id=stable_remote_message_id(source.id, post_url),
                post_url=post_url,
                raw_text=raw_text,
                posted_at=datetime.now(timezone.utc).isoformat(),
                default_department=source.default_department or "IT & Software",
                apply_url=post_url,
                candidate_urls=[post_url],
                is_remote=True,
            )
        )
        if len(posts) >= limit:
            break
    return posts


def parse_remotive_json(data: dict[str, Any], source: RemoteSourceConfig, limit: int = 10) -> list[RawPost]:
    jobs = data.get("jobs") or []
    posts: list[RawPost] = []
    for item in jobs[:limit]:
        title = str(item.get("title") or "").strip()
        url = str(item.get("url") or "").strip()
        if not title or not url:
            continue
        company = str(item.get("company_name") or "").strip()
        location = str(item.get("candidate_required_location") or "Worldwide Remote").strip()
        category = str(item.get("category") or "").strip()
        tags = [str(t) for t in (item.get("tags") or []) if t]
        desc_html = str(item.get("description") or "")
        desc_text = _html_to_text(desc_html)
        candidates = extract_candidate_urls(desc_text, extra_urls=[url])
        raw_text = _build_remote_raw_text(
            title=title,
            company=company,
            location=location,
            category=category,
            tags=tags,
            description=desc_text,
            apply_hint=url,
        )
        posts.append(
            RawPost(
                channel_username=f"remote_{source.id}",
                channel_label=source.label,
                message_id=stable_remote_message_id(source.id, str(item.get("id") or url)),
                post_url=url,
                raw_text=raw_text,
                posted_at=_parse_iso_or_rfc_date(item.get("publication_date")),
                default_department=source.default_department or "Remote Jobs",
                apply_url=candidates[0] if candidates else url,
                candidate_urls=candidates or [url],
                is_remote=True,
            )
        )
    return posts


def parse_jobicy_json(data: dict[str, Any], source: RemoteSourceConfig, limit: int = 8) -> list[RawPost]:
    jobs = data.get("jobs") or []
    posts: list[RawPost] = []
    for item in jobs[:limit]:
        title = str(item.get("jobTitle") or "").strip()
        url = str(item.get("url") or "").strip()
        if not title or not url:
            continue
        company = str(item.get("companyName") or "").strip()
        location = str(item.get("jobGeo") or "Anywhere").strip()
        industry = item.get("jobIndustry")
        category = ", ".join(industry) if isinstance(industry, list) else str(industry or "")
        desc_text = _html_to_text(str(item.get("jobDescription") or item.get("jobExcerpt") or ""))
        candidates = extract_candidate_urls(desc_text, extra_urls=[url])
        raw_text = _build_remote_raw_text(
            title=title,
            company=company,
            location=location,
            category=category,
            description=desc_text,
            apply_hint=url,
        )
        posts.append(
            RawPost(
                channel_username=f"remote_{source.id}",
                channel_label=source.label,
                message_id=stable_remote_message_id(source.id, str(item.get("id") or url)),
                post_url=url,
                raw_text=raw_text,
                posted_at=_parse_iso_or_rfc_date(item.get("pubDate")),
                default_department=source.default_department or "Remote Jobs",
                apply_url=candidates[0] if candidates else url,
                candidate_urls=candidates or [url],
                is_remote=True,
            )
        )
    return posts


def parse_arbeitnow_json(data: dict[str, Any], source: RemoteSourceConfig, limit: int = 8) -> list[RawPost]:
    jobs = data.get("data") or []
    posts: list[RawPost] = []
    for item in jobs:
        if not item.get("remote"):
            continue
        title = str(item.get("title") or "").strip()
        url = str(item.get("url") or "").strip()
        if not title or not url:
            continue
        company = str(item.get("company_name") or "").strip()
        location = str(item.get("location") or "Remote").strip()
        tags = [str(t) for t in (item.get("tags") or []) if t]
        desc_text = _html_to_text(str(item.get("description") or ""))
        candidates = extract_candidate_urls(desc_text, extra_urls=[url])
        raw_text = _build_remote_raw_text(
            title=title,
            company=company,
            location=location,
            tags=tags,
            description=desc_text,
            apply_hint=url,
        )
        created_ts = item.get("created_at")
        if isinstance(created_ts, (int, float)):
            posted_at = datetime.fromtimestamp(created_ts, tz=timezone.utc).isoformat()
        else:
            posted_at = _parse_iso_or_rfc_date(str(created_ts or ""))
        posts.append(
            RawPost(
                channel_username=f"remote_{source.id}",
                channel_label=source.label,
                message_id=stable_remote_message_id(source.id, str(item.get("slug") or url)),
                post_url=url,
                raw_text=raw_text,
                posted_at=posted_at,
                default_department=source.default_department or "Remote Jobs",
                apply_url=candidates[0] if candidates else url,
                candidate_urls=candidates or [url],
                is_remote=True,
            )
        )
        if len(posts) >= limit:
            break
    return posts


def parse_remoteok_json(data: list[Any], source: RemoteSourceConfig, limit: int = 8) -> list[RawPost]:
    if not isinstance(data, list):
        return []
    posts: list[RawPost] = []
    for item in data:
        if not isinstance(item, dict) or not item.get("position"):
            continue
        title = str(item.get("position") or "").strip()
        apply_url = str(item.get("apply_url") or "").strip()
        url = str(item.get("url") or apply_url).strip()
        if not title or not url:
            continue
        company = str(item.get("company") or "").strip()
        location = str(item.get("location") or "Remote").strip()
        tags = [str(t) for t in (item.get("tags") or []) if t]
        desc_text = _html_to_text(str(item.get("description") or ""))
        extra = [u for u in (apply_url, url) if u]
        candidates = extract_candidate_urls(desc_text, extra_urls=extra)
        raw_text = _build_remote_raw_text(
            title=title,
            company=company,
            location=location,
            tags=tags,
            description=desc_text,
            apply_hint=apply_url or url,
        )
        posts.append(
            RawPost(
                channel_username=f"remote_{source.id}",
                channel_label=source.label,
                message_id=stable_remote_message_id(source.id, str(item.get("id") or url)),
                post_url=url,
                raw_text=raw_text,
                posted_at=_parse_iso_or_rfc_date(item.get("date")),
                default_department=source.default_department or "Remote Jobs",
                apply_url=apply_url or (candidates[0] if candidates else url),
                candidate_urls=candidates or extra,
                is_remote=True,
            )
        )
        if len(posts) >= limit:
            break
    return posts


class RemoteSiteScraper:
    """Scrapes high-signal remote job boards (WWR, Djinni, Remotive, Jobicy, Arbeitnow, RemoteOK)."""

    def __init__(self, timeout_seconds: int = 20) -> None:
        self.timeout_seconds = timeout_seconds

    async def fetch_source_posts(
        self,
        session: "aiohttp.ClientSession",
        source: RemoteSourceConfig,
        max_posts_override: Optional[int] = None,
    ) -> list[RawPost]:
        import aiohttp

        limit = min(source.max_posts, max_posts_override) if max_posts_override else source.max_posts
        timeout = aiohttp.ClientTimeout(total=self.timeout_seconds)

        try:
            async with session.get(source.url, headers=DEFAULT_RESOLVER_HEADERS, timeout=timeout) as resp:
                if resp.status != 200:
                    logger.warning("Remote source %s (%s) returned HTTP %s", source.id, source.url, resp.status)
                    if source.source_type == "djinni" and source.fallback_url:
                        return await self._fetch_djinni_html(session, source, limit)
                    return []

                if source.source_type in {"remotive", "jobicy", "arbeitnow", "remoteok"}:
                    payload = await resp.json(content_type=None)
                    if source.source_type == "remotive":
                        return parse_remotive_json(payload, source, limit=limit)
                    if source.source_type == "jobicy":
                        return parse_jobicy_json(payload, source, limit=limit)
                    if source.source_type == "arbeitnow":
                        return parse_arbeitnow_json(payload, source, limit=limit)
                    return parse_remoteok_json(payload, source, limit=limit)

                body = await resp.text()
                posts = parse_rss_feed(body, source, limit=limit)
                if not posts and source.source_type == "djinni" and source.fallback_url:
                    return await self._fetch_djinni_html(session, source, limit)
                return posts
        except Exception as exc:
            logger.warning("Failed scraping remote source %s: %s", source.id, exc)
            if source.source_type == "djinni" and source.fallback_url:
                return await self._fetch_djinni_html(session, source, limit)
            return []

    async def _fetch_djinni_html(
        self,
        session: "aiohttp.ClientSession",
        source: RemoteSourceConfig,
        limit: int,
    ) -> list[RawPost]:
        import aiohttp

        if not source.fallback_url:
            return []
        timeout = aiohttp.ClientTimeout(total=self.timeout_seconds)
        try:
            async with session.get(source.fallback_url, headers=DEFAULT_RESOLVER_HEADERS, timeout=timeout) as resp:
                if resp.status != 200:
                    return []
                html = await resp.text()
                return parse_djinni_html(html, source, limit=limit)
        except Exception as exc:
            logger.warning("Djinni HTML fallback failed: %s", exc)
            return []
