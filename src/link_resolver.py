from __future__ import annotations

import ipaddress
import logging
import re
from typing import TYPE_CHECKING, Iterable, Optional
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

if TYPE_CHECKING:
    import aiohttp

logger = logging.getLogger(__name__)

URL_REGEX = re.compile(r"https?://[^\s<>\"'\]\)]+", re.IGNORECASE)

ATS_DOMAINS = (
    "greenhouse.io",
    "lever.co",
    "ashbyhq.com",
    "workable.com",
    "bamboohr.com",
    "smartrecruiters.com",
    "myworkdayjobs.com",
    "recruitee.com",
    "breezy.hr",
    "icims.com",
    "jobvite.com",
    "jazzhr.com",
    "rippling.com",
    "teamtailor.com",
    "pinpointhq.com",
    "personio.de",
    "personio.com",
    "dover.com",
    "ycombinator.com",
    "wellfound.com",
    "forms.gle",
    "docs.google.com",
    "typeform.com",
    "airtable.com",
    "notion.site",
)

SHORTENER_DOMAINS = (
    "bit.ly",
    "tinyurl.com",
    "t.co",
    "lnkd.in",
    "rb.gy",
    "cutt.ly",
    "ow.ly",
    "is.gd",
    "buff.ly",
    "shorturl.at",
    "rebrand.ly",
)

IGNORED_DOMAINS = (
    "instagram.com",
    "facebook.com",
    "fb.com",
    "tiktok.com",
    "youtube.com",
    "youtu.be",
    "w3.org",
    "schema.org",
    "fonts.googleapis.com",
)

SHARE_PATH_MARKERS = (
    "/intent/tweet",
    "/share",
    "/sharer",
    "linkedin.com/sharing",
    "t.me/share",
    "mailto:?subject=",
)

APPLY_TEXT_PATTERN = re.compile(
    r"\b(apply(\s+now|\s+here|\s+for\s+this|\s+online|\s+on\s+company|\s+directly)?|"
    r"direct\s+apply|submit\s+application|company\s+(site|website|page)|view\s+job|original\s+post)\b",
    re.IGNORECASE,
)

LOGIN_PATH_MARKERS = ("/login", "/signin", "/sign-in", "/signup", "/register", "/auth/")

DEFAULT_RESOLVER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}


def is_safe_public_url(url: str) -> bool:
    """Validate HTTP(S) URL and block loopback/private/link-local hosts."""
    try:
        parsed = urlparse(url.strip())
    except ValueError:
        return False
    if parsed.scheme.lower() not in {"http", "https"}:
        return False
    host = (parsed.hostname or "").strip().lower()
    if not host or host in {"localhost", "0.0.0.0"} or host.endswith(".local"):
        return False
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
            return False
    except ValueError:
        pass
    return True


def _clean_url(raw: str) -> str:
    return raw.strip().rstrip(".,;:)!?\"'<>")


def _is_ignored_candidate(url: str) -> bool:
    low = url.lower()
    if not is_safe_public_url(url):
        return True
    if any(marker in low for marker in SHARE_PATH_MARKERS):
        return True
    parsed = urlparse(low)
    host = parsed.hostname or ""
    if any(host == d or host.endswith(f".{d}") for d in IGNORED_DOMAINS):
        return True
    if host in {"t.me", "telegram.me"}:
        path = parsed.path.strip("/")
        # Ignore bare Telegram channel join/promo links like https://t.me/channelname
        # Keep links with ?start= or bot links or specific external job posts if needed
        if not path or path.startswith("+") or path.startswith("joinchat"):
            return True
        if "/" not in path and "start=" not in parsed.query and not path.lower().endswith("bot"):
            return True
    return False


def _score_candidate(url: str) -> int:
    low = url.lower()
    host = (urlparse(low).hostname or "").lower()
    score = 0
    if any(d in host for d in ATS_DOMAINS):
        score += 50
    if any(d in host for d in SHORTENER_DOMAINS):
        score += 25
    if any(tok in low for tok in ("apply", "career", "job", "vacanc", "position", "recruit", "hiring")):
        score += 20
    if host in {"t.me", "telegram.me"}:
        score -= 20
    return score


def extract_candidate_urls(
    text: str,
    extra_urls: Optional[Iterable[str]] = None,
) -> list[str]:
    """Extract and rank probable job/application URLs from post text and HTML anchors."""
    seen: set[str] = set()
    candidates: list[str] = []

    raw_items: list[str] = list(extra_urls or [])
    raw_items.extend(URL_REGEX.findall(text or ""))

    for item in raw_items:
        cleaned = _clean_url(item)
        if not cleaned or cleaned in seen or _is_ignored_candidate(cleaned):
            continue
        seen.add(cleaned)
        candidates.append(cleaned)

    candidates.sort(key=_score_candidate, reverse=True)
    return candidates


def extract_apply_url_from_html(html: str, base_url: str) -> Optional[str]:
    """Inspect a job page / wrapper HTML and extract the real external application URL if present."""
    if not html:
        return None

    soup = BeautifulSoup(html, "html.parser")

    # 1. Meta refresh redirect
    for meta in soup.find_all("meta"):
        http_equiv = str(meta.get("http-equiv") or "").lower()
        if http_equiv == "refresh":
            content = str(meta.get("content") or "")
            m = re.search(r"url\s*=\s*['\"]?([^'\";\s]+)", content, re.IGNORECASE)
            if m:
                resolved = _clean_url(urljoin(base_url, m.group(1)))
                if is_safe_public_url(resolved) and not _is_ignored_candidate(resolved):
                    return resolved

    base_host = (urlparse(base_url).hostname or "").lower()
    scored_links: list[tuple[int, str]] = []

    for a in soup.find_all("a", href=True):
        href = str(a.get("href") or "").strip()
        if not href or href.startswith("#") or href.lower().startswith(("javascript:", "mailto:", "tel:")):
            continue
        full_url = _clean_url(urljoin(base_url, href))
        if not is_safe_public_url(full_url) or _is_ignored_candidate(full_url):
            continue

        parsed = urlparse(full_url)
        link_host = (parsed.hostname or "").lower()
        low_url = full_url.lower()
        if any(marker in parsed.path.lower() for marker in LOGIN_PATH_MARKERS):
            continue

        label_text = " ".join(
            part
            for part in (
                a.get_text(" ", strip=True),
                str(a.get("aria-label") or ""),
                str(a.get("title") or ""),
                str(a.get("id") or ""),
                " ".join(a.get("class") or []) if isinstance(a.get("class"), list) else str(a.get("class") or ""),
            )
            if part
        )

        score = 0
        if any(d in link_host for d in ATS_DOMAINS):
            score += 60
        if APPLY_TEXT_PATTERN.search(label_text):
            score += 45
        if "job-cta-apply" in label_text.lower() or "apply-button" in label_text.lower():
            score += 35
        if "/apply" in parsed.path.lower() or "apply" in parsed.query.lower():
            score += 25
        if link_host and base_host and link_host != base_host:
            score += 15
        if full_url == base_url:
            score -= 100

        if score >= 35:
            scored_links.append((score, full_url))

    if not scored_links:
        return None
    scored_links.sort(key=lambda item: item[0], reverse=True)
    return scored_links[0][1]


async def _fetch_final_and_extract(
    session: "aiohttp.ClientSession",
    url: str,
    timeout_seconds: int = 8,
) -> tuple[str, Optional[str]]:
    """Fetch a URL following HTTP redirects; return (final_url, discovered_apply_url)."""
    import aiohttp

    timeout = aiohttp.ClientTimeout(total=timeout_seconds)
    async with session.get(
        url,
        headers=DEFAULT_RESOLVER_HEADERS,
        timeout=timeout,
        allow_redirects=True,
        max_redirects=6,
    ) as resp:
        final_url = _clean_url(str(resp.url))
        if not is_safe_public_url(final_url):
            return url, None

        content_type = (resp.headers.get("Content-Type") or "").lower()
        if "html" not in content_type and "xml" not in content_type:
            return final_url, None

        raw_bytes = await resp.content.read(262_144)
        html = raw_bytes.decode("utf-8", errors="ignore")
        discovered = extract_apply_url_from_html(html, final_url)
        return final_url, discovered


async def resolve_real_job_link(
    session: "aiohttp.ClientSession",
    candidate_urls: Iterable[str],
    post_url: Optional[str] = None,
    max_hops: int = 3,
    timeout_seconds: int = 8,
) -> Optional[str]:
    """
    Follow redirects & aggregator 'Apply' links up to `max_hops` to uncover the real job application URL.
    Returns None only if no valid candidate exists; otherwise returns the deepest resolved URL.
    """
    queue = [u for u in candidate_urls if u and is_safe_public_url(u)]
    if post_url and is_safe_public_url(post_url) and post_url not in queue:
        queue.append(post_url)
    if not queue:
        return None

    start_url = queue[0]
    current_url = start_url
    visited: set[str] = set()

    for _ in range(max_hops):
        if current_url in visited or not is_safe_public_url(current_url):
            break
        visited.add(current_url)
        try:
            final_url, discovered = await _fetch_final_and_extract(
                session=session,
                url=current_url,
                timeout_seconds=timeout_seconds,
            )
            current_url = final_url
            if discovered and discovered not in visited and is_safe_public_url(discovered):
                # Avoid following a discovered link if it sends us to a login wall
                parsed_disc = urlparse(discovered.lower())
                if not any(m in parsed_disc.path for m in LOGIN_PATH_MARKERS):
                    current_url = discovered
                    continue
            break
        except Exception as exc:
            logger.debug("Link resolution stopped for %s: %s", current_url, exc)
            break

    return current_url or start_url
