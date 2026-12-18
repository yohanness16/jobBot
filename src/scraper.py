from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Optional

from bs4 import BeautifulSoup

from src.link_resolver import extract_candidate_urls
from src.models import ChannelConfig, RawPost

if TYPE_CHECKING:
    import aiohttp

logger = logging.getLogger(__name__)

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}


def parse_channel_html(
    html: str,
    channel: ChannelConfig,
    max_posts: int = 20,
) -> list[RawPost]:
    """Parse Telegram public web preview HTML (https://t.me/s/<username>) into RawPost objects."""
    soup = BeautifulSoup(html, "html.parser")
    wraps = soup.select("div.tgme_widget_message_wrap")
    posts: list[RawPost] = []

    for wrap in wraps:
        msg_div = wrap.select_one("div.tgme_widget_message")
        if not msg_div:
            continue

        data_post = msg_div.get("data-post", "")
        if "/" not in data_post:
            continue
        try:
            msg_id = int(data_post.rsplit("/", 1)[-1])
        except ValueError:
            continue

        text_div = msg_div.select_one("div.tgme_widget_message_text")
        if not text_div:
            continue

        anchor_urls: list[str] = []
        for a_tag in text_div.find_all("a", href=True):
            href = str(a_tag.get("href") or "").strip()
            if href.startswith("http"):
                anchor_urls.append(href)
        for btn_tag in msg_div.select("a.tgme_widget_message_inline_button[href]"):
            href = str(btn_tag.get("href") or "").strip()
            if href.startswith("http"):
                anchor_urls.append(href)

        for br in text_div.find_all("br"):
            br.replace_with("\n")

        raw_text = text_div.get_text(separator="", strip=False).strip()
        if not raw_text:
            continue

        time_tag = msg_div.select_one("a.tgme_widget_message_date time")
        posted_at = (
            time_tag.get("datetime")
            if time_tag and time_tag.get("datetime")
            else datetime.now(timezone.utc).isoformat()
        )

        date_link = msg_div.select_one("a.tgme_widget_message_date")
        post_url = (
            date_link.get("href")
            if date_link and date_link.get("href")
            else f"https://t.me/{channel.username}/{msg_id}"
        )

        candidates = extract_candidate_urls(raw_text, extra_urls=anchor_urls)

        posts.append(
            RawPost(
                channel_username=channel.username,
                channel_label=channel.label,
                message_id=msg_id,
                post_url=post_url,
                raw_text=raw_text,
                posted_at=posted_at,
                default_department=channel.default_department,
                apply_url=candidates[0] if candidates else None,
                candidate_urls=candidates,
                is_remote=False,
            )
        )

    posts.sort(key=lambda p: p.message_id)
    if max_posts > 0 and len(posts) > max_posts:
        posts = posts[-max_posts:]
    return posts


class TelegramWebScraper:
    """Fetches public Telegram channel posts via https://t.me/s/<username> without admin rights."""

    def __init__(self, timeout_seconds: int = 20) -> None:
        self.timeout_seconds = timeout_seconds

    async def fetch_channel_posts(
        self,
        session: "aiohttp.ClientSession",
        channel: ChannelConfig,
        after_message_id: Optional[int] = None,
        max_posts: int = 20,
    ) -> list[RawPost]:
        import aiohttp

        url = f"https://t.me/s/{channel.username}"
        timeout = aiohttp.ClientTimeout(total=self.timeout_seconds)
        try:
            async with session.get(url, headers=DEFAULT_HEADERS, timeout=timeout) as resp:
                if resp.status != 200:
                    logger.warning(
                        "Failed to fetch @%s (%s): HTTP %s",
                        channel.username,
                        url,
                        resp.status,
                    )
                    return []
                html = await resp.text()
        except Exception as exc:
            logger.warning("Network error scraping @%s: %s", channel.username, exc)
            return []

        posts = parse_channel_html(html, channel, max_posts=max_posts)
        if after_message_id is not None:
            posts = [p for p in posts if p.message_id > after_message_id]
        return posts
