from __future__ import annotations

import asyncio
import logging
import os
from typing import Optional

import aiohttp
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramForbiddenError, TelegramRetryAfter

from src.bot import (
    BOT_COMMANDS,
    BOT_DESCRIPTION,
    BOT_SHORT_DESCRIPTION,
    build_channel_job_buttons,
    build_job_card_buttons,
    create_bot_router,
)
from src.classifier import JobClassifier, is_deadline_expired, is_post_too_old, user_matches_job
from src.config import Settings, load_channels, load_departments, load_settings
from src.database import Database
from src.formatter import format_job_card
from src.models import ClassifiedJob
from src.scraper import TelegramWebScraper
from src.webapp import start_web_server

logger = logging.getLogger(__name__)


def resolve_web_app_url() -> Optional[str]:
    """Auto-detect HTTPS URL for the Telegram Mini App from WEB_APP_URL or Render's RENDER_EXTERNAL_URL."""
    base = (os.getenv("WEB_APP_URL") or os.getenv("RENDER_EXTERNAL_URL") or "").strip().rstrip("/")
    if not base:
        return None
    if base.endswith("/app"):
        return base
    return f"{base}/app"


async def notify_matching_users(
    bot: Bot,
    db: Database,
    job: ClassifiedJob,
    dept_emojis: dict[str, str],
    web_app_url: Optional[str] = None,
) -> int:
    if job.job_id is None:
        return 0

    users = await db.get_active_users()
    sent_count = 0
    card_html = format_job_card(job, dept_emojis)
    reply_markup = build_job_card_buttons(job, web_app_url)

    for user in users:
        if not user_matches_job(user, job):
            continue
        if await db.has_been_delivered(user.telegram_id, job.job_id):
            continue

        try:
            await bot.send_message(
                chat_id=user.telegram_id,
                text=card_html,
                disable_web_page_preview=True,
                reply_markup=reply_markup,
            )
            await db.record_delivery(user.telegram_id, job.job_id)
            sent_count += 1
            await asyncio.sleep(0.05)
        except TelegramForbiddenError:
            logger.info("User %s blocked the bot; pausing their alerts.", user.telegram_id)
            await db.set_user_active(user.telegram_id, False)
        except TelegramRetryAfter as exc:
            logger.warning("Telegram rate limit hit; sleeping %.1fs", exc.retry_after)
            await asyncio.sleep(exc.retry_after)
        except Exception as exc:
            logger.warning("Failed to send job %s to user %s: %s", job.job_id, user.telegram_id, exc)

    return sent_count


async def notify_department_channel(
    bot: Bot,
    db: Database,
    job: ClassifiedJob,
    dept_emojis: dict[str, str],
    dept_channels: dict[str, str],
    web_app_url: Optional[str] = None,
    bot_username: Optional[str] = None,
) -> bool:
    """Post a newly classified job to its department's dedicated Telegram channel, if configured."""
    if job.job_id is None:
        return False

    target_channel = dept_channels.get(job.department)
    if not target_channel:
        return False

    if await db.has_been_broadcasted(target_channel, job.job_id):
        return False

    card_html = format_job_card(job, dept_emojis)
    reply_markup = build_channel_job_buttons(job, web_app_url, bot_username=bot_username)

    for attempt in range(2):
        try:
            await bot.send_message(
                chat_id=target_channel,
                text=card_html,
                disable_web_page_preview=True,
                reply_markup=reply_markup,
            )
            await db.record_broadcast(target_channel, job.job_id)
            logger.info("Broadcasted job #%s [%s] to %s", job.job_id, job.department, target_channel)
            await asyncio.sleep(0.1)
            return True
        except TelegramRetryAfter as exc:
            if attempt == 0:
                logger.warning("Rate limit broadcasting to %s; sleeping %.1fs", target_channel, exc.retry_after)
                await asyncio.sleep(exc.retry_after)
            else:
                logger.warning("Rate limit persisted broadcasting job %s to %s", job.job_id, target_channel)
        except Exception as exc:
            logger.warning("Failed to broadcast job %s to %s: %s", job.job_id, target_channel, exc)
            return False
    return False


async def run_scrape_cycle(
    bot: Bot,
    db: Database,
    scraper: TelegramWebScraper,
    classifier: JobClassifier,
    settings: Settings,
    dept_emojis: dict[str, str],
    dept_channels: Optional[dict[str, str]] = None,
    web_app_url: Optional[str] = None,
    bot_username: Optional[str] = None,
    is_initial_sync: bool = False,
) -> tuple[int, int]:
    """Scrape all enabled channels, classify new posts, store them, and alert matching users."""
    channels = [c for c in load_channels(settings.channels_config_path) if c.enabled]
    if not channels:
        logger.warning(
            "No active channels found in %s. Add real public channel usernames to start scraping.",
            settings.channels_config_path,
        )
        return 0, 0

    new_jobs_saved = 0
    total_alerts_sent = 0

    async with aiohttp.ClientSession() as session:
        for channel in channels:
            last_id = await db.get_last_message_id(channel.username)
            posts = await scraper.fetch_channel_posts(
                session=session,
                channel=channel,
                after_message_id=last_id,
                max_posts=settings.max_posts_per_channel,
            )

            if posts:
                max_seen_id = max(p.message_id for p in posts)
                for post in posts:
                    if is_post_too_old(post.posted_at, settings.max_job_age_days):
                        logger.debug(
                            "Skipping old post @%s/%s (posted_at=%s)",
                            channel.username,
                            post.message_id,
                            post.posted_at,
                        )
                        continue

                    classified = await classifier.classify(post)
                    if not classified.is_job_post:
                        continue

                    if is_deadline_expired(classified.deadline):
                        logger.debug(
                            "Skipping expired job @%s/%s (deadline=%s)",
                            channel.username,
                            post.message_id,
                            classified.deadline,
                        )
                        continue

                    job_id = await db.save_job(classified)
                    if job_id is None:
                        continue

                    new_jobs_saved += 1
                    logger.info(
                        "Saved job #%s [%s | %s] from @%s: %s",
                        job_id,
                        classified.department,
                        classified.experience_level,
                        channel.username,
                        classified.title,
                    )

                    if not (is_initial_sync and settings.silent_initial_sync):
                        total_alerts_sent += await notify_matching_users(
                            bot, db, classified, dept_emojis, web_app_url=web_app_url
                        )
                        if dept_channels:
                            await notify_department_channel(
                                bot,
                                db,
                                classified,
                                dept_emojis,
                                dept_channels,
                                web_app_url=web_app_url,
                                bot_username=bot_username,
                            )

                await db.update_last_message_id(channel.username, max_seen_id)

            await asyncio.sleep(settings.channel_request_delay_seconds)

    return new_jobs_saved, total_alerts_sent


async def background_scraper_loop(
    bot: Bot,
    db: Database,
    classifier: JobClassifier,
    settings: Settings,
    dept_emojis: dict[str, str],
    dept_channels: dict[str, str],
    web_app_url: Optional[str],
    bot_username: Optional[str],
    stop_event: asyncio.Event,
) -> None:
    scraper = TelegramWebScraper()
    first_run = (await db.count_jobs()) == 0

    while not stop_event.is_set():
        try:
            saved, alerts = await run_scrape_cycle(
                bot=bot,
                db=db,
                scraper=scraper,
                classifier=classifier,
                settings=settings,
                dept_emojis=dept_emojis,
                dept_channels=dept_channels,
                web_app_url=web_app_url,
                bot_username=bot_username,
                is_initial_sync=first_run,
            )
            logger.info(
                "Scrape cycle finished: %s new unique job(s) saved, %s alert(s) sent.",
                saved,
                alerts,
            )
            first_run = False
        except Exception as exc:
            logger.exception("Unexpected error during scrape cycle: %s", exc)

        try:
            await asyncio.wait_for(stop_event.wait(), timeout=settings.scrape_interval_seconds)
        except asyncio.TimeoutError:
            continue


async def main() -> None:
    settings = load_settings()
    logging.basicConfig(
        level=getattr(logging, settings.log_level, logging.INFO),
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    )

    if not settings.telegram_bot_token or settings.telegram_bot_token == "your_telegram_bot_token_here":
        raise SystemExit(
            "ERROR: Please set a real TELEGRAM_BOT_TOKEN in your .env file (get one from @BotFather on Telegram)."
        )

    departments, fallback = load_departments(settings.departments_config_path)
    dept_emojis = {d.name: d.emoji for d in departments + [fallback]}
    dept_channels = {
        d.name: d.broadcast_channel
        for d in departments + [fallback]
        if d.broadcast_channel
    }
    if dept_channels:
        logger.info("Department broadcast channels enabled: %s", dept_channels)
    web_app_url = resolve_web_app_url()
    if web_app_url:
        logger.info("Telegram Mini App URL detected: %s", web_app_url)

    db = Database(settings.database_path, database_url=settings.database_url)
    await db.connect()

    classifier = JobClassifier(
        departments=departments,
        fallback=fallback,
        mode=settings.classifier_mode,
        gemini_api_key=settings.gemini_api_key,
        gemini_model=settings.gemini_model,
    )

    bot = Bot(
        token=settings.telegram_bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    me = await bot.get_me()
    bot_username = me.username
    await bot.set_my_commands(BOT_COMMANDS)
    try:
        await bot.set_my_short_description(short_description=BOT_SHORT_DESCRIPTION)
        await bot.set_my_description(description=BOT_DESCRIPTION)
    except Exception as exc:
        logger.warning("Could not update bot description: %s", exc)

    dp = Dispatcher()
    dp.include_router(
        create_bot_router(
            db=db,
            departments=departments,
            fallback_dept=fallback,
            channels_config_path=settings.channels_config_path,
            web_app_url=web_app_url,
            bot_username=bot_username,
        )
    )

    web_runner = await start_web_server(db, departments, fallback)
    stop_event = asyncio.Event()
    scraper_task = asyncio.create_task(
        background_scraper_loop(
            bot=bot,
            db=db,
            classifier=classifier,
            settings=settings,
            dept_emojis=dept_emojis,
            dept_channels=dept_channels,
            web_app_url=web_app_url,
            bot_username=bot_username,
            stop_event=stop_event,
        )
    )

    logger.info("Bot started. Monitoring channels every %ss...", settings.scrape_interval_seconds)
    try:
        await dp.start_polling(bot)
    finally:
        stop_event.set()
        scraper_task.cancel()
        await asyncio.gather(scraper_task, return_exceptions=True)
        await web_runner.cleanup()
        await db.close()
        await bot.session.close()
        logger.info("Shutdown complete.")


if __name__ == "__main__":
    asyncio.run(main())
