from __future__ import annotations

import html
import re
from typing import Any, Optional

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    BufferedInputFile,
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
    WebAppInfo,
)

from src.cv_pdf import CV_TEMPLATES, analyze_cv_ats, generate_cv_pdf, normalize_cv_data
from src.database import Database


class CVWizardState(StatesGroup):
    choosing_template = State()
    target_role = State()
    full_name = State()
    email = State()
    phone = State()
    location = State()
    linkedin = State()
    summary = State()
    exp_title = State()
    exp_company = State()
    exp_location = State()
    exp_start = State()
    exp_end = State()
    exp_bullets = State()
    exp_more = State()
    edu_degree = State()
    edu_school = State()
    edu_start = State()
    edu_end = State()
    edu_more = State()
    skills = State()
    proj_name = State()
    proj_tech = State()
    proj_date = State()
    proj_bullets = State()
    proj_more = State()
    certifications = State()
    languages = State()


def _skip_kb(callback_data: str, label: str = "⏭ Skip") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=label, callback_data=callback_data)]]
    )


def _template_kb(prefix: str = "cv_tpl:") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📄 ATS Classic (Best for ATS Portals)", callback_data=f"{prefix}ats_classic")],
            [InlineKeyboardButton(text="✨ Modern Minimal (Clean Accent)", callback_data=f"{prefix}modern_minimal")],
            [InlineKeyboardButton(text="⚡ Executive / Tech (Impact Banner)", callback_data=f"{prefix}executive_tech")],
        ]
    )


def _safe_filename(full_name: str, template: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", (full_name or "Candidate").strip()).strip("_") or "Candidate"
    return f"{slug}_{template}.pdf"


def _empty_cv_payload(target_role: str = "") -> dict[str, Any]:
    return {
        "template": "ats_classic",
        "target_role": target_role,
        "personal": {"headline": target_role} if target_role else {},
        "summary": "",
        "experiences": [],
        "education": [],
        "skills": [],
        "projects": [],
        "certifications": [],
        "languages": [],
    }


async def deliver_cv_pdf(
    target_message: Message,
    db: Database,
    telegram_id: int,
    raw_cv: dict[str, Any],
    target_keywords: Optional[list[str]] = None,
) -> None:
    """Persist CV draft, generate ATS-parseable PDF, and send the downloadable PDF inside Telegram."""
    cv = normalize_cv_data(raw_cv)
    await db.save_user_cv(telegram_id, cv, template=cv["template"])
    pdf_bytes = generate_cv_pdf(cv)
    ats = analyze_cv_ats(cv, target_keywords=target_keywords)

    checks_lines = "\n".join(
        f"{'✅' if c['ok'] else '⚠️'} {html.escape(c['label'])}"
        for c in ats["checks"]
    )
    tpl_name = CV_TEMPLATES.get(cv["template"], {}).get("name", cv["template"])
    filename = _safe_filename(cv["personal"]["full_name"], cv["template"])

    kw_line = ""
    if ats.get("keyword_match_pct") is not None:
        matched = ", ".join(ats["matched_keywords"]) or "None"
        missing = ", ".join(ats["missing_keywords"]) or "None"
        kw_line = (
            f"\n<b>Target Job Keyword Match:</b> <code>{ats['keyword_match_pct']}%</code>\n"
            f"• Matched: <code>{html.escape(matched)}</code>\n"
            f"• Missing: <code>{html.escape(missing)}</code>\n"
        )

    post_actions = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🎨 Switch Style & Re-export", callback_data="cv_switch_tpl_saved"),
                InlineKeyboardButton(text="➕ Add Experience", callback_data="cv_add_exp_saved"),
            ],
            [
                InlineKeyboardButton(text="✏️ Edit CV Sections", callback_data="cv_edit_menu"),
                InlineKeyboardButton(text="🆕 Start New CV", callback_data="cv_start_new"),
            ],
        ]
    )

    await target_message.answer_document(
        document=BufferedInputFile(pdf_bytes, filename=filename),
        caption=(
            f"<b>Your {html.escape(tpl_name)} CV PDF is ready!</b>\n\n"
            f"<b>ATS Readiness Score:</b> <code>{ats['score']}/100</code>\n"
            f"{checks_lines}"
            f"{kw_line}\n"
            "Tap below anytime to edit a section, add more experience, or export another style."
        ),
        reply_markup=post_actions,
    )


def _resolve_cv_webapp_url(web_app_url: Optional[str]) -> Optional[str]:
    if not web_app_url or not web_app_url.startswith("https://"):
        return None
    base = web_app_url.rstrip("/")
    if base.endswith("/app"):
        return base[:-4] + "/cv"
    return base + "/cv"


async def open_cv_menu(
    message: Message,
    db: Database,
    telegram_id: int,
    state: FSMContext,
    web_app_url: Optional[str] = None,
) -> None:
    await state.clear()
    existing = await db.get_user_cv(telegram_id)

    rows: list[list[InlineKeyboardButton]] = []
    if existing:
        rows.append([InlineKeyboardButton(text="📥 Download Saved CV (PDF)", callback_data="cv_export_saved")])
        rows.append([InlineKeyboardButton(text="✏️ Update / Edit Existing CV", callback_data="cv_edit_menu")])
        rows.append([InlineKeyboardButton(text="🎨 Switch Style & Re-export", callback_data="cv_switch_tpl_saved")])
    rows.append([InlineKeyboardButton(text="🆕 Start Guided CV Builder (Bot)", callback_data="cv_start_new")])
    cv_page_url = _resolve_cv_webapp_url(web_app_url)
    if cv_page_url:
        rows.append([InlineKeyboardButton(text="🌐 Open Visual CV Studio", web_app=WebAppInfo(url=cv_page_url))])

    intro = (
        "<b>📄 ATS CV Maker &amp; PDF Builder</b>\n\n"
        "Build right here in Telegram chat (guided Q&amp;A with PDF delivered in chat) "
        "or use the Visual CV Studio page with live preview."
    )
    if existing:
        name = html.escape(existing.get("personal", {}).get("full_name") or "Candidate")
        exp_cnt = len(existing.get("experiences") or [])
        edu_cnt = len(existing.get("education") or [])
        intro += f"\n\n<i>Saved CV found for <b>{name}</b> ({exp_cnt} experience, {edu_cnt} education).</i>"

    await message.answer(intro, reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))


async def open_cv_for_job(
    message: Message,
    db: Database,
    telegram_id: int,
    job_id: int,
    state: FSMContext,
) -> None:
    await state.clear()
    job = await db.get_job_by_id(job_id)
    if not job:
        await open_cv_menu(message, db, telegram_id, state)
        return

    existing = await db.get_user_cv(telegram_id)
    skills_preview = ", ".join(job.skills[:8]) if job.skills else "General"
    if existing:
        await state.set_data({"tailor_job_id": job.job_id, "tailor_skills": job.skills, "tailor_title": job.title})
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="📥 Tailor Saved CV & Send PDF", callback_data=f"cv_tailor_export:{job.job_id}")],
                [InlineKeyboardButton(text="✏️ Update Skills / Summary First", callback_data="cv_edit_menu")],
                [InlineKeyboardButton(text="🆕 Build Fresh CV for This Role", callback_data=f"cv_tailor_new:{job.job_id}")],
            ]
        )
        await message.answer(
            f"<b>📄 Tailor CV for: {html.escape(job.title)}</b>\n"
            f"<b>Detected Job Skills:</b> <code>{html.escape(skills_preview)}</code>\n\n"
            "Your saved CV can be updated with this target role and exported as an ATS-checked PDF immediately.",
            reply_markup=kb,
        )
    else:
        await state.set_data(
            {
                "cv": _empty_cv_payload(target_role=job.title),
                "tailor_skills": job.skills,
                "tailor_title": job.title,
            }
        )
        await state.set_state(CVWizardState.choosing_template)
        await message.answer(
            f"<b>📄 Build CV for: {html.escape(job.title)}</b>\n"
            f"<b>Target Skills:</b> <code>{html.escape(skills_preview)}</code>\n\n"
            "<b>Step 1 — Choose Your CV Style</b>\n"
            "Send /cancel anytime to abort.",
            reply_markup=_template_kb(),
        )


def create_cv_router(db: Database, web_app_url: Optional[str] = None) -> Router:
    router = Router()

    @router.message(Command("cancel"))
    async def cmd_cancel(message: Message, state: FSMContext) -> None:
        current = await state.get_state()
        if current is None:
            await message.answer("Nothing active to cancel.")
            return
        await state.clear()
        await message.answer("❌ CV builder cancelled. Send /cv anytime to resume.")

    @router.message(Command("cv"))
    @router.message(F.text == "📄 ATS CV Maker")
    async def cmd_cv(message: Message, state: FSMContext) -> None:
        if not message.from_user:
            return
        await open_cv_menu(message, db, message.from_user.id, state, web_app_url=web_app_url)

    @router.callback_query(F.data.startswith("cv_for_job:"))
    async def cb_cv_for_job(callback: CallbackQuery, state: FSMContext) -> None:
        if not callback.from_user or not callback.message or not callback.data:
            return
        try:
            job_id = int(callback.data.split(":", 1)[1])
        except ValueError:
            await callback.answer("Invalid job.")
            return
        await callback.answer()
        await open_cv_for_job(callback.message, db, callback.from_user.id, job_id, state)

    @router.callback_query(F.data.startswith("cv_tailor_export:"))
    async def cb_tailor_export(callback: CallbackQuery, state: FSMContext) -> None:
        if not callback.from_user or not callback.message or not callback.data:
            return
        try:
            job_id = int(callback.data.split(":", 1)[1])
        except ValueError:
            await callback.answer("Invalid job.")
            return
        existing = await db.get_user_cv(callback.from_user.id)
        job = await db.get_job_by_id(job_id)
        if not existing or not job:
            await callback.answer("CV or job not found.")
            return
        existing["target_role"] = job.title
        existing.setdefault("personal", {})["headline"] = job.title
        await state.clear()
        await callback.answer("Generating tailored PDF...")
        await deliver_cv_pdf(
            callback.message,
            db,
            callback.from_user.id,
            existing,
            target_keywords=job.skills,
        )

    @router.callback_query(F.data.startswith("cv_tailor_new:"))
    async def cb_tailor_new(callback: CallbackQuery, state: FSMContext) -> None:
        if not callback.message or not callback.data:
            return
        try:
            job_id = int(callback.data.split(":", 1)[1])
        except ValueError:
            await callback.answer("Invalid job.")
            return
        job = await db.get_job_by_id(job_id)
        await state.clear()
        await state.set_data(
            {
                "cv": _empty_cv_payload(target_role=job.title if job else ""),
                "tailor_skills": job.skills if job else [],
                "tailor_title": job.title if job else "",
            }
        )
        await state.set_state(CVWizardState.choosing_template)
        await callback.message.answer(
            "<b>Step 1 — Choose Your CV Style</b>\n"
            "• <b>ATS Classic</b>: Strict single-column monochrome.\n"
            "• <b>Modern Minimal</b>: Clean editorial header accent.\n"
            "• <b>Executive / Tech</b>: High-impact banner + competencies.\n\n"
            "<i>Send /cancel anytime to stop.</i>",
            reply_markup=_template_kb(),
        )
        await callback.answer()

    @router.callback_query(F.data == "cv_export_saved")
    async def cb_export_saved(callback: CallbackQuery) -> None:
        if not callback.from_user or not callback.message:
            return
        existing = await db.get_user_cv(callback.from_user.id)
        if not existing:
            await callback.answer("No saved CV found yet.")
            return
        await callback.answer("Generating PDF...")
        await deliver_cv_pdf(callback.message, db, callback.from_user.id, existing)

    @router.callback_query(F.data == "cv_edit_menu")
    async def cb_edit_menu(callback: CallbackQuery) -> None:
        if not callback.from_user or not callback.message:
            return
        existing = await db.get_user_cv(callback.from_user.id)
        if not existing:
            await callback.answer("No saved CV found.")
            return
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(text="➕ Add Experience", callback_data="cv_add_exp_saved"),
                    InlineKeyboardButton(text="🎓 Add Education", callback_data="cv_add_edu_saved"),
                ],
                [
                    InlineKeyboardButton(text="🚀 Add Project", callback_data="cv_add_proj_saved"),
                    InlineKeyboardButton(text="🛠 Update Skills", callback_data="cv_edit_skills"),
                ],
                [
                    InlineKeyboardButton(text="📝 Update Summary", callback_data="cv_edit_summary"),
                    InlineKeyboardButton(text="🎯 Update Target Role", callback_data="cv_edit_role"),
                ],
                [InlineKeyboardButton(text="📥 Download Updated PDF", callback_data="cv_export_saved")],
            ]
        )
        await callback.message.answer("<b>✏️ Update Your Saved CV</b>\nChoose what you want to update:", reply_markup=kb)
        await callback.answer()

    @router.callback_query(F.data == "cv_switch_tpl_saved")
    async def cb_switch_tpl_saved(callback: CallbackQuery) -> None:
        if not callback.message:
            return
        await callback.message.answer(
            "Choose a template to re-export your saved CV:",
            reply_markup=_template_kb(prefix="cv_reexport:"),
        )
        await callback.answer()

    @router.callback_query(F.data.startswith("cv_reexport:"))
    async def cb_reexport_tpl(callback: CallbackQuery) -> None:
        if not callback.from_user or not callback.message or not callback.data:
            return
        tpl = callback.data.split(":", 1)[1]
        existing = await db.get_user_cv(callback.from_user.id)
        if not existing:
            await callback.answer("No saved CV found.")
            return
        existing["template"] = tpl
        await callback.answer("Exporting...")
        await deliver_cv_pdf(callback.message, db, callback.from_user.id, existing)

    @router.callback_query(F.data == "cv_add_exp_saved")
    async def cb_add_exp_saved(callback: CallbackQuery, state: FSMContext) -> None:
        if not callback.from_user or not callback.message:
            return
        existing = await db.get_user_cv(callback.from_user.id)
        if not existing:
            await callback.answer("No saved CV found.")
            return
        await state.set_data({"cv": normalize_cv_data(existing), "edit_section": "exp"})
        exp_num = len(existing.get("experiences") or []) + 1
        await state.set_state(CVWizardState.exp_title)
        await callback.message.answer(
            f"<b>Work Experience #{exp_num} — Step 1/5: Job Title</b>\n"
            "What was your job title? (e.g., <code>Backend Python Developer</code>)\n"
            "Send /cancel anytime to abort."
        )
        await callback.answer()

    @router.callback_query(F.data == "cv_add_edu_saved")
    async def cb_add_edu_saved(callback: CallbackQuery, state: FSMContext) -> None:
        if not callback.from_user or not callback.message:
            return
        existing = await db.get_user_cv(callback.from_user.id)
        if not existing:
            await callback.answer("No saved CV found.")
            return
        await state.set_data({"cv": normalize_cv_data(existing), "edit_section": "edu"})
        edu_num = len(existing.get("education") or []) + 1
        await state.set_state(CVWizardState.edu_degree)
        await callback.message.answer(
            f"<b>Education #{edu_num} — Step 1/4: Degree / Program</b>\n"
            "Enter your degree or qualification:"
        )
        await callback.answer()

    @router.callback_query(F.data == "cv_add_proj_saved")
    async def cb_add_proj_saved(callback: CallbackQuery, state: FSMContext) -> None:
        if not callback.from_user or not callback.message:
            return
        existing = await db.get_user_cv(callback.from_user.id)
        if not existing:
            await callback.answer("No saved CV found.")
            return
        await state.set_data({"cv": normalize_cv_data(existing), "edit_section": "proj"})
        proj_num = len(existing.get("projects") or []) + 1
        await state.set_state(CVWizardState.proj_name)
        await callback.message.answer(
            f"<b>Project #{proj_num} — Step 1/4: Project Name</b>\n"
            "Enter the project title:"
        )
        await callback.answer()

    @router.callback_query(F.data == "cv_edit_skills")
    async def cb_edit_skills(callback: CallbackQuery, state: FSMContext) -> None:
        if not callback.from_user or not callback.message:
            return
        existing = await db.get_user_cv(callback.from_user.id)
        if not existing:
            await callback.answer("No saved CV found.")
            return
        await state.set_data({"cv": normalize_cv_data(existing), "edit_section": "skills"})
        await state.set_state(CVWizardState.skills)
        current = ", ".join(existing.get("skills") or [])
        await callback.message.answer(
            f"<b>Update Skills</b>\nCurrent: <code>{html.escape(current or 'None')}</code>\n\n"
            "Send your updated comma-separated skills list:"
        )
        await callback.answer()

    @router.callback_query(F.data == "cv_edit_summary")
    async def cb_edit_summary(callback: CallbackQuery, state: FSMContext) -> None:
        if not callback.from_user or not callback.message:
            return
        existing = await db.get_user_cv(callback.from_user.id)
        if not existing:
            await callback.answer("No saved CV found.")
            return
        await state.set_data({"cv": normalize_cv_data(existing), "edit_section": "summary"})
        await state.set_state(CVWizardState.summary)
        await callback.message.answer("<b>Update Professional Summary</b>\nSend your updated 2–4 sentence summary:")
        await callback.answer()

    @router.callback_query(F.data == "cv_edit_role")
    async def cb_edit_role(callback: CallbackQuery, state: FSMContext) -> None:
        if not callback.from_user or not callback.message:
            return
        existing = await db.get_user_cv(callback.from_user.id)
        if not existing:
            await callback.answer("No saved CV found.")
            return
        await state.set_data({"cv": normalize_cv_data(existing), "edit_section": "role"})
        await state.set_state(CVWizardState.target_role)
        await callback.message.answer("<b>Update Target Role / Headline</b>\nSend your target job title:")
        await callback.answer()

    @router.callback_query(F.data == "cv_start_new")
    async def cb_start_new(callback: CallbackQuery, state: FSMContext) -> None:
        if not callback.message:
            return
        await state.clear()
        await state.set_data({"cv": _empty_cv_payload()})
        await state.set_state(CVWizardState.choosing_template)
        await callback.message.answer(
            "<b>Step 1 — Choose Your CV Style</b>\n"
            "• <b>ATS Classic</b>: Best for automated HR/ATS portals.\n"
            "• <b>Modern Minimal</b>: Clean accent bar &amp; modern hierarchy.\n"
            "• <b>Executive / Tech</b>: High-impact banner + competencies.\n\n"
            "<i>Send /cancel anytime to stop.</i>",
            reply_markup=_template_kb(),
        )
        await callback.answer()

    @router.callback_query(CVWizardState.choosing_template, F.data.startswith("cv_tpl:"))
    async def fsm_pick_template(callback: CallbackQuery, state: FSMContext) -> None:
        if not callback.data or not callback.message:
            return
        tpl = callback.data.split(":", 1)[1]
        data = await state.get_data()
        data["cv"]["template"] = tpl if tpl in CV_TEMPLATES else "ats_classic"
        await state.set_data(data)

        if data["cv"].get("target_role"):
            await state.set_state(CVWizardState.full_name)
            await callback.message.answer(
                f"Target role pre-filled: <b>{html.escape(data['cv']['target_role'])}</b>\n\n"
                "<b>Step 3 — Full Name</b>\nEnter your full name as it should appear on your CV:"
            )
        else:
            await state.set_state(CVWizardState.target_role)
            await callback.message.answer(
                "<b>Step 2 — Target Role / Headline</b>\n"
                "What role are you applying for? (e.g., <code>Senior Backend Engineer</code> or <code>Financial Analyst</code>)",
                reply_markup=_skip_kb("cv_skip:target_role"),
            )
        await callback.answer()

    @router.callback_query(CVWizardState.target_role, F.data == "cv_skip:target_role")
    async def skip_target_role(callback: CallbackQuery, state: FSMContext) -> None:
        if not callback.message:
            return
        await state.set_state(CVWizardState.full_name)
        await callback.message.answer("<b>Step 3 — Full Name</b>\nEnter your full name as it should appear on your CV:")
        await callback.answer()

    @router.message(CVWizardState.target_role)
    async def fsm_target_role(message: Message, state: FSMContext) -> None:
        if not message.from_user:
            return
        data = await state.get_data()
        role = (message.text or "").strip()
        data["cv"]["target_role"] = role
        data["cv"]["personal"]["headline"] = role
        if data.get("edit_section") == "role":
            await state.clear()
            await deliver_cv_pdf(message, db, message.from_user.id, data["cv"])
            return
        await state.set_data(data)
        await state.set_state(CVWizardState.full_name)
        await message.answer("<b>Step 3 — Full Name</b>\nEnter your full name as it should appear on your CV:")

    @router.message(CVWizardState.full_name)
    async def fsm_full_name(message: Message, state: FSMContext) -> None:
        data = await state.get_data()
        data["cv"]["personal"]["full_name"] = (message.text or "").strip()
        await state.set_data(data)
        await state.set_state(CVWizardState.email)
        await message.answer("<b>Step 4 — Email Address</b>\nEnter your professional email (e.g., <code>name@email.com</code>):")

    @router.message(CVWizardState.email)
    async def fsm_email(message: Message, state: FSMContext) -> None:
        data = await state.get_data()
        data["cv"]["personal"]["email"] = (message.text or "").strip()
        await state.set_data(data)
        await state.set_state(CVWizardState.phone)
        await message.answer("<b>Step 5 — Phone Number</b>\nEnter your phone number (e.g., <code>+251 911 000 000</code>):")

    @router.message(CVWizardState.phone)
    async def fsm_phone(message: Message, state: FSMContext) -> None:
        data = await state.get_data()
        data["cv"]["personal"]["phone"] = (message.text or "").strip()
        await state.set_data(data)
        await state.set_state(CVWizardState.location)
        await message.answer("<b>Step 6 — Location</b>\nEnter your city/country or remote status (e.g., <code>Addis Ababa, Ethiopia (Open to Remote)</code>):")

    @router.message(CVWizardState.location)
    async def fsm_location(message: Message, state: FSMContext) -> None:
        data = await state.get_data()
        data["cv"]["personal"]["location"] = (message.text or "").strip()
        await state.set_data(data)
        await state.set_state(CVWizardState.linkedin)
        await message.answer(
            "<b>Step 7 — LinkedIn / GitHub / Portfolio</b>\n"
            "Paste your LinkedIn or portfolio URL (or tap Skip):",
            reply_markup=_skip_kb("cv_skip:linkedin"),
        )

    @router.callback_query(CVWizardState.linkedin, F.data == "cv_skip:linkedin")
    async def skip_linkedin(callback: CallbackQuery, state: FSMContext) -> None:
        if not callback.message:
            return
        await state.set_state(CVWizardState.summary)
        await callback.message.answer(
            "<b>Step 8 — Professional Summary</b>\n"
            "Write 2–4 concise sentences about your experience, core strengths, and impact.\n"
            "<i>Tip: Include years of experience and your top 3 skills for ATS matching.</i>",
            reply_markup=_skip_kb("cv_skip:summary"),
        )
        await callback.answer()

    @router.message(CVWizardState.linkedin)
    async def fsm_linkedin(message: Message, state: FSMContext) -> None:
        data = await state.get_data()
        data["cv"]["personal"]["linkedin"] = (message.text or "").strip()
        await state.set_data(data)
        await state.set_state(CVWizardState.summary)
        await message.answer(
            "<b>Step 8 — Professional Summary</b>\n"
            "Write 2–4 concise sentences about your experience, core strengths, and impact.\n"
            "<i>Tip: Include years of experience and your top 3 skills for ATS matching.</i>",
            reply_markup=_skip_kb("cv_skip:summary"),
        )

    async def _prompt_experience_start(target: Message, state: FSMContext) -> None:
        data = await state.get_data()
        exp_num = len(data["cv"]["experiences"]) + 1
        await state.set_state(CVWizardState.exp_title)
        await target.answer(
            f"<b>Work Experience #{exp_num} — Step 1/5: Job Title</b>\n"
            "What was your job title? (e.g., <code>Software Engineer</code>)\n"
            "If you have no work experience yet, tap Skip below.",
            reply_markup=_skip_kb("cv_skip:exp", label="⏭ Skip Experience → Education"),
        )

    @router.callback_query(CVWizardState.summary, F.data == "cv_skip:summary")
    async def skip_summary(callback: CallbackQuery, state: FSMContext) -> None:
        if not callback.message:
            return
        await _prompt_experience_start(callback.message, state)
        await callback.answer()

    @router.message(CVWizardState.summary)
    async def fsm_summary(message: Message, state: FSMContext) -> None:
        if not message.from_user:
            return
        data = await state.get_data()
        data["cv"]["summary"] = (message.text or "").strip()
        if data.get("edit_section") == "summary":
            await state.clear()
            await deliver_cv_pdf(message, db, message.from_user.id, data["cv"])
            return
        await state.set_data(data)
        await _prompt_experience_start(message, state)

    @router.callback_query(CVWizardState.exp_title, F.data == "cv_skip:exp")
    async def skip_exp_to_edu(callback: CallbackQuery, state: FSMContext) -> None:
        if not callback.message or not callback.from_user:
            return
        data = await state.get_data()
        if data.get("edit_section") == "exp":
            await state.clear()
            await deliver_cv_pdf(callback.message, db, callback.from_user.id, data["cv"])
            await callback.answer()
            return
        edu_num = len(data["cv"]["education"]) + 1
        await state.set_state(CVWizardState.edu_degree)
        await callback.message.answer(
            f"<b>Education #{edu_num} — Step 1/4: Degree / Program</b>\n"
            "Enter your degree or qualification (e.g., <code>BSc in Computer Science</code>):",
            reply_markup=_skip_kb("cv_skip:edu", label="⏭ Skip Education → Skills"),
        )
        await callback.answer()

    @router.message(CVWizardState.exp_title)
    async def fsm_exp_title(message: Message, state: FSMContext) -> None:
        data = await state.get_data()
        data["current_exp"] = {"title": (message.text or "").strip()}
        await state.set_data(data)
        exp_num = len(data["cv"]["experiences"]) + 1
        await state.set_state(CVWizardState.exp_company)
        await message.answer(
            f"<b>Work Experience #{exp_num} — Step 2/5: Company</b>\n"
            "Enter the company or organization name:"
        )

    @router.message(CVWizardState.exp_company)
    async def fsm_exp_company(message: Message, state: FSMContext) -> None:
        data = await state.get_data()
        data["current_exp"]["company"] = (message.text or "").strip()
        await state.set_data(data)
        exp_num = len(data["cv"]["experiences"]) + 1
        await state.set_state(CVWizardState.exp_location)
        await message.answer(
            f"<b>Work Experience #{exp_num} — Step 3/5: Location</b>\n"
            "Where was this role based? (e.g., <code>Addis Ababa</code> or <code>Remote</code>)",
            reply_markup=_skip_kb("cv_skip:exp_loc"),
        )

    @router.callback_query(CVWizardState.exp_location, F.data == "cv_skip:exp_loc")
    async def skip_exp_loc(callback: CallbackQuery, state: FSMContext) -> None:
        if not callback.message:
            return
        data = await state.get_data()
        exp_num = len(data["cv"]["experiences"]) + 1
        await state.set_state(CVWizardState.exp_start)
        await callback.message.answer(
            f"<b>Work Experience #{exp_num} — Step 4/5: Start Date</b>\n"
            "When did you start? (e.g., <code>Jan 2023</code> or <code>2023-01</code>):"
        )
        await callback.answer()

    @router.message(CVWizardState.exp_location)
    async def fsm_exp_location(message: Message, state: FSMContext) -> None:
        data = await state.get_data()
        data["current_exp"]["location"] = (message.text or "").strip()
        await state.set_data(data)
        exp_num = len(data["cv"]["experiences"]) + 1
        await state.set_state(CVWizardState.exp_start)
        await message.answer(
            f"<b>Work Experience #{exp_num} — Step 4/5: Start Date</b>\n"
            "When did you start? (e.g., <code>Jan 2023</code> or <code>2023-01</code>):"
        )

    @router.message(CVWizardState.exp_start)
    async def fsm_exp_start(message: Message, state: FSMContext) -> None:
        data = await state.get_data()
        data["current_exp"]["start_date"] = (message.text or "").strip()
        await state.set_data(data)
        exp_num = len(data["cv"]["experiences"]) + 1
        await state.set_state(CVWizardState.exp_end)
        await message.answer(
            f"<b>Work Experience #{exp_num} — Step 5/5: End Date</b>\n"
            "When did this role end? Type a date (e.g., <code>Nov 2025</code>) or tap <b>Present</b> below:",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[[InlineKeyboardButton(text="✅ Present (Still working here)", callback_data="cv_exp_present")]]
            ),
        )

    async def _ask_exp_bullets(target: Message, state: FSMContext) -> None:
        data = await state.get_data()
        exp_num = len(data["cv"]["experiences"]) + 1
        await state.set_state(CVWizardState.exp_bullets)
        await target.answer(
            f"<b>Work Experience #{exp_num} — Responsibilities &amp; Impact</b>\n"
            "Send 2–4 bullet points (each on a new line) describing what you built or achieved.\n"
            "<i>Example:</i>\n"
            "<code>Built REST APIs serving 50k+ monthly users\nReduced database query latency by 35%</code>"
        )

    @router.callback_query(CVWizardState.exp_end, F.data == "cv_exp_present")
    async def cb_exp_present(callback: CallbackQuery, state: FSMContext) -> None:
        if not callback.message:
            return
        data = await state.get_data()
        data["current_exp"]["is_current"] = True
        data["current_exp"]["end_date"] = "Present"
        await state.set_data(data)
        await _ask_exp_bullets(callback.message, state)
        await callback.answer("Set to Present")

    @router.message(CVWizardState.exp_end)
    async def fsm_exp_end(message: Message, state: FSMContext) -> None:
        data = await state.get_data()
        txt = (message.text or "").strip()
        is_curr = txt.lower() in {"present", "current", "now", "ongoing"}
        data["current_exp"]["is_current"] = is_curr
        data["current_exp"]["end_date"] = "Present" if is_curr else txt
        await state.set_data(data)
        await _ask_exp_bullets(message, state)

    @router.message(CVWizardState.exp_bullets)
    async def fsm_exp_bullets(message: Message, state: FSMContext) -> None:
        data = await state.get_data()
        bullets = [ln.lstrip("•-* ").strip() for ln in (message.text or "").splitlines() if ln.strip()]
        current_exp = data.pop("current_exp", {})
        current_exp["bullets"] = bullets
        data["cv"]["experiences"].append(current_exp)
        await state.set_data(data)

        count = len(data["cv"]["experiences"])
        await state.set_state(CVWizardState.exp_more)
        done_label = "✅ Save & Send PDF" if data.get("edit_section") == "exp" else "➡️ Continue to Education"
        await message.answer(
            f"✅ <b>Experience #{count}</b> ({html.escape(current_exp.get('title', ''))} at {html.escape(current_exp.get('company', ''))}) saved!\n\n"
            "Do you want to add another work experience?",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    [InlineKeyboardButton(text=f"➕ Add Experience #{count + 1}", callback_data="cv_exp_add_more")],
                    [InlineKeyboardButton(text=done_label, callback_data="cv_exp_done")],
                ]
            ),
        )

    @router.callback_query(CVWizardState.exp_more, F.data == "cv_exp_add_more")
    async def cb_exp_add_more(callback: CallbackQuery, state: FSMContext) -> None:
        if not callback.message:
            return
        await _prompt_experience_start(callback.message, state)
        await callback.answer()

    @router.callback_query(CVWizardState.exp_more, F.data == "cv_exp_done")
    async def cb_exp_done(callback: CallbackQuery, state: FSMContext) -> None:
        if not callback.message or not callback.from_user:
            return
        data = await state.get_data()
        if data.get("edit_section") == "exp":
            await state.clear()
            await deliver_cv_pdf(callback.message, db, callback.from_user.id, data["cv"])
            await callback.answer()
            return
        edu_num = len(data["cv"]["education"]) + 1
        await state.set_state(CVWizardState.edu_degree)
        await callback.message.answer(
            f"<b>Education #{edu_num} — Step 1/4: Degree / Program</b>\n"
            "Enter your degree or qualification (e.g., <code>BSc in Computer Science</code>):",
            reply_markup=_skip_kb("cv_skip:edu", label="⏭ Skip Education → Skills"),
        )
        await callback.answer()

    @router.callback_query(CVWizardState.edu_degree, F.data == "cv_skip:edu")
    async def skip_edu(callback: CallbackQuery, state: FSMContext) -> None:
        if not callback.message:
            return
        await state.set_state(CVWizardState.skills)
        await callback.message.answer(
            "<b>Skills</b>\n"
            "Send your skills separated by commas (e.g., <code>Python, Django, PostgreSQL, Docker, REST APIs</code>):"
        )
        await callback.answer()

    @router.message(CVWizardState.edu_degree)
    async def fsm_edu_degree(message: Message, state: FSMContext) -> None:
        data = await state.get_data()
        data["current_edu"] = {"degree": (message.text or "").strip()}
        await state.set_data(data)
        edu_num = len(data["cv"]["education"]) + 1
        await state.set_state(CVWizardState.edu_school)
        await message.answer(
            f"<b>Education #{edu_num} — Step 2/4: Institution</b>\n"
            "Enter your university, college, or school name:"
        )

    @router.message(CVWizardState.edu_school)
    async def fsm_edu_school(message: Message, state: FSMContext) -> None:
        data = await state.get_data()
        data["current_edu"]["school"] = (message.text or "").strip()
        await state.set_data(data)
        edu_num = len(data["cv"]["education"]) + 1
        await state.set_state(CVWizardState.edu_start)
        await message.answer(
            f"<b>Education #{edu_num} — Step 3/4: Start Date</b>\n"
            "When did you start? (e.g., <code>Oct 2019</code> or <code>2019</code>):"
        )

    @router.message(CVWizardState.edu_start)
    async def fsm_edu_start(message: Message, state: FSMContext) -> None:
        data = await state.get_data()
        data["current_edu"]["start_date"] = (message.text or "").strip()
        await state.set_data(data)
        edu_num = len(data["cv"]["education"]) + 1
        await state.set_state(CVWizardState.edu_end)
        await message.answer(
            f"<b>Education #{edu_num} — Step 4/4: Graduation / End Date</b>\n"
            "Enter end/graduation date (e.g., <code>Jul 2023</code>) or tap <b>Present</b>:",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[[InlineKeyboardButton(text="✅ Present (In Progress)", callback_data="cv_edu_present")]]
            ),
        )

    async def _finish_edu_entry(target: Message, state: FSMContext) -> None:
        data = await state.get_data()
        edu = data.pop("current_edu", {})
        data["cv"]["education"].append(edu)
        await state.set_data(data)
        count = len(data["cv"]["education"])
        await state.set_state(CVWizardState.edu_more)
        done_label = "✅ Save & Send PDF" if data.get("edit_section") == "edu" else "➡️ Continue to Skills"
        await target.answer(
            f"✅ <b>Education #{count}</b> saved!\nAdd another education entry?",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    [InlineKeyboardButton(text=f"➕ Add Education #{count + 1}", callback_data="cv_edu_add_more")],
                    [InlineKeyboardButton(text=done_label, callback_data="cv_edu_done")],
                ]
            ),
        )

    @router.callback_query(CVWizardState.edu_end, F.data == "cv_edu_present")
    async def cb_edu_present(callback: CallbackQuery, state: FSMContext) -> None:
        if not callback.message:
            return
        data = await state.get_data()
        data["current_edu"]["is_current"] = True
        data["current_edu"]["end_date"] = "Present"
        await state.set_data(data)
        await _finish_edu_entry(callback.message, state)
        await callback.answer("Set to Present")

    @router.message(CVWizardState.edu_end)
    async def fsm_edu_end(message: Message, state: FSMContext) -> None:
        data = await state.get_data()
        txt = (message.text or "").strip()
        is_curr = txt.lower() in {"present", "current", "ongoing"}
        data["current_edu"]["is_current"] = is_curr
        data["current_edu"]["end_date"] = "Present" if is_curr else txt
        await state.set_data(data)
        await _finish_edu_entry(message, state)

    @router.callback_query(CVWizardState.edu_more, F.data == "cv_edu_add_more")
    async def cb_edu_add_more(callback: CallbackQuery, state: FSMContext) -> None:
        if not callback.message:
            return
        data = await state.get_data()
        edu_num = len(data["cv"]["education"]) + 1
        await state.set_state(CVWizardState.edu_degree)
        await callback.message.answer(f"<b>Education #{edu_num} — Step 1/4: Degree / Program</b>\nEnter degree or program name:")
        await callback.answer()

    @router.callback_query(CVWizardState.edu_more, F.data == "cv_edu_done")
    async def cb_edu_done(callback: CallbackQuery, state: FSMContext) -> None:
        if not callback.message or not callback.from_user:
            return
        data = await state.get_data()
        if data.get("edit_section") == "edu":
            await state.clear()
            await deliver_cv_pdf(callback.message, db, callback.from_user.id, data["cv"])
            await callback.answer()
            return
        await state.set_state(CVWizardState.skills)
        hint = ""
        if data.get("tailor_skills"):
            hint = f"\n<i>Target job skills:</i> <code>{html.escape(', '.join(data['tailor_skills']))}</code>\n"
        await callback.message.answer(
            "<b>Skills</b>\n"
            f"{hint}"
            "Send your skills separated by commas (e.g., <code>Python, Django, PostgreSQL, Docker, Git</code>):"
        )
        await callback.answer()

    @router.message(CVWizardState.skills)
    async def fsm_skills(message: Message, state: FSMContext) -> None:
        if not message.from_user:
            return
        data = await state.get_data()
        raw = (message.text or "").strip()
        data["cv"]["skills"] = [s.strip() for s in re.split(r"[,;\n]+", raw) if s.strip()]
        if data.get("edit_section") == "skills":
            await state.clear()
            await deliver_cv_pdf(message, db, message.from_user.id, data["cv"])
            return
        await state.set_data(data)
        await state.set_state(CVWizardState.proj_name)
        await message.answer(
            "<b>Projects #1 (Optional)</b>\n"
            "Want to showcase a key project? Enter the project name, or tap Skip:",
            reply_markup=_skip_kb("cv_skip:proj", label="⏭ Skip Projects → Certifications"),
        )

    @router.callback_query(CVWizardState.proj_name, F.data == "cv_skip:proj")
    async def skip_projects(callback: CallbackQuery, state: FSMContext) -> None:
        if not callback.message:
            return
        await state.set_state(CVWizardState.certifications)
        await callback.message.answer(
            "<b>Certifications / Awards (Optional)</b>\n"
            "Send any certifications (one per line) or tap Skip:",
            reply_markup=_skip_kb("cv_skip:certs"),
        )
        await callback.answer()

    @router.message(CVWizardState.proj_name)
    async def fsm_proj_name(message: Message, state: FSMContext) -> None:
        data = await state.get_data()
        data["current_proj"] = {"name": (message.text or "").strip()}
        await state.set_data(data)
        proj_num = len(data["cv"]["projects"]) + 1
        await state.set_state(CVWizardState.proj_tech)
        await message.answer(f"<b>Project #{proj_num} — Tech Stack / Role</b>\n(e.g., <code>Python, FastAPI, PostgreSQL</code>):")

    @router.message(CVWizardState.proj_tech)
    async def fsm_proj_tech(message: Message, state: FSMContext) -> None:
        data = await state.get_data()
        data["current_proj"]["tech"] = (message.text or "").strip()
        await state.set_data(data)
        proj_num = len(data["cv"]["projects"]) + 1
        await state.set_state(CVWizardState.proj_date)
        await message.answer(
            f"<b>Project #{proj_num} — Date / Year</b>\n(e.g., <code>2025</code> or <code>Mar 2025 - Jun 2025</code>):",
            reply_markup=_skip_kb("cv_skip:proj_date"),
        )

    @router.callback_query(CVWizardState.proj_date, F.data == "cv_skip:proj_date")
    async def skip_proj_date(callback: CallbackQuery, state: FSMContext) -> None:
        if not callback.message:
            return
        data = await state.get_data()
        proj_num = len(data["cv"]["projects"]) + 1
        await state.set_state(CVWizardState.proj_bullets)
        await callback.message.answer(f"<b>Project #{proj_num} — Description &amp; Outcome</b>\nSend 1–3 short lines describing what you built:")
        await callback.answer()

    @router.message(CVWizardState.proj_date)
    async def fsm_proj_date(message: Message, state: FSMContext) -> None:
        data = await state.get_data()
        data["current_proj"]["date"] = (message.text or "").strip()
        await state.set_data(data)
        proj_num = len(data["cv"]["projects"]) + 1
        await state.set_state(CVWizardState.proj_bullets)
        await message.answer(f"<b>Project #{proj_num} — Description &amp; Outcome</b>\nSend 1–3 short lines describing what you built:")

    @router.message(CVWizardState.proj_bullets)
    async def fsm_proj_bullets(message: Message, state: FSMContext) -> None:
        data = await state.get_data()
        proj = data.pop("current_proj", {})
        proj["bullets"] = [ln.lstrip("•-* ").strip() for ln in (message.text or "").splitlines() if ln.strip()]
        data["cv"]["projects"].append(proj)
        await state.set_data(data)
        count = len(data["cv"]["projects"])
        await state.set_state(CVWizardState.proj_more)
        done_label = "✅ Save & Send PDF" if data.get("edit_section") == "proj" else "➡️ Continue to Certifications"
        await message.answer(
            f"✅ <b>Project #{count}</b> saved!\nAdd another project?",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    [InlineKeyboardButton(text=f"➕ Add Project #{count + 1}", callback_data="cv_proj_add_more")],
                    [InlineKeyboardButton(text=done_label, callback_data="cv_proj_done")],
                ]
            ),
        )

    @router.callback_query(CVWizardState.proj_more, F.data == "cv_proj_add_more")
    async def cb_proj_add_more(callback: CallbackQuery, state: FSMContext) -> None:
        if not callback.message:
            return
        data = await state.get_data()
        proj_num = len(data["cv"]["projects"]) + 1
        await state.set_state(CVWizardState.proj_name)
        await callback.message.answer(f"<b>Project #{proj_num} — Project Name</b>\nEnter project title:")
        await callback.answer()

    @router.callback_query(CVWizardState.proj_more, F.data == "cv_proj_done")
    async def cb_proj_done(callback: CallbackQuery, state: FSMContext) -> None:
        if not callback.message or not callback.from_user:
            return
        data = await state.get_data()
        if data.get("edit_section") == "proj":
            await state.clear()
            await deliver_cv_pdf(callback.message, db, callback.from_user.id, data["cv"])
            await callback.answer()
            return
        await state.set_state(CVWizardState.certifications)
        await callback.message.answer(
            "<b>Certifications / Awards (Optional)</b>\n"
            "Send any certifications (one per line) or tap Skip:",
            reply_markup=_skip_kb("cv_skip:certs"),
        )
        await callback.answer()

    @router.callback_query(CVWizardState.certifications, F.data == "cv_skip:certs")
    async def skip_certs(callback: CallbackQuery, state: FSMContext) -> None:
        if not callback.message:
            return
        await state.set_state(CVWizardState.languages)
        await callback.message.answer(
            "<b>Languages (Optional)</b>\n"
            "Send languages (e.g., <code>English (Fluent), Amharic (Native)</code>) or tap Finish &amp; Build PDF:",
            reply_markup=_skip_kb("cv_skip:langs", label="📄 Finish & Send PDF"),
        )
        await callback.answer()

    @router.message(CVWizardState.certifications)
    async def fsm_certs(message: Message, state: FSMContext) -> None:
        data = await state.get_data()
        data["cv"]["certifications"] = [ln.lstrip("•-* ").strip() for ln in (message.text or "").splitlines() if ln.strip()]
        await state.set_data(data)
        await state.set_state(CVWizardState.languages)
        await message.answer(
            "<b>Languages (Optional)</b>\n"
            "Send languages (e.g., <code>English (Fluent), Amharic (Native)</code>) or tap Finish &amp; Build PDF:",
            reply_markup=_skip_kb("cv_skip:langs", label="📄 Finish & Send PDF"),
        )

    @router.callback_query(CVWizardState.languages, F.data == "cv_skip:langs")
    async def skip_langs_and_finish(callback: CallbackQuery, state: FSMContext) -> None:
        if not callback.message or not callback.from_user:
            return
        data = await state.get_data()
        tailor_skills = data.get("tailor_skills")
        await state.clear()
        await callback.answer("Generating PDF...")
        await deliver_cv_pdf(
            callback.message,
            db,
            callback.from_user.id,
            data["cv"],
            target_keywords=tailor_skills,
        )

    @router.message(CVWizardState.languages)
    async def fsm_langs_and_finish(message: Message, state: FSMContext) -> None:
        if not message.from_user:
            return
        data = await state.get_data()
        tailor_skills = data.get("tailor_skills")
        raw = (message.text or "").strip()
        data["cv"]["languages"] = [s.strip() for s in re.split(r"[,;\n]+", raw) if s.strip()]
        await state.clear()
        await deliver_cv_pdf(
            message,
            db,
            message.from_user.id,
            data["cv"],
            target_keywords=tailor_skills,
        )

    return router
