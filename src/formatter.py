from __future__ import annotations

import html

from src.models import ClassifiedJob, DepartmentConfig, UserProfile


def format_job_card(job: ClassifiedJob, dept_emojis: dict[str, str]) -> str:
    """Format a ClassifiedJob into a clean, readable Telegram HTML card."""
    emoji = dept_emojis.get(job.department, "📌")
    title = html.escape(job.title)
    dept = html.escape(job.department)
    exp = html.escape(job.experience_level)
    if job.min_years is not None:
        exp = f"{exp} ({job.min_years}+ yrs)"

    lines = [
        f"{emoji} <b>{title}</b>",
        f"<b>Department:</b> {dept}",
        f"<b>Experience:</b> {exp}",
    ]

    if job.location:
        lines.append(f"<b>Location:</b> {html.escape(job.location)}")
    if job.deadline:
        lines.append(f"<b>Deadline:</b> {html.escape(job.deadline)}")

    if job.requirements:
        lines.append("")
        lines.append("<b>What's Needed / Requirements:</b>")
        for req in job.requirements[:5]:
            lines.append(f"• {html.escape(req)}")

    if job.skills:
        skills_str = ", ".join(html.escape(s) for s in job.skills[:8])
        lines.append("")
        lines.append(f"<b>Detected Skills:</b> <code>{skills_str}</code>")

    source = html.escape(job.channel_label or f"@{job.channel_username}")
    lines.append("")
    if job.apply_url and job.apply_url != job.post_url:
        lines.append(
            f"📢 <i>Source: {source}</i>  |  "
            f"<a href=\"{html.escape(job.apply_url)}\">Apply Link</a>  |  "
            f"<a href=\"{html.escape(job.post_url)}\">Original Post</a>"
        )
    else:
        lines.append(f"📢 <i>Source: {source}</i>  |  <a href=\"{html.escape(job.post_url)}\">View Original Post</a>")
    return "\n".join(lines)


def format_user_profile(user: UserProfile, departments: list[DepartmentConfig]) -> str:
    emoji_map = {d.name: d.emoji for d in departments}
    if user.departments:
        dept_lines = ", ".join(f"{emoji_map.get(d, '📌')} {html.escape(d)}" for d in user.departments)
    else:
        dept_lines = "<i>None selected yet — use /departments to register!</i>"

    kw_str = ", ".join(html.escape(k) for k in user.keywords) if user.keywords else "<i>Any (no keyword restriction)</i>"
    status = "✅ Active (receiving live alerts)" if user.is_active else "⏸ Paused"

    return (
        f"<b>Your Job Alert Profile</b>\n\n"
        f"<b>Status:</b> {status}\n"
        f"<b>Preferred Departments:</b> {dept_lines}\n"
        f"<b>Experience Filter:</b> {html.escape(user.experience_level)}\n"
        f"<b>Reference Keywords:</b> {kw_str}\n\n"
        f"Use /departments, /experience, or /keywords to update your preferences."
    )
