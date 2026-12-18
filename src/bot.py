from __future__ import annotations

import html
from pathlib import Path
from typing import Optional
from urllib.parse import quote

from aiogram import F, Router
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    BotCommand,
    CallbackQuery,
    FSInputFile,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
    WebAppInfo,
)

from src.config import load_channels, load_remote_sources
from src.cv_bot import create_cv_router, open_cv_for_job, open_cv_menu
from src.database import Database
from src.formatter import format_job_card, format_user_profile
from src.models import ClassifiedJob, DepartmentConfig

EXPERIENCE_LEVELS = [
    "Any",
    "Entry",
    "Junior",
    "Mid-Level",
    "Senior",
]

WELCOME_IMAGE_PATH = Path(__file__).resolve().parent.parent / "assets" / "welcome_banner.jpg"

BOT_SHORT_DESCRIPTION = (
    "Real-time Ethiopian and remote job alerts, filtered by department, experience level, and skills."
)

BOT_DESCRIPTION = (
    "Job Finder Bot\n\n"
    "I monitor top Ethiopian and remote job channels around the clock, extract job titles, "
    "experience levels (Entry, Junior, Mid-Level, Senior), skills, and deadlines, and send you "
    "alerts tailored to your field.\n\n"
    "Features:\n"
    "- Filter by department (IT, Engineering, Finance, Healthcare, Remote & more)\n"
    "- Filter by experience level and custom keywords\n"
    "- Automatic duplicate removal across channels\n"
    "- Interactive Job Board inside Telegram\n\n"
    "Tap Start to select your departments."
)

BOT_COMMANDS = [
    BotCommand(command="start", description="Open menu & register departments"),
    BotCommand(command="board", description="Open visual HTML Job Board inside Telegram"),
    BotCommand(command="cv", description="Build & download an ATS or Modern CV PDF"),
    BotCommand(command="latest", description="Latest jobs matching your profile"),
    BotCommand(command="departments", description="Choose preferred department(s)"),
    BotCommand(command="experience", description="Filter by experience level"),
    BotCommand(command="keywords", description="Set custom skill/role keywords"),
    BotCommand(command="search", description="Search jobs by keyword"),
    BotCommand(command="profile", description="View your saved profile"),
    BotCommand(command="channels", description="List monitored job channels"),
    BotCommand(command="invite", description="Invite friends & share the bot"),
    BotCommand(command="pause", description="Pause live job alerts"),
    BotCommand(command="resume", description="Resume live job alerts"),
    BotCommand(command="help", description="Show help & commands"),
]


def build_main_keyboard(web_app_url: Optional[str] = None) -> ReplyKeyboardMarkup:
    """Persistent bottom button menu so users can navigate smoothly without typing commands."""
    row1 = [KeyboardButton(text="🔥 Latest Jobs")]
    if web_app_url and web_app_url.startswith("https://"):
        row1.append(KeyboardButton(text="🌐 Open Job Board", web_app=WebAppInfo(url=web_app_url)))
    else:
        row1.append(KeyboardButton(text="🔍 Search Jobs"))

    return ReplyKeyboardMarkup(
        keyboard=[
            row1,
            [KeyboardButton(text="📄 ATS CV Maker"), KeyboardButton(text="🏢 Departments")],
            [KeyboardButton(text="🎯 Experience"), KeyboardButton(text="👤 My Profile")],
            [KeyboardButton(text="📢 Channels"), KeyboardButton(text="🤝 Invite Friends")],
            [KeyboardButton(text="⏸ Pause / ▶️ Resume"), KeyboardButton(text="❓ Help")],
        ],
        resize_keyboard=True,
        input_field_placeholder="Tap a button or type /search <keyword>...",
    )


def build_job_card_buttons(job: ClassifiedJob, web_app_url: Optional[str] = None) -> InlineKeyboardMarkup:
    row: list[InlineKeyboardButton] = []
    if job.apply_url and job.apply_url != job.post_url:
        row.append(InlineKeyboardButton(text="🚀 Apply Direct", url=job.apply_url))
        row.append(InlineKeyboardButton(text="📩 Source Post", url=job.post_url))
    else:
        row.append(InlineKeyboardButton(text="📩 View Original Post", url=job.post_url))
    if web_app_url and web_app_url.startswith("https://"):
        row.append(InlineKeyboardButton(text="🌐 All Jobs", web_app=WebAppInfo(url=web_app_url)))
    rows = [row]
    if job.job_id is not None:
        rows.append([InlineKeyboardButton(text="📄 Tailor ATS CV (PDF)", callback_data=f"cv_for_job:{job.job_id}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def build_channel_job_buttons(
    job: ClassifiedJob,
    web_app_url: Optional[str] = None,
    bot_username: Optional[str] = None,
) -> InlineKeyboardMarkup:
    """Build inline buttons safe for public Telegram channels (URL buttons only; WebAppInfo is not allowed in channels)."""
    row1: list[InlineKeyboardButton] = []
    if job.apply_url and job.apply_url != job.post_url:
        row1.append(InlineKeyboardButton(text="🚀 Apply Direct", url=job.apply_url))
        row1.append(InlineKeyboardButton(text="📩 Source Post", url=job.post_url))
    else:
        row1.append(InlineKeyboardButton(text="📩 View Original Post", url=job.post_url))
    if web_app_url and web_app_url.startswith("https://"):
        row1.append(InlineKeyboardButton(text="🌐 Browse Job Board", url=web_app_url))

    rows = [row1]
    if bot_username:
        share_text = quote(f"💼 {job.title} ({job.department}) — Find more jobs on @{bot_username}")
        share_url = f"https://t.me/share/url?url={quote(job.post_url)}&text={share_text}"
        rows.append(
            [
                InlineKeyboardButton(
                    text="🔔 Get Custom Alerts",
                    url=f"https://t.me/{bot_username}?start=channel",
                ),
                InlineKeyboardButton(text="📤 Share Job", url=share_url),
            ]
        )
    return InlineKeyboardMarkup(inline_keyboard=rows)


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

    rows.append([InlineKeyboardButton(text="✔ Save & View Profile", callback_data="dept_done")])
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
    web_app_url: Optional[str] = None,
    bot_username: Optional[str] = None,
    remote_sources_config_path: Optional[Path] = None,
) -> Router:
    router = Router()
    router.include_router(create_cv_router(db=db, web_app_url=web_app_url))
    all_depts = departments + [fallback_dept]
    dept_by_id = {d.id: d for d in all_depts}
    dept_emojis = {d.name: d.emoji for d in all_depts}
    main_kb = build_main_keyboard(web_app_url)

    @router.message(CommandStart())
    async def cmd_start(message: Message, command: CommandObject, state: FSMContext) -> None:
        if not message.from_user:
            return
        user = await db.upsert_user(
            telegram_id=message.from_user.id,
            username=message.from_user.username,
            full_name=message.from_user.full_name,
        )
        arg = (command.args or "").strip()
        if arg == "cv":
            await open_cv_menu(message, db, user.telegram_id, state, web_app_url=web_app_url)
            return
        if arg.startswith("cv_job_"):
            try:
                job_id = int(arg.removeprefix("cv_job_"))
                await open_cv_for_job(message, db, user.telegram_id, job_id, state)
                return
            except ValueError:
                pass
        welcome_text = (
            f"Welcome, <b>{html.escape(user.full_name)}</b>.\n\n"
            "I monitor Ethiopian and remote job channels, extract requirements and experience levels, "
            "and send you alerts that match your profile.\n\n"
            "Use the menu below anytime, or select your preferred departments now to begin."
        )
        if WELCOME_IMAGE_PATH.exists():
            await message.answer_photo(
                photo=FSInputFile(WELCOME_IMAGE_PATH),
                caption=welcome_text,
                reply_markup=main_kb,
            )
        else:
            await message.answer(welcome_text, reply_markup=main_kb)
        await message.answer(
            "<b>Select your preferred department(s):</b>",
            reply_markup=_build_departments_keyboard(all_depts, user.departments),
        )

    @router.message(Command("board"))
    async def cmd_board(message: Message) -> None:
        if web_app_url and web_app_url.startswith("https://"):
            kb = InlineKeyboardMarkup(
                inline_keyboard=[
                    [InlineKeyboardButton(text="🌐 Open Live Job Board", web_app=WebAppInfo(url=web_app_url))]
                ]
            )
            await message.answer(
                "Tap below to browse, filter, and search all live jobs inside Telegram:",
                reply_markup=kb,
            )
        else:
            await message.answer(
                "The visual HTML Job Board is running locally on <code>http://localhost:10000/app</code>.\n"
                "Once deployed on Render (HTTPS), Telegram will automatically open it inside the bot!"
            )

    @router.message(Command("departments"))
    @router.message(F.text == "🏢 Departments")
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
    @router.message(F.text == "🎯 Experience")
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
                "Tap <b>🔥 Latest Jobs</b> to see matching vacancies!"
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
                "To clear keywords:\n"
                "<code>/keywords clear</code>"
            )
            return

        if args.lower() in {"clear", "none", "reset"}:
            await db.update_user_keywords(user.telegram_id, [])
            await message.answer("✅ Reference keywords cleared.")
            return

        kws = [k.strip() for k in args.split(",") if k.strip()][:15]
        await db.update_user_keywords(user.telegram_id, kws)
        await message.answer(
            f"✅ Reference keywords saved: <code>{html.escape(', '.join(kws))}</code>\n"
            "You'll only be alerted when a matching department job mentions at least one of these terms."
        )

    @router.message(F.text == "🔍 Search Jobs")
    async def btn_search_prompt(message: Message) -> None:
        await message.answer(
            "Send <code>/search</code> followed by any skill, role, or company.\n"
            "Example: <code>/search python</code> or <code>/search accountant</code>"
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
            await message.answer(
                format_job_card(job, dept_emojis),
                disable_web_page_preview=True,
                reply_markup=build_job_card_buttons(job, web_app_url),
            )

    @router.message(Command("latest"))
    @router.message(F.text == "🔥 Latest Jobs")
    async def cmd_latest(message: Message) -> None:
        if not message.from_user:
            return
        user = await db.upsert_user(
            telegram_id=message.from_user.id,
            username=message.from_user.username,
            full_name=message.from_user.full_name,
        )
        if not user.departments:
            await message.answer(
                "You haven't registered any preferred departments yet. Tap your department(s) below:",
                reply_markup=_build_departments_keyboard(all_depts, user.departments),
            )
            return

        jobs = await db.get_latest_jobs_for_user(user, limit=5)
        if not jobs:
            await message.answer(
                "No recent jobs match your current filters yet. I'll notify you automatically as soon as one is posted!"
            )
            return

        await message.answer(f"Here are the <b>{len(jobs)}</b> latest jobs matching your profile:")
        for job in jobs:
            await message.answer(
                format_job_card(job, dept_emojis),
                disable_web_page_preview=True,
                reply_markup=build_job_card_buttons(job, web_app_url),
            )

    @router.message(Command("profile"))
    @router.message(F.text == "👤 My Profile")
    async def cmd_profile(message: Message) -> None:
        if not message.from_user:
            return
        user = await db.upsert_user(
            telegram_id=message.from_user.id,
            username=message.from_user.username,
            full_name=message.from_user.full_name,
        )
        await message.answer(format_user_profile(user, all_depts), reply_markup=main_kb)

    @router.message(F.text == "⏸ Pause / ▶️ Resume")
    async def btn_toggle_active(message: Message) -> None:
        if not message.from_user:
            return
        user = await db.upsert_user(message.from_user.id, message.from_user.username, message.from_user.full_name)
        new_state = not user.is_active
        await db.set_user_active(user.telegram_id, new_state)
        if new_state:
            await message.answer("▶️ Automatic job alerts <b>resumed</b>!")
        else:
            await message.answer("⏸ Automatic job alerts <b>paused</b>. Tap the button again anytime to resume.")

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
    @router.message(F.text == "📢 Channels")
    async def cmd_channels(message: Message) -> None:
        channels = [c for c in load_channels(channels_config_path) if c.enabled]
        remote_sources = (
            [s for s in load_remote_sources(remote_sources_config_path) if s.enabled]
            if remote_sources_config_path
            else []
        )
        if not channels and not remote_sources:
            await message.answer(
                "No active channels or remote job sites are configured yet."
            )
            return
        lines: list[str] = []
        if channels:
            lines.append("<b>Monitored Ethiopian Telegram Channels:</b>")
            for c in channels:
                lines.append(f"• {html.escape(c.label)} (<code>@{html.escape(c.username)}</code>)")
        if remote_sources:
            if lines:
                lines.append("")
            lines.append("<b>Monitored Remote Job Sites (Direct Feeds):</b>")
            for s in remote_sources:
                lines.append(f"• 🌍 {html.escape(s.label)} (max {s.max_posts}/cycle)")
        await message.answer("\n".join(lines))

    @router.message(Command("invite"))
    @router.message(F.text == "🤝 Invite Friends")
    async def cmd_invite(message: Message) -> None:
        if not message.from_user:
            return
        uname = bot_username or "alljobsfinderbot"
        invite_url = f"https://t.me/{uname}?start=ref_{message.from_user.id}"
        share_text = quote(
            "🔥 I'm using this free Telegram bot that sends real-time Ethiopian & remote job alerts "
            "filtered by department and experience level! Try it:"
        )
        share_url = f"https://t.me/share/url?url={quote(invite_url)}&text={share_text}"
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="📤 Share with Friends", url=share_url)],
                [
                    InlineKeyboardButton(text="💻 IT Channel", url="https://t.me/ALLITJOBS9"),
                    InlineKeyboardButton(text="⚙️ Engineering Channel", url="https://t.me/ALLENGINEERINGJOBS9"),
                ],
            ]
        )
        await message.answer(
            "<b>🤝 Invite Friends &amp; Grow the Community</b>\n\n"
            "Share your personal invite link with classmates, colleagues, or job-hunting groups:\n"
            f"<code>{html.escape(invite_url)}</code>\n\n"
            "You can also share our live department channels:\n"
            "• 💻 <b>IT &amp; Software:</b> @ALLITJOBS9\n"
            "• ⚙️ <b>Engineering:</b> @ALLENGINEERINGJOBS9",
            reply_markup=kb,
        )

    @router.message(Command("help"))
    @router.message(F.text == "❓ Help")
    async def cmd_help(message: Message) -> None:
        await message.answer(
            "<b>Available Commands & Buttons</b>\n\n"
            "/start — Open button menu & register departments\n"
            "/board — Open the visual HTML Job Board inside Telegram\n"
            "/cv — Guided ATS & Modern CV Maker with PDF download\n"
            "/latest — View latest jobs matching your profile\n"
            "/departments — Pick or update preferred department(s)\n"
            "/experience — Filter by experience level (Entry, Junior, Mid, Senior, Any)\n"
            "/keywords — Set custom reference keywords (e.g. <code>/keywords python, remote</code>)\n"
            "/search &lt;term&gt; — Search all indexed jobs by keyword\n"
            "/profile — View your saved preferences\n"
            "/channels — See which Telegram channels are monitored\n"
            "/pause / /resume — Turn live notifications off or on",
            reply_markup=main_kb,
        )

    return router
