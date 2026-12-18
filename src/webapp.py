from __future__ import annotations

import hashlib
import hmac
import json
import logging
import os
import re
from pathlib import Path
from typing import TYPE_CHECKING, Any, Optional
from urllib.parse import parse_qsl

from aiohttp import web

from src.config import load_channels, load_remote_sources
from src.cv_pdf import analyze_cv_ats, generate_cv_pdf, normalize_cv_data
from src.database import Database
from src.models import DepartmentConfig
from src.web_ui import render_cv_page, render_jobs_page, render_sources_page

if TYPE_CHECKING:
    from aiogram import Bot

logger = logging.getLogger(__name__)


def verify_telegram_webapp_init_data(init_data: str, bot_token: str) -> Optional[int]:
    """Verify Telegram WebApp initData HMAC-SHA256 signature and return verified user_id."""
    if not init_data or not bot_token:
        return None
    pairs = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = pairs.pop("hash", None)
    if not received_hash:
        return None
    data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
    secret_key = hmac.new(b"WebAppData", bot_token.encode("utf-8"), hashlib.sha256).digest()
    computed_hash = hmac.new(secret_key, data_check_string.encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(computed_hash, received_hash):
        return None
    try:
        user_obj = json.loads(pairs.get("user", "{}"))
        uid = int(user_obj.get("id"))
        return uid
    except Exception:
        return None


def create_web_app(
    db: Database,
    departments: list[DepartmentConfig],
    fallback: DepartmentConfig,
    channels_config_path: Optional[Path] = None,
    remote_sources_config_path: Optional[Path] = None,
    bot_username: Optional[str] = None,
    bot: Optional["Bot"] = None,
) -> web.Application:
    all_depts = departments + [fallback]
    emoji_map = {d.name: d.emoji for d in all_depts}
    channels_path = channels_config_path or Path(os.getenv("CHANNELS_CONFIG_PATH", "config/channels.json"))
    remote_path = remote_sources_config_path or Path(os.getenv("REMOTE_SOURCES_CONFIG_PATH", "config/remote_sources.json"))

    def _serialize_job(j: Any) -> dict[str, Any]:
        return {
            "id": j.job_id,
            "title": j.title,
            "department": j.department,
            "emoji": emoji_map.get(j.department, "📌"),
            "experience_level": j.experience_level,
            "min_years": j.min_years,
            "requirements": j.requirements,
            "skills": j.skills,
            "location": j.location,
            "deadline": j.deadline,
            "channel_username": j.channel_username,
            "channel_label": j.channel_label,
            "post_url": j.post_url,
            "apply_url": j.apply_url,
            "is_remote": j.is_remote,
            "posted_at": j.posted_at,
            "raw_text": j.raw_text,
        }

    async def handle_health(_: web.Request) -> web.Response:
        return web.Response(text="OK")

    async def handle_board(_: web.Request) -> web.Response:
        return web.Response(text=render_jobs_page(), content_type="text/html")

    async def handle_cv_page(_: web.Request) -> web.Response:
        return web.Response(text=render_cv_page(), content_type="text/html")

    async def handle_sources_page(_: web.Request) -> web.Response:
        return web.Response(text=render_sources_page(), content_type="text/html")

    async def handle_api_departments(_: web.Request) -> web.Response:
        counts = await db.get_department_counts()
        total = sum(counts.values())
        payload = [
            {
                "id": d.id,
                "name": d.name,
                "emoji": d.emoji,
                "count": counts.get(d.name, 0),
            }
            for d in all_depts
        ]
        return web.json_response({"total": total, "departments": payload})

    async def handle_api_sources(_: web.Request) -> web.Response:
        channels = [
            {"username": c.username, "label": c.label}
            for c in load_channels(channels_path)
            if c.enabled
        ]
        remote_sources = [
            {"id": s.id, "label": s.label, "type": s.source_type, "max_posts": s.max_posts}
            for s in load_remote_sources(remote_path)
            if s.enabled
        ]
        return web.json_response(
            {
                "bot_username": bot_username,
                "channels": channels,
                "remote_sources": remote_sources,
            }
        )

    async def handle_api_jobs(request: web.Request) -> web.Response:
        dept = request.query.get("department", "All").strip()
        exp = request.query.get("experience", "Any").strip()
        scope = request.query.get("scope", "all").strip().lower()
        q = request.query.get("q", "").strip()
        try:
            limit = min(50, max(1, int(request.query.get("limit", "20"))))
            offset = max(0, int(request.query.get("offset", "0")))
        except ValueError:
            limit, offset = 20, 0

        remote_only: Optional[bool] = None
        if scope == "remote":
            remote_only = True
        elif scope == "local":
            remote_only = False

        jobs, total = await db.list_jobs(
            department=None if dept in {"", "All"} else dept,
            experience_level=None if exp in {"", "Any"} else exp,
            query=q or None,
            remote_only=remote_only,
            limit=limit,
            offset=offset,
        )
        return web.json_response({"total": total, "jobs": [_serialize_job(j) for j in jobs]})

    async def handle_api_job_detail(request: web.Request) -> web.Response:
        try:
            job_id = int(request.match_info["job_id"])
        except ValueError:
            return web.json_response({"error": "Invalid job ID"}, status=400)
        job = await db.get_job_by_id(job_id)
        if not job:
            return web.json_response({"error": "Not found"}, status=404)
        return web.json_response(_serialize_job(job))

    async def handle_api_cv_analyze(request: web.Request) -> web.Response:
        try:
            body: dict[str, Any] = await request.json()
        except Exception:
            return web.json_response({"error": "Invalid JSON body"}, status=400)
        cv_payload = body.get("cv") if isinstance(body.get("cv"), dict) else body
        target_keywords = body.get("target_keywords")
        if not isinstance(target_keywords, list):
            target_keywords = None
        return web.json_response(analyze_cv_ats(cv_payload, target_keywords=target_keywords))

    async def handle_api_cv_pdf(request: web.Request) -> web.Response:
        try:
            body: dict[str, Any] = await request.json()
        except Exception:
            return web.json_response({"error": "Invalid JSON body"}, status=400)
        cv_payload = body.get("cv") if isinstance(body.get("cv"), dict) else body
        cv = normalize_cv_data(cv_payload)
        pdf_bytes = generate_cv_pdf(cv)
        safe_name = re.sub(r"[^a-zA-Z0-9]+", "_", cv["personal"]["full_name"]).strip("_") or "Candidate"
        filename = f"{safe_name}_{cv['template']}.pdf"
        return web.Response(
            body=pdf_bytes,
            content_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Cache-Control": "no-store",
            },
        )

    async def handle_api_cv_send_bot(request: web.Request) -> web.Response:
        if bot is None:
            return web.json_response({"error": "Bot instance unavailable"}, status=503)
        try:
            body: dict[str, Any] = await request.json()
        except Exception:
            return web.json_response({"error": "Invalid JSON body"}, status=400)

        init_data = str(body.get("init_data") or "")
        telegram_id = verify_telegram_webapp_init_data(init_data, bot.token)
        if telegram_id is None:
            return web.json_response({"error": "Invalid Telegram WebApp auth"}, status=401)

        from aiogram.types import BufferedInputFile

        cv_payload = body.get("cv") if isinstance(body.get("cv"), dict) else body
        target_keywords = body.get("target_keywords")
        if not isinstance(target_keywords, list):
            target_keywords = None

        cv = normalize_cv_data(cv_payload)
        await db.save_user_cv(telegram_id, cv, template=cv["template"])
        pdf_bytes = generate_cv_pdf(cv)
        ats = analyze_cv_ats(cv, target_keywords=target_keywords)
        safe_name = re.sub(r"[^a-zA-Z0-9]+", "_", cv["personal"]["full_name"]).strip("_") or "Candidate"
        filename = f"{safe_name}_{cv['template']}.pdf"
        await bot.send_document(
            chat_id=telegram_id,
            document=BufferedInputFile(pdf_bytes, filename=filename),
            caption=f"<b>Your {cv['template']} CV PDF</b> (ATS Score: <code>{ats['score']}/100</code>)\nBuilt in Visual CV Studio — send /cv anytime to edit in chat.",
        )
        return web.json_response({"ok": True, "score": ats["score"]})

    app = web.Application()
    app.router.add_get("/", handle_board)
    app.router.add_get("/app", handle_board)
    app.router.add_get("/cv", handle_cv_page)
    app.router.add_get("/sources", handle_sources_page)
    app.router.add_get("/health", handle_health)
    app.router.add_get("/api/departments", handle_api_departments)
    app.router.add_get("/api/sources", handle_api_sources)
    app.router.add_get("/api/jobs", handle_api_jobs)
    app.router.add_get("/api/jobs/{job_id}", handle_api_job_detail)
    app.router.add_post("/api/cv/analyze", handle_api_cv_analyze)
    app.router.add_post("/api/cv/pdf", handle_api_cv_pdf)
    app.router.add_post("/api/cv/send-bot", handle_api_cv_send_bot)
    return app


async def start_web_server(
    db: Database,
    departments: list[DepartmentConfig],
    fallback: DepartmentConfig,
    port: Optional[int] = None,
    channels_config_path: Optional[Path] = None,
    remote_sources_config_path: Optional[Path] = None,
    bot_username: Optional[str] = None,
    bot: Optional["Bot"] = None,
) -> web.AppRunner:
    app = create_web_app(
        db,
        departments,
        fallback,
        channels_config_path=channels_config_path,
        remote_sources_config_path=remote_sources_config_path,
        bot_username=bot_username,
        bot=bot,
    )
    runner = web.AppRunner(app)
    await runner.setup()
    bind_port = port or int(os.getenv("PORT", "10000"))
    site = web.TCPSite(runner, "0.0.0.0", bind_port)
    await site.start()
    logger.info("Web Job Board & healthcheck server listening on 0.0.0.0:%s", bind_port)
    return runner
