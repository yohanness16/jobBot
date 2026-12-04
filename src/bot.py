from __future__ import annotations

import html
from pathlib import Path

from aiogram import F, Router
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from src.config import load_channels
from src.database import Database
from src.formatter import format_job_card, format_user_profile
from src.models import DepartmentConfig

EXPERIENCE_LEVELS = [
    "Any",
    "Entry / Junior",
    "Mid-Level",
    "Senior",
]


def _build_departments_keyboard(
    departments: list[DepartmentConfig],
    selected: list[str],
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    row: list[InlineKeyboardButton] = []
    for dept in departments:
        checked = "✅" if dept.name in selected else "⬜"
        btn = InlineKeyboardButton(
            text=f"{checked} {dept.emoji} {dept.name}",
            callback_data=f"dept_toggle:{dept.id}",
        )
        row.append(btn)
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)

    rows.append([InlineKeyboardButton(text="✔ Done / View Profile", callback_data="dept_done")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def _build_experience_keyboard(current: str) -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton(
                text=f"{'✅ ' if lvl == current else ''}{lvl}",
                callback_data=f"exp_set:{lvl}",
            )
        ]
        for lvl in EXPERIENCE_LEVELS
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def create_bot_router(
    db: Database,
    departments: list[DepartmentConfig],
    fallback_dept: DepartmentConfig,
    channels_config_path: Path,
) -> Router:
    router = Router()
    all_depts = departments + [fallback_dept]
    dept_by_id = {d.id: d for d in all_depts}
    dept_emojis = {d.name: d.emoji for d in all_depts}

    @router.message(CommandStart())
    async def cmd_start(message: Message) -> None:
        if not message.from_user:
            return
        user = await db.upsert_user(
            telegram_id=message.from_user.id,
            username=message.from_user.username,
            full_name=message.from_user.full_name,
        )
        welcome = (
            f"Hi <b>{html.escape(user.full_name)}</b>! 👋\n\n"
            "I monitor multiple Telegram job channels, extract job requirements, "
            "classify listings by department, and send you only the jobs that match your profile.\n\n"
            "<b>Step 1:</b> Tap your preferred department(s) below to register for alerts.\n"
            "<b>Step 2:</b> Optionally set your experience level (/experience) or custom reference keywords (/keywords)."
        )
        await message.answer(
            welcome,
            reply_markup=_build_departments_keyboard(all_depts, user.departments),
        )

    @router.message(Command("departments"))
    async def cmd_departments(message: Message) -> None:
        if not message.from_user:
            return
        user = await db.upsert_user(
            telegram_id=message.from_user.id,
            username=message.from_user.username,
            full_name=message.from_user.full_name,
        )
        await message.answer(
            "Select one or more departments you want job alerts for:",
            reply_markup=_build_departments_keyboard(all_depts, user.departments),
        )

    @router.callback_query(F.data.startswith("dept_toggle:"))
    async def cb_toggle_department(callback: CallbackQuery) -> None:
        if not callback.from_user or not callback.data:
            return
        dept_id = callback.data.split(":", 1)[1]
        dept = dept_by_id.get(dept_id)
        if not dept:
            await callback.answer("Unknown department.")
            return

        user = await db.upsert_user(
            telegram_id=callback.from_user.id,
            username=callback.from_user.username,
            full_name=callback.from_user.full_name,
        )
        selected = list(user.departments)
        if dept.name in selected:
            selected.remove(dept.name)
            action = f"Removed {dept.name}"
        else:
            selected.append(dept.name)
            action = f"Added {dept.name}"

        await db.update_user_departments(user.telegram_id, selected)
        if callback.message:
            await callback.message.edit_reply_markup(
                reply_markup=_build_departments_keyboard(all_depts, selected)
            )
        await callback.answer(action)

    @router.callback_query(F.data == "dept_done")
    async def cb_dept_done(callback: CallbackQuery) -> None:
        if not callback.from_user:
            return
        user = await db.get_user(callback.from_user.id)
        if user and callback.message:
            await callback.message.edit_text(format_user_profile(user, all_depts))
        await callback.answer("Preferences saved!")

    @router.message(Command("experience"))
    async def cmd_experience(message: Message) -> None:
        if not message.from_user:
            return
        user = await db.upsert_user(
            telegram_id=message.from_user.id,
            username=message.from_user.username,
            full_name=message.from_user.full_name,
        )
        await message.answer(
            "Choose your preferred experience level filter:",
            reply_markup=_build_experience_keyboard(user.experience_level),
        )

    @router.callback_query(F.data.startswith("exp_set:"))
    async def cb_set_experience(callback: CallbackQuery) -> None:
        if not callback.from_user or not callback.data:
            return
        level = callback.data.split(":", 1)[1]
        if level not in EXPERIENCE_LEVELS:
            await callback.answer("Invalid option.")
            return
        await db.upsert_user(
            telegram_id=callback.from_user.id,
            username=callback.from_user.username,
            full_name=callback.from_user.full_name,
        )
        await db.update_user_experience(callback.from_user.id, level)
        if callback.message:
            await callback.message.edit_text(
                f"✅ Experience filter updated to: <b>{html.escape(level)}</b>\n\n"
                "Use /profile to review all your settings or /latest to see matching jobs."
            )
        await callback.answer(f"Set to {level}")

    @router.message(Command("keywords"))
    async def cmd_keywords(message: Message, command: CommandObject) -> None:
        if not message.from_user:
            return
        user = await db.upsert_user(
            telegram_id=message.from_user.id,
            username=message.from_user.username,
            full_name=message.from_user.full_name,
        )
        args = (command.args or "").strip()
        if not args:
            current = ", ".join(user.keywords) if user.keywords else "None"
            await message.answer(
                f"<b>Current reference keywords:</b> {html.escape(current)}\n\n"
                "To narrow your alerts to specific skills or roles, send:\n"
                "<code>/keywords python, django, remote</code>\n\n"
                "To clear keywords and receive all jobs in your department:\n"
                "<code>/keywords clear</code>"
            )
            return

        if args.lower() in {"clear", "none", "reset"}:
            await db.update_user_keywords(user.telegram_id, [])
            await message.answer("✅ Reference keywords cleared. You will receive all jobs matching your department(s) and experience.")
            return

        kws = [k.strip() for k in args.split(",") if k.strip()][:15]
        await db.update_user_keywords(user.telegram_id, kws)
        await message.answer(
            f"✅ Reference keywords saved: <code>{html.escape(', '.join(kws))}</code>\n"
            "You'll only be alerted when a matching department job mentions at least one of these terms."
        )

    @router.message(Command("search"))
    async def cmd_search(message: Message, command: CommandObject) -> None:
        query = (command.args or "").strip()
        if not query:
            await message.answer(
                "Please provide a search term. Example:\n"
                "<code>/search python</code> or <code>/search accountant</code>"
            )
            return

        jobs = await db.search_jobs(query=query, limit=5)
        if not jobs:
            await message.answer(f"No stored jobs matched <b>{html.escape(query)}</b> yet.")
            return

        await message.answer(f"Found <b>{len(jobs)}</b> recent job(s) matching <b>{html.escape(query)}</b>:")
        for job in jobs:
            await message.answer(format_job_card(job, dept_emojis), disable_web_page_preview=True)

    @router.message(Command("latest"))
    async def cmd_latest(message: Message) -> None:
        if not message.from_user:
            return
        user = await db.upsert_user(
            telegram_id=message.from_user.id,
            username=message.from_user.username,
            full_name=message.from_user.full_name,
        )
        if not user.departments:
            await message.answer("You haven't registered any preferred departments yet. Use /departments to pick one!")
            return

        jobs = await db.get_latest_jobs_for_user(user, limit=5)
        if not jobs:
            await message.answer(
                "No recent jobs match your current filters yet. I'll notify you automatically as soon as one is posted!"
            )
            return

        await message.answer(f"Here are the <b>{len(jobs)}</b> latest jobs matching your profile:")
        for job in jobs:
            await message.answer(format_job_card(job, dept_emojis), disable_web_page_preview=True)

    @router.message(Command("profile"))
    async def cmd_profile(message: Message) -> None:
        if not message.from_user:
            return
        user = await db.upsert_user(
            telegram_id=message.from_user.id,
            username=message.from_user.username,
            full_name=message.from_user.full_name,
        )
        await message.answer(format_user_profile(user, all_depts))

    @router.message(Command("pause"))
    async def cmd_pause(message: Message) -> None:
        if not message.from_user:
            return
        await db.upsert_user(message.from_user.id, message.from_user.username, message.from_user.full_name)
        await db.set_user_active(message.from_user.id, False)
        await message.answer("⏸ Automatic job alerts paused. Use /resume anytime to turn them back on.")

    @router.message(Command("resume"))
    async def cmd_resume(message: Message) -> None:
        if not message.from_user:
            return
        await db.upsert_user(message.from_user.id, message.from_user.username, message.from_user.full_name)
        await db.set_user_active(message.from_user.id, True)
        await message.answer("▶️ Automatic job alerts resumed!")

    @router.message(Command("channels"))
    async def cmd_channels(message: Message) -> None:
        channels = [c for c in load_channels(channels_config_path) if c.enabled]
        if not channels:
            await message.answer(
                "No active channels are configured yet. Add public channel usernames to <code>config/channels.json</code>."
            )
            return
        lines = ["<b>Currently Monitored Channels:</b>"]
        for c in channels:
            lines.append(f"• {html.escape(c.label)} (<code>@{html.escape(c.username)}</code>)")
        await message.answer("\n".join(lines))

    @router.message(Command("help"))
    async def cmd_help(message: Message) -> None:
        await message.answer(
            "<b>Available Commands</b>\n\n"
            "/start — Welcome & quick department registration\n"
            "/departments — Pick or update your preferred department(s)\n"
            "/experience — Filter by experience level (Junior, Mid, Senior, Any)\n"
            "/keywords — Set custom reference keywords (e.g. <code>/keywords python, remote</code>)\n"
            "/latest — View the latest jobs matching your profile\n"
            "/search &lt;term&gt; — Search all indexed jobs by keyword\n"
            "/profile — View your saved preferences\n"
            "/channels — See which Telegram channels are monitored\n"
            "/pause / /resume — Turn live notifications off or on"
        )

    return router
