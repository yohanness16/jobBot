from __future__ import annotations

import asyncio
import logging
import os

import aiohttp
from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramForbiddenError, TelegramRetryAfter

from src.bot import create_bot_router
from src.classifier import JobClassifier
from src.config import Settings, load_channels, load_departments, load_settings
from src.database import Database, user_matches_job
from src.formatter import format_job_card
from src.models import ClassifiedJob
from src.scraper import TelegramWebScraper

logger = logging.getLogger(__name__)


async def start_health_server() -> web.AppRunner:
    """Tiny HTTP server so Render's free Web Service detects an open port and stays awake when pinged."""
    app = web.Application()
    app.router.add_get("/", lambda _: web.Response(text="Job Bot is running!"))
    app.router.add_get("/health", lambda _: web.Response(text="OK"))

    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.getenv("PORT", "10000"))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    logger.info("Healthcheck server listening on 0.0.0.0:%s", port)
    return runner


async def notify_matching_users(
    bot: Bot,
    db: Database,
    job: ClassifiedJob,
    dept_emojis: dict[str, str],
) -> int:
    if job.job_id is None:
        return 0

    users = await db.get_active_users()
    sent_count = 0
    card_html = format_job_card(job, dept_emojis)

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
            )
            await db.record_delivery(user.telegram_id, job.job_id)
            sent_count += 1
            await asyncio.sleep(0.05)  # gentle pacing for Telegram rate limits
        except TelegramForbiddenError:
            logger.info("User %s blocked the bot; pausing their alerts.", user.telegram_id)
            await db.set_user_active(user.telegram_id, False)
        except TelegramRetryAfter as exc:
            logger.warning("Telegram rate limit hit; sleeping %.1fs", exc.retry_after)
            await asyncio.sleep(exc.retry_after)
        except Exception as exc:
            logger.warning("Failed to send job %s to user %s: %s", job.job_id, user.telegram_id, exc)

    return sent_count


async def run_scrape_cycle(
    bot: Bot,
    db: Database,
    scraper: TelegramWebScraper,
    classifier: JobClassifier,
    settings: Settings,
    dept_emojis: dict[str, str],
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
                    classified = await classifier.classify(post)
                    if not classified.is_job_post:
                        continue

                    job_id = await db.save_job(classified)
                    if job_id is None:
                        continue  # duplicate post or repost from another channel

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
                        total_alerts_sent += await notify_matching_users(bot, db, classified, dept_emojis)

                await db.update_last_message_id(channel.username, max_seen_id)

            await asyncio.sleep(settings.channel_request_delay_seconds)

    return new_jobs_saved, total_alerts_sent


async def background_scraper_loop(
    bot: Bot,
    db: Database,
    classifier: JobClassifier,
    settings: Settings,
    dept_emojis: dict[str, str],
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

    db = Database(settings.database_path)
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
    dp = Dispatcher()
    dp.include_router(
        create_bot_router(
            db=db,
            departments=departments,
            fallback_dept=fallback,
            channels_config_path=settings.channels_config_path,
        )
    )

    health_runner = await start_health_server()
    stop_event = asyncio.Event()
    scraper_task = asyncio.create_task(
        background_scraper_loop(
            bot=bot,
            db=db,
            classifier=classifier,
            settings=settings,
            dept_emojis=dept_emojis,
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
        await health_runner.cleanup()
        await db.close()
        await bot.session.close()
        logger.info("Shutdown complete.")


if __name__ == "__main__":
    asyncio.run(main())
