from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Optional

CV_TEMPLATES = {
    "ats_classic": {
        "id": "ats_classic",
        "name": "ATS Classic",
        "description": "Strict single-column monochrome layout engineered for 100% Workday, Greenhouse, and Lever parser compatibility.",
    },
    "modern_minimal": {
        "id": "modern_minimal",
        "name": "Modern Minimal",
        "description": "Clean editorial header accent with crisp spacing and linear ATS-safe reading order.",
    },
    "executive_tech": {
        "id": "executive_tech",
        "name": "Executive / Tech",
        "description": "High-impact layout highlighting core competencies, measurable outcomes, and technical projects.",
    },
}

# Approximate WinAnsi widths (1/1000 em) for Helvetica regular/bold
_NARROW_CHARS = set("ilIjtfkr.,:;!'|()[] ")
_WIDE_CHARS = set("MWmwQGOD@%#&")


def _char_width_em(ch: str, bold: bool = False) -> float:
    if ch in _NARROW_CHARS:
        w = 0.28
    elif ch in _WIDE_CHARS:
        w = 0.82
    elif ch.isupper():
        w = 0.67
    elif ch.isdigit():
        w = 0.56
    else:
        w = 0.52
    return w * (1.06 if bold else 1.0)


def _measure_text(text: str, font_size: float, bold: bool = False) -> float:
    return sum(_char_width_em(ch, bold=bold) for ch in text) * font_size


def _sanitize_pdf_text(text: str) -> str:
    """Normalize Unicode punctuation into WinAnsi-safe ASCII/Latin-1 and escape PDF string literals."""
    replacements = {
        "\u2013": "-",
        "\u2014": "-",
        "\u2212": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2022": "-",
        "\u25cf": "-",
        "\u2026": "...",
        "\u00a0": " ",
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    # Keep printable Latin-1 / WinAnsi safe characters
    cleaned = text.encode("latin-1", errors="replace").decode("latin-1")
    return cleaned.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _wrap_text(text: str, max_width: float, font_size: float, bold: bool = False) -> list[str]:
    words = text.split()
    if not words:
        return []
    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        candidate = f"{current} {word}"
        if _measure_text(candidate, font_size, bold=bold) <= max_width:
            current = candidate
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def _clean_list(raw: Any) -> list[str]:
    if isinstance(raw, list):
        items = [str(x).strip() for x in raw if str(x).strip()]
    elif isinstance(raw, str):
        items = [ln.lstrip("•-* ").strip() for ln in raw.splitlines() if ln.strip()]
    else:
        items = []
    return items


def _format_date_range(start_date: str, end_date: str, is_current: bool = False) -> str:
    s = (start_date or "").strip()
    e = "Present" if is_current else (end_date or "").strip()
    if s and e:
        return f"{s} - {e}"
    return s or e


def normalize_cv_data(raw: dict[str, Any]) -> dict[str, Any]:
    """Normalize CV payload from Web UI or Telegram FSM into a clean canonical structure."""
    template = str(raw.get("template") or "ats_classic").strip().lower()
    if template not in CV_TEMPLATES:
        template = "ats_classic"

    personal_raw = raw.get("personal") if isinstance(raw.get("personal"), dict) else raw
    full_name = str(personal_raw.get("full_name") or raw.get("full_name") or "Candidate Name").strip()
    headline = str(personal_raw.get("headline") or raw.get("headline") or raw.get("target_role") or "").strip()
    email = str(personal_raw.get("email") or raw.get("email") or "").strip()
    phone = str(personal_raw.get("phone") or raw.get("phone") or "").strip()
    location = str(personal_raw.get("location") or raw.get("location") or "").strip()
    linkedin = str(personal_raw.get("linkedin") or raw.get("linkedin") or "").strip()
    website = str(personal_raw.get("website") or personal_raw.get("github") or raw.get("website") or "").strip()

    skills_raw = raw.get("skills", [])
    if isinstance(skills_raw, str):
        skills = [s.strip() for s in re.split(r"[,;\n]+", skills_raw) if s.strip()]
    elif isinstance(skills_raw, list):
        skills = [str(s).strip() for s in skills_raw if str(s).strip()]
    else:
        skills = []

    experiences: list[dict[str, Any]] = []
    for item in raw.get("experiences") or []:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title") or "").strip()
        company = str(item.get("company") or "").strip()
        if not title and not company:
            continue
        experiences.append(
            {
                "title": title or "Role",
                "company": company,
                "location": str(item.get("location") or "").strip(),
                "start_date": str(item.get("start_date") or "").strip(),
                "end_date": str(item.get("end_date") or "").strip(),
                "is_current": bool(item.get("is_current", False)),
                "bullets": _clean_list(item.get("bullets") if "bullets" in item else item.get("highlights")),
            }
        )

    education: list[dict[str, Any]] = []
    for item in raw.get("education") or []:
        if not isinstance(item, dict):
            continue
        degree = str(item.get("degree") or "").strip()
        school = str(item.get("school") or item.get("institution") or "").strip()
        if not degree and not school:
            continue
        education.append(
            {
                "degree": degree or "Degree",
                "school": school,
                "location": str(item.get("location") or "").strip(),
                "start_date": str(item.get("start_date") or "").strip(),
                "end_date": str(item.get("end_date") or "").strip(),
                "is_current": bool(item.get("is_current", False)),
                "details": str(item.get("details") or item.get("gpa") or "").strip(),
            }
        )

    projects: list[dict[str, Any]] = []
    for item in raw.get("projects") or []:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or "").strip()
        if not name:
            continue
        projects.append(
            {
                "name": name,
                "tech": str(item.get("tech") or item.get("role") or "").strip(),
                "date": str(item.get("date") or "").strip(),
                "link": str(item.get("link") or "").strip(),
                "bullets": _clean_list(item.get("bullets") if "bullets" in item else item.get("description")),
            }
        )

    certs = _clean_list(raw.get("certifications"))
    languages = _clean_list(raw.get("languages"))

    return {
        "template": template,
        "target_role": str(raw.get("target_role") or headline or "").strip(),
        "personal": {
            "full_name": full_name,
            "headline": headline,
            "email": email,
            "phone": phone,
            "location": location,
            "linkedin": linkedin,
            "website": website,
        },
        "summary": str(raw.get("summary") or "").strip(),
        "experiences": experiences,
        "education": education,
        "skills": list(dict.fromkeys(skills)),
        "projects": projects,
        "certifications": certs,
        "languages": languages,
    }


def analyze_cv_ats(cv_data: dict[str, Any], target_keywords: Optional[list[str]] = None) -> dict[str, Any]:
    """Evaluate CV completeness and ATS readiness, with optional target-job keyword match."""
    cv = normalize_cv_data(cv_data)
    p = cv["personal"]

    checks: list[dict[str, Any]] = []
    score = 0

    has_name = bool(p["full_name"] and p["full_name"] != "Candidate Name")
    has_contact = bool(p["email"] and p["phone"])
    checks.append(
        {
            "id": "contact",
            "label": "Full name, email & phone provided",
            "ok": has_name and has_contact,
            "points": 15,
        }
    )
    if has_name and has_contact:
        score += 15

    has_summary = len(cv["summary"].split()) >= 15
    checks.append(
        {
            "id": "summary",
            "label": "Focused professional summary (15+ words)",
            "ok": has_summary,
            "points": 15,
        }
    )
    if has_summary:
        score += 15

    has_exp = len(cv["experiences"]) >= 1
    has_dates = all(bool(e["start_date"] and (e["end_date"] or e["is_current"])) for e in cv["experiences"]) if has_exp else False
    checks.append(
        {
            "id": "experience_dates",
            "label": "Work experience with clear start & end dates",
            "ok": has_exp and has_dates,
            "points": 20,
        }
    )
    if has_exp and has_dates:
        score += 20
    elif has_exp:
        score += 10

    total_bullets = sum(len(e["bullets"]) for e in cv["experiences"])
    all_bullet_text = " ".join(b for e in cv["experiences"] for b in e["bullets"])
    has_metrics = bool(re.search(r"\b\d+(%|\+|x|k|m)?\b", all_bullet_text))
    checks.append(
        {
            "id": "bullets",
            "label": "Actionable bullets (2+ bullets with measurable impact)",
            "ok": total_bullets >= 2 and has_metrics,
            "points": 20,
        }
    )
    if total_bullets >= 2 and has_metrics:
        score += 20
    elif total_bullets >= 1:
        score += 10

    has_edu = len(cv["education"]) >= 1
    checks.append(
        {
            "id": "education",
            "label": "Education credentials listed",
            "ok": has_edu,
            "points": 15,
        }
    )
    if has_edu:
        score += 15

    has_skills = len(cv["skills"]) >= 4
    checks.append(
        {
            "id": "skills",
            "label": "4+ relevant skills indexed for ATS",
            "ok": has_skills,
            "points": 15,
        }
    )
    if has_skills:
        score += 15
    elif len(cv["skills"]) >= 1:
        score += 7

    # Optional target-job keyword match
    kw_list = [k.strip() for k in (target_keywords or []) if k.strip()]
    matched_keywords: list[str] = []
    missing_keywords: list[str] = []
    if kw_list:
        haystack = " ".join(
            [
                p["headline"],
                cv["target_role"],
                cv["summary"],
                " ".join(cv["skills"]),
                " ".join(e["title"] + " " + " ".join(e["bullets"]) for e in cv["experiences"]),
                " ".join(pr["name"] + " " + pr["tech"] + " " + " ".join(pr["bullets"]) for pr in cv["projects"]),
            ]
        ).lower()
        for kw in kw_list:
            if kw.lower() in haystack:
                matched_keywords.append(kw)
            else:
                missing_keywords.append(kw)

    return {
        "score": min(100, score),
        "template": cv["template"],
        "checks": checks,
        "matched_keywords": matched_keywords,
        "missing_keywords": missing_keywords,
        "keyword_match_pct": round((len(matched_keywords) / len(kw_list)) * 100) if kw_list else None,
    }


@dataclass(slots=True)
class _ThemePalette:
    primary_rgb: tuple[float, float, float]
    accent_rgb: tuple[float, float, float]
    muted_rgb: tuple[float, float, float]
    rule_rgb: tuple[float, float, float]
    banner_rgb: Optional[tuple[float, float, float]] = None
    banner_text_rgb: tuple[float, float, float] = (1.0, 1.0, 1.0)


THEMES: dict[str, _ThemePalette] = {
    "ats_classic": _ThemePalette(
        primary_rgb=(0.07, 0.07, 0.07),
        accent_rgb=(0.07, 0.07, 0.07),
        muted_rgb=(0.30, 0.30, 0.30),
        rule_rgb=(0.70, 0.70, 0.70),
        banner_rgb=None,
    ),
    "modern_minimal": _ThemePalette(
        primary_rgb=(0.06, 0.09, 0.14),
        accent_rgb=(0.14, 0.38, 0.85),
        muted_rgb=(0.34, 0.38, 0.45),
        rule_rgb=(0.82, 0.85, 0.90),
        banner_rgb=None,
    ),
    "executive_tech": _ThemePalette(
        primary_rgb=(0.06, 0.06, 0.06),
        accent_rgb=(0.32, 0.48, 0.02),
        muted_rgb=(0.30, 0.30, 0.28),
        rule_rgb=(0.78, 0.78, 0.74),
        banner_rgb=(0.06, 0.06, 0.06),
        banner_text_rgb=(0.96, 0.95, 0.92),
    ),
}


class _PdfCanvas:
    """Minimal, pure-Python PDF 1.4 writer with standard Helvetica Type1 fonts and multi-page pagination."""

    PAGE_W = 612.0  # US Letter width in pt
    PAGE_H = 792.0  # US Letter height in pt
    MARGIN_X = 46.0
    MARGIN_TOP = 46.0
    MARGIN_BOTTOM = 46.0

    def __init__(self, palette: _ThemePalette) -> None:
        self.palette = palette
        self.pages: list[list[str]] = [[]]
        self.y = self.PAGE_H - self.MARGIN_TOP
        self.content_w = self.PAGE_W - 2 * self.MARGIN_X

    @property
    def cur(self) -> list[str]:
        return self.pages[-1]

    def ensure_space(self, needed: float) -> None:
        if self.y - needed < self.MARGIN_BOTTOM:
            self.pages.append([])
            self.y = self.PAGE_H - self.MARGIN_TOP

    def rect(self, x: float, y: float, w: float, h: float, rgb: tuple[float, float, float]) -> None:
        r, g, b = rgb
        self.cur.append(f"{r:.3f} {g:.3f} {b:.3f} rg {x:.2f} {y:.2f} {w:.2f} {h:.2f} re f")

    def line(self, x1: float, y1: float, x2: float, y2: float, rgb: tuple[float, float, float], width: float = 0.7) -> None:
        r, g, b = rgb
        self.cur.append(f"{width:.2f} w {r:.3f} {g:.3f} {b:.3f} RG {x1:.2f} {y1:.2f} m {x2:.2f} {y2:.2f} l S")

    def text(
        self,
        x: float,
        y: float,
        txt: str,
        size: float = 10.0,
        font: str = "F1",
        rgb: Optional[tuple[float, float, float]] = None,
    ) -> None:
        r, g, b = rgb or self.palette.primary_rgb
        safe = _sanitize_pdf_text(txt)
        self.cur.append(f"BT /{font} {size:.2f} Tf {r:.3f} {g:.3f} {b:.3f} rg {x:.2f} {y:.2f} Td ({safe}) Tj ET")

    def text_right(
        self,
        right_x: float,
        y: float,
        txt: str,
        size: float = 9.5,
        font: str = "F1",
        rgb: Optional[tuple[float, float, float]] = None,
    ) -> None:
        bold = font == "F2"
        w = _measure_text(txt, size, bold=bold)
        self.text(max(self.MARGIN_X, right_x - w), y, txt, size=size, font=font, rgb=rgb)

    def section_heading(self, title: str) -> None:
        self.ensure_space(32)
        self.y -= 8
        self.text(self.MARGIN_X, self.y, title.upper(), size=10.5, font="F2", rgb=self.palette.accent_rgb)
        self.y -= 5
        self.line(self.MARGIN_X, self.y, self.PAGE_W - self.MARGIN_X, self.y, self.palette.rule_rgb, width=0.8)
        self.y -= 13

    def paragraph(
        self,
        txt: str,
        size: float = 9.8,
        font: str = "F1",
        rgb: Optional[tuple[float, float, float]] = None,
        indent: float = 0.0,
        line_gap: float = 13.5,
    ) -> None:
        bold = font == "F2"
        lines = _wrap_text(txt, self.content_w - indent, size, bold=bold)
        for ln in lines:
            self.ensure_space(line_gap + 4)
            self.text(self.MARGIN_X + indent, self.y, ln, size=size, font=font, rgb=rgb)
            self.y -= line_gap

    def bullet(self, txt: str, size: float = 9.6) -> None:
        indent = 14.0
        lines = _wrap_text(txt, self.content_w - indent, size, bold=False)
        for idx, ln in enumerate(lines):
            self.ensure_space(14)
            if idx == 0:
                self.text(self.MARGIN_X + 4, self.y, "-", size=size, font="F2", rgb=self.palette.accent_rgb)
            self.text(self.MARGIN_X + indent, self.y, ln, size=size, font="F1", rgb=self.palette.primary_rgb)
            self.y -= 13.0

    def to_bytes(self) -> bytes:
        # Build PDF object tree:
        # 1: Catalog, 2: Pages, 3: F1 Helvetica, 4: F2 Helvetica-Bold, 5: F3 Helvetica-Oblique
        # Then pairs of (Page, ContentStream)
        objects: list[bytes] = []
        objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")

        page_count = len(self.pages)
        kids_refs = " ".join(f"{6 + i * 2} 0 R" for i in range(page_count))
        objects.append(f"<< /Type /Pages /Kids [{kids_refs}] /Count {page_count} >>".encode("ascii"))
        objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
        objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
        objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Oblique /Encoding /WinAnsiEncoding >>")

        for i, commands in enumerate(self.pages):
            page_obj_id = 6 + i * 2
            stream_obj_id = page_obj_id + 1
            page_dict = (
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {self.PAGE_W:.0f} {self.PAGE_H:.0f}] "
                f"/Resources << /Font << /F1 3 0 R /F2 4 0 R /F3 5 0 R >> >> "
                f"/Contents {stream_obj_id} 0 R >>"
            ).encode("ascii")
            objects.append(page_dict)

            stream_body = "\n".join(commands).encode("latin-1", errors="replace")
            stream_obj = (
                f"<< /Length {len(stream_body)} >>\nstream\n".encode("ascii")
                + stream_body
                + b"\nendstream"
            )
            objects.append(stream_obj)

        out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets: list[int] = [0]
        for idx, obj in enumerate(objects, start=1):
            offsets.append(len(out))
            out.extend(f"{idx} 0 obj\n".encode("ascii"))
            out.extend(obj)
            out.extend(b"\nendobj\n")

        xref_pos = len(out)
        out.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
        out.extend(b"0000000000 65535 f \n")
        for off in offsets[1:]:
            out.extend(f"{off:010d} 00000 n \n".encode("ascii"))

        out.extend(
            (
                f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
                f"startxref\n{xref_pos}\n%%EOF\n"
            ).encode("ascii")
        )
        return bytes(out)


def generate_cv_pdf(raw_cv_data: dict[str, Any]) -> bytes:
    """Render normalized CV data into a downloadable, ATS-parseable PDF document."""
    cv = normalize_cv_data(raw_cv_data)
    template = cv["template"]
    palette = THEMES.get(template, THEMES["ats_classic"])
    pdf = _PdfCanvas(palette)

    p = cv["personal"]
    contact_parts = [x for x in (p["email"], p["phone"], p["location"], p["linkedin"], p["website"]) if x]
    contact_line = "  |  ".join(contact_parts)

    if template == "executive_tech" and palette.banner_rgb:
        # Dark obsidian executive banner with acid-lime accent strip
        banner_h = 84.0 if p["headline"] else 68.0
        banner_y = pdf.PAGE_H - banner_h
        pdf.rect(0, banner_y, pdf.PAGE_W, banner_h, palette.banner_rgb)
        pdf.rect(0, banner_y, pdf.PAGE_W, 3.5, (0.80, 1.00, 0.00))
        pdf.text(pdf.MARGIN_X, pdf.PAGE_H - 34, p["full_name"], size=20.0, font="F2", rgb=palette.banner_text_rgb)
        if p["headline"]:
            pdf.text(pdf.MARGIN_X, pdf.PAGE_H - 52, p["headline"], size=11.0, font="F1", rgb=(0.80, 1.00, 0.00))
        if contact_line:
            for idx, ln in enumerate(_wrap_text(contact_line, pdf.content_w, 8.8)):
                pdf.text(
                    pdf.MARGIN_X,
                    pdf.PAGE_H - (68 if p["headline"] else 52) - idx * 11,
                    ln,
                    size=8.8,
                    font="F1",
                    rgb=(0.84, 0.84, 0.80),
                )
        pdf.y = banner_y - 20
    else:
        if template == "modern_minimal":
            pdf.rect(0, pdf.PAGE_H - 6, pdf.PAGE_W, 6, palette.accent_rgb)
        pdf.text(pdf.MARGIN_X, pdf.y, p["full_name"], size=20.0, font="F2", rgb=palette.primary_rgb)
        pdf.y -= 18
        if p["headline"]:
            pdf.text(pdf.MARGIN_X, pdf.y, p["headline"], size=11.2, font="F2", rgb=palette.accent_rgb)
            pdf.y -= 15
        if contact_line:
            pdf.paragraph(contact_line, size=9.0, font="F1", rgb=palette.muted_rgb, line_gap=12.0)
        pdf.y -= 2
        pdf.line(pdf.MARGIN_X, pdf.y, pdf.PAGE_W - pdf.MARGIN_X, pdf.y, palette.accent_rgb if template == "modern_minimal" else palette.rule_rgb, width=1.1)
        pdf.y -= 14

    if cv["summary"]:
        pdf.section_heading("Professional Summary")
        pdf.paragraph(cv["summary"], size=9.8, font="F1", rgb=palette.primary_rgb)
        pdf.y -= 4

    if template == "executive_tech" and cv["skills"]:
        pdf.section_heading("Core Competencies")
        pdf.paragraph("  |  ".join(cv["skills"]), size=9.6, font="F2", rgb=palette.primary_rgb)
        pdf.y -= 4

    if cv["experiences"]:
        pdf.section_heading("Work Experience")
        for exp in cv["experiences"]:
            pdf.ensure_space(42)
            date_str = _format_date_range(exp["start_date"], exp["end_date"], exp["is_current"])
            pdf.text(pdf.MARGIN_X, pdf.y, exp["title"], size=10.6, font="F2", rgb=palette.primary_rgb)
            if date_str:
                pdf.text_right(pdf.PAGE_W - pdf.MARGIN_X, pdf.y, date_str, size=9.2, font="F2", rgb=palette.muted_rgb)
            pdf.y -= 13.5

            sub_parts = [x for x in (exp["company"], exp["location"]) if x]
            if sub_parts:
                pdf.text(pdf.MARGIN_X, pdf.y, " - ".join(sub_parts), size=9.6, font="F3", rgb=palette.muted_rgb)
                pdf.y -= 13.5

            for bullet in exp["bullets"]:
                pdf.bullet(bullet)
            pdf.y -= 5

    if cv["education"]:
        pdf.section_heading("Education")
        for edu in cv["education"]:
            pdf.ensure_space(34)
            date_str = _format_date_range(edu["start_date"], edu["end_date"], edu["is_current"])
            pdf.text(pdf.MARGIN_X, pdf.y, edu["degree"], size=10.4, font="F2", rgb=palette.primary_rgb)
            if date_str:
                pdf.text_right(pdf.PAGE_W - pdf.MARGIN_X, pdf.y, date_str, size=9.2, font="F2", rgb=palette.muted_rgb)
            pdf.y -= 13.5

            sub_parts = [x for x in (edu["school"], edu["location"], edu["details"]) if x]
            if sub_parts:
                pdf.paragraph(" - ".join(sub_parts), size=9.5, font="F3", rgb=palette.muted_rgb, line_gap=12.5)
            pdf.y -= 3

    if template != "executive_tech" and cv["skills"]:
        pdf.section_heading("Skills")
        pdf.paragraph(", ".join(cv["skills"]), size=9.8, font="F1", rgb=palette.primary_rgb)
        pdf.y -= 4

    if cv["projects"]:
        pdf.section_heading("Projects")
        for proj in cv["projects"]:
            pdf.ensure_space(34)
            header = proj["name"] + (f" ({proj['tech']})" if proj["tech"] else "")
            pdf.text(pdf.MARGIN_X, pdf.y, header, size=10.2, font="F2", rgb=palette.primary_rgb)
            if proj["date"]:
                pdf.text_right(pdf.PAGE_W - pdf.MARGIN_X, pdf.y, proj["date"], size=9.0, font="F1", rgb=palette.muted_rgb)
            pdf.y -= 13.0
            if proj["link"]:
                pdf.text(pdf.MARGIN_X, pdf.y, proj["link"], size=8.8, font="F3", rgb=palette.muted_rgb)
                pdf.y -= 12.0
            for bullet in proj["bullets"]:
                pdf.bullet(bullet)
            pdf.y -= 4

    if cv["certifications"]:
        pdf.section_heading("Certifications")
        for cert in cv["certifications"]:
            pdf.bullet(cert)
        pdf.y -= 3

    if cv["languages"]:
        pdf.section_heading("Languages")
        pdf.paragraph("  |  ".join(cv["languages"]), size=9.6, font="F1", rgb=palette.primary_rgb)

    return pdf.to_bytes()
