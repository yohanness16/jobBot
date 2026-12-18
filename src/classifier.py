from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import re
from datetime import date, datetime, timedelta, timezone
from typing import Optional

from src.models import ClassifiedJob, DepartmentConfig, RawPost, UserProfile

logger = logging.getLogger(__name__)

# Signals that a Telegram post is likely an actual job vacancy rather than a promo/ad
JOB_SIGNAL_WORDS = (
    "vacancy",
    "hiring",
    "job title",
    "position",
    "apply",
    "requirement",
    "qualification",
    "experience",
    "salary",
    "deadline",
    "full-time",
    "full time",
    "part-time",
    "part time",
    "remote",
    "internship",
    "career",
    "opportunity",
    "cv",
    "resume",
    "degree",
    "bachelor",
    "bsc",
    "ba ",
    "responsibilities",
)

TITLE_PATTERNS = [
    re.compile(
        r"^(?:job\s*title|position|role|vacancy|post|title)\s*[:\-–—]\s*(.+)$",
        re.IGNORECASE,
    ),
    re.compile(
        r"^(?:we\s+are\s+hiring|hiring\s+now|now\s+hiring)\s*[:\-–—]?\s*(.+)$",
        re.IGNORECASE,
    ),
]

LOCATION_PATTERN = re.compile(
    r"^(?:location|work\s*place|workplace|city|place\s+of\s+work|duty\s+station)\s*[:\-–—]\s*(.+)$",
    re.IGNORECASE,
)

DEADLINE_PATTERN = re.compile(
    r"^(?:deadline|closing\s*date|application\s*deadline|apply\s*before|last\s*date)\s*[:\-–—]\s*(.+)$",
    re.IGNORECASE,
)

REQ_HEADER_PATTERN = re.compile(
    r"^(?:requirements?|qualifications?|what\s+you(?:'ll)?\s+need|what\s+we\s+are\s+looking\s+for|"
    r"skills?\s*(?:&|and)?\s*qualifications?|education\s*(?:&|and)?\s*experience|eligibility|must\s+have)\s*[:\-–—]?\s*(.*)$",
    re.IGNORECASE,
)

SECTION_STOP_PATTERN = re.compile(
    r"^(?:how\s+to\s+apply|application|apply\s+here|to\s+apply|about\s+us|about\s+the\s+company|"
    r"benefits?|salary|compensation|deadline|closing\s+date|contact|join\s+us|follow\s+us)\b",
    re.IGNORECASE,
)

YEARS_RANGE_PATTERN = re.compile(
    r"\b(\d{1,2})\s*(?:[-–—to]+|\+)?\s*(?:(\d{1,2})\s*)?(?:years?|yrs?)\b",
    re.IGNORECASE,
)


def is_post_too_old(
    posted_at: str,
    max_age_days: int = 7,
    now: Optional[datetime] = None,
) -> bool:
    """Return True if posted_at is older than max_age_days."""
    if max_age_days <= 0 or not posted_at:
        return False
    ref = now or datetime.now(timezone.utc)
    if ref.tzinfo is None:
        ref = ref.replace(tzinfo=timezone.utc)
    try:
        dt = datetime.fromisoformat(posted_at.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt < (ref - timedelta(days=max_age_days))
    except ValueError:
        return False


def _parse_deadline_date(deadline: str, ref_year: int) -> Optional[date]:
    cleaned = re.sub(r"\b(\d{1,2})(?:st|nd|rd|th)\b", r"\1", deadline, flags=re.IGNORECASE)
    cleaned = re.sub(r"[,\s]+", " ", cleaned).strip()

    iso_match = re.search(r"\b(\d{4})[-/](\d{1,2})[-/](\d{1,2})\b", cleaned)
    if iso_match:
        y, m, d = map(int, iso_match.groups())
        try:
            return date(y, m, d)
        except ValueError:
            return None

    slash_match = re.search(r"\b(\d{1,2})[-/](\d{1,2})[-/](\d{2,4})\b", cleaned)
    if slash_match:
        a, b, y = map(int, slash_match.groups())
        if y < 100:
            y += 2000
        # Prefer DD/MM/YYYY unless second token > 12 (MM/DD/YYYY)
        day, month = (b, a) if (b > 12 and a <= 12) else (a, b)
        try:
            return date(y, month, day)
        except ValueError:
            return None

    for fmt in ("%b %d %Y", "%B %d %Y", "%d %b %Y", "%d %B %Y"):
        m = re.search(
            r"\b(?:[A-Za-z]{3,9}\s+\d{1,2}\s+\d{4}|\d{1,2}\s+[A-Za-z]{3,9}\s+\d{4})\b",
            cleaned,
        )
        if m:
            try:
                return datetime.strptime(m.group(0), fmt).date()
            except ValueError:
                continue

    for fmt in ("%b %d", "%B %d", "%d %b", "%d %B"):
        m = re.search(r"\b(?:[A-Za-z]{3,9}\s+\d{1,2}|\d{1,2}\s+[A-Za-z]{3,9})\b", cleaned)
        if m:
            try:
                parsed = datetime.strptime(m.group(0), fmt).date()
                return parsed.replace(year=ref_year)
            except ValueError:
                continue

    return None


def is_deadline_expired(
    deadline: Optional[str],
    now: Optional[datetime] = None,
) -> bool:
    """Return True only when a parsed application deadline date is strictly before today."""
    if not deadline:
        return False
    ref = now or datetime.now(timezone.utc)
    parsed = _parse_deadline_date(deadline, ref.year)
    if parsed is None:
        return False
    return parsed < ref.date()


def compute_content_hash(raw_text: str) -> str:
    """Normalize text by stripping URLs, handles, and extra whitespace to catch cross-channel reposts."""
    cleaned = raw_text.lower()
    cleaned = re.sub(r"https?://\S+", " ", cleaned)
    cleaned = re.sub(r"@\w+", " ", cleaned)
    cleaned = re.sub(r"#\w+", " ", cleaned)
    cleaned = re.sub(r"[^a-z0-9\u1200-\u137f]+", " ", cleaned)  # keep Latin + Ethiopic chars
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return hashlib.sha256(cleaned[:600].encode("utf-8")).hexdigest()


def user_matches_job(user: UserProfile, job: ClassifiedJob) -> bool:
    """Check whether a classified job matches a user's registered departments, experience, and reference keywords."""
    if not user.is_active:
        return False

    if not user.departments:
        return False
    if job.department not in user.departments:
        return False

    if user.experience_level != "Any" and job.experience_level != "Any":
        if user.experience_level == "Entry / Junior":
            if job.experience_level not in {"Entry", "Junior", "Entry / Junior"}:
                return False
        elif user.experience_level != job.experience_level:
            return False

    if user.keywords:
        haystack = " ".join(
            [
                job.title,
                job.department,
                " ".join(job.skills),
                " ".join(job.requirements),
                job.raw_text,
            ]
        ).lower()
        if not any(kw.lower() in haystack for kw in user.keywords):
            return False

    return True


def _keyword_matches(text_lower: str, keyword: str) -> bool:
    """Word-boundary-aware matcher that also handles tokens with symbols like C#, Node.js, UI/UX."""
    escaped = re.escape(keyword)
    pattern = rf"(?<![a-z0-9]){escaped}(?![a-z0-9])"
    return re.search(pattern, text_lower) is not None


def _clean_line(line: str) -> str:
    line = re.sub(r"^[\s•●▪▫◦‣⁃\-–—*✅✔📌🔹🔸👉🔥⚡📢💼🚀]+", "", line).strip()
    return re.sub(r"\s+", " ", line)


class JobClassifier:
    """Classifies raw Telegram job posts by department and extracts requirements, experience, and metadata."""

    def __init__(
        self,
        departments: list[DepartmentConfig],
        fallback: DepartmentConfig,
        mode: str = "rules",
        gemini_api_key: str = "",
        gemini_model: str = "gemini-2.5-flash",
    ) -> None:
        self.departments = departments
        self.fallback = fallback
        self.mode = mode
        self.gemini_api_key = gemini_api_key
        self.gemini_model = gemini_model
        self._genai_client = None

        if self.mode in {"ai", "hybrid"} and self.gemini_api_key:
            try:
                from google import genai  # type: ignore

                self._genai_client = genai.Client(api_key=self.gemini_api_key)
                logger.info("Gemini AI classifier enabled (%s).", self.gemini_model)
            except Exception as exc:
                logger.warning("Could not initialize google-genai client, falling back to rules: %s", exc)
                self._genai_client = None

    async def classify(self, post: RawPost) -> ClassifiedJob:
        if self._genai_client is not None and self.mode in {"ai", "hybrid"}:
            ai_result = await self._classify_with_gemini(post)
            if ai_result is not None:
                return ai_result
            if self.mode == "ai":
                logger.warning("AI classification failed for %s; falling back to rules.", post.post_url)

        return self.classify_with_rules(post)

    def classify_with_rules(self, post: RawPost) -> ClassifiedJob:
        text = post.raw_text.strip()
        text_lower = text.lower()
        content_hash = compute_content_hash(text)

        is_job = self._looks_like_job_post(text_lower)
        title = self._extract_title(text)
        department, confidence, matched_skills = self._classify_department(
            text_lower=text_lower,
            title_lower=title.lower(),
            default_department=post.default_department,
        )
        experience_level, min_years = self._extract_experience(text_lower)
        requirements = self._extract_requirements(text)
        location = self._extract_location(text, text_lower)
        deadline = self._extract_deadline(text)

        return ClassifiedJob(
            channel_username=post.channel_username,
            channel_label=post.channel_label,
            message_id=post.message_id,
            post_url=post.post_url,
            content_hash=content_hash,
            raw_text=text,
            title=title,
            department=department,
            experience_level=experience_level,
            min_years=min_years,
            requirements=requirements,
            skills=matched_skills[:8],
            location=location,
            deadline=deadline,
            posted_at=post.posted_at,
            is_job_post=is_job,
            confidence=confidence,
            apply_url=post.apply_url,
            is_remote=post.is_remote or (location is not None and "remote" in location.lower()),
        )

    def _looks_like_job_post(self, text_lower: str) -> bool:
        if len(text_lower) < 40:
            return False
        hits = sum(1 for word in JOB_SIGNAL_WORDS if word in text_lower)
        return hits >= 1

    def _extract_title(self, text: str) -> str:
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        for line in lines[:12]:
            cleaned = _clean_line(line)
            for pattern in TITLE_PATTERNS:
                m = pattern.match(cleaned)
                if m:
                    candidate = m.group(1).strip(" -–—:|")
                    if 3 <= len(candidate) <= 100:
                        return candidate

        for line in lines[:5]:
            cleaned = _clean_line(line)
            if not cleaned or cleaned.startswith("#") or cleaned.startswith("http") or cleaned.startswith("@"):
                continue
            if len(cleaned) <= 100:
                return cleaned
            return cleaned[:97].rstrip() + "..."
        return "Untitled Job Opportunity"

    def _classify_department(
        self,
        text_lower: str,
        title_lower: str,
        default_department: Optional[str],
    ) -> tuple[str, float, list[str]]:
        best_dept = self.fallback.name
        best_score = 0.0
        best_skills: list[str] = []

        for dept in self.departments:
            score = 0.0
            matched: list[str] = []

            for kw in dept.strong_keywords:
                if _keyword_matches(title_lower, kw):
                    score += 6.0
                    matched.append(kw)
                elif _keyword_matches(text_lower, kw):
                    score += 3.0
                    matched.append(kw)

            for kw in dept.keywords:
                if _keyword_matches(title_lower, kw):
                    score += 2.5
                    matched.append(kw)
                elif _keyword_matches(text_lower, kw):
                    score += 1.0
                    matched.append(kw)

            if score > best_score:
                best_score = score
                best_dept = dept.name
                best_skills = list(dict.fromkeys(matched))

        if best_score < 2.0 and default_department:
            return default_department, 0.5, best_skills

        if best_score < 2.0:
            return self.fallback.name, 0.25, best_skills

        confidence = min(0.99, round(0.45 + best_score * 0.07, 2))
        return best_dept, confidence, best_skills

    def _extract_experience(self, text_lower: str) -> tuple[str, Optional[int]]:
        if any(
            _keyword_matches(text_lower, phrase)
            for phrase in (
                "fresh graduate",
                "0 year",
                "0-1 year",
                "no experience",
                "entry level",
                "entry-level",
                "trainee",
                "internship",
                "intern",
            )
        ):
            return "Entry", 0

        years_found: list[int] = []
        for match in YEARS_RANGE_PATTERN.finditer(text_lower):
            start_yr = int(match.group(1))
            if 0 <= start_yr <= 25:
                years_found.append(start_yr)

        min_years = min(years_found) if years_found else None

        if min_years is not None:
            if min_years == 0:
                return "Entry", 0
            if min_years <= 2:
                return "Junior", min_years
            if min_years <= 5:
                return "Mid-Level", min_years
            return "Senior", min_years

        if any(_keyword_matches(text_lower, word) for word in ("senior", "sr.", "lead", "principal", "head of", "director", "manager")):
            return "Senior", None
        if any(_keyword_matches(text_lower, word) for word in ("mid-level", "mid level", "intermediate")):
            return "Mid-Level", None
        if any(_keyword_matches(text_lower, word) for word in ("junior", "jr.")):
            return "Junior", None

        return "Any", None

    def _extract_requirements(self, text: str) -> list[str]:
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        reqs: list[str] = []
        in_req_section = False

        for line in lines:
            cleaned = _clean_line(line)
            if not cleaned:
                continue

            header_match = REQ_HEADER_PATTERN.match(cleaned)
            if header_match:
                in_req_section = True
                inline_rest = header_match.group(1).strip()
                if len(inline_rest) >= 8:
                    reqs.append(inline_rest[:160])
                continue

            if in_req_section:
                if SECTION_STOP_PATTERN.match(cleaned):
                    break
                if len(cleaned) >= 8:
                    reqs.append(cleaned[:160])
                if len(reqs) >= 5:
                    break

        if not reqs:
            req_cues = ("degree", "bsc", "ba ", "msc", "diploma", "experience", "proficient", "knowledge of", "skills", "fluent")
            for line in lines:
                cleaned = _clean_line(line)
                low = cleaned.lower()
                if any(cue in low for cue in req_cues) and 10 <= len(cleaned) <= 180:
                    reqs.append(cleaned)
                if len(reqs) >= 4:
                    break

        return list(dict.fromkeys(reqs))[:5]

    def _extract_location(self, text: str, text_lower: str) -> Optional[str]:
        for line in text.splitlines():
            cleaned = _clean_line(line)
            m = LOCATION_PATTERN.match(cleaned)
            if m:
                return m.group(1).strip()[:80]
        if "remote" in text_lower:
            return "Remote"
        if "hybrid" in text_lower:
            return "Hybrid"
        return None

    def _extract_deadline(self, text: str) -> Optional[str]:
        for line in text.splitlines():
            cleaned = _clean_line(line)
            m = DEADLINE_PATTERN.match(cleaned)
            if m:
                return m.group(1).strip()[:80]
        return None

    async def _classify_with_gemini(self, post: RawPost) -> Optional[ClassifiedJob]:
        dept_names = [d.name for d in self.departments] + [self.fallback.name]
        prompt = (
            "Analyze this Telegram post and return ONLY valid JSON with these exact keys:\n"
            '{"is_job_post": bool, "title": str, "department": str, '
            '"experience_level": "Entry" | "Junior" | "Mid-Level" | "Senior" | "Any", '
            '"min_years": int | null, "requirements": [str], "skills": [str], '
            '"location": str | null, "deadline": str | null}\n\n'
            f"Allowed departments: {json.dumps(dept_names)}\n"
            "Keep requirements to max 5 short bullet strings summarizing what is needed to apply.\n\n"
            f"POST:\n{post.raw_text[:3000]}"
        )

        def _call() -> str:
            resp = self._genai_client.models.generate_content(
                model=self.gemini_model,
                contents=prompt,
                config={"response_mime_type": "application/json"},
            )
            return resp.text or ""

        try:
            raw_json = await asyncio.to_thread(_call)
            data = json.loads(raw_json)
            dept = data.get("department", self.fallback.name)
            if dept not in dept_names:
                dept = self.fallback.name
            exp = data.get("experience_level", "Any")
            if exp not in {"Entry", "Junior", "Mid-Level", "Senior", "Any"}:
                exp = "Any"
            loc = str(data["location"])[:80] if data.get("location") else None
            return ClassifiedJob(
                channel_username=post.channel_username,
                channel_label=post.channel_label,
                message_id=post.message_id,
                post_url=post.post_url,
                content_hash=compute_content_hash(post.raw_text),
                raw_text=post.raw_text.strip(),
                title=str(data.get("title") or self._extract_title(post.raw_text))[:100],
                department=dept,
                experience_level=exp,
                min_years=data.get("min_years") if isinstance(data.get("min_years"), int) else None,
                requirements=[str(r)[:160] for r in (data.get("requirements") or [])[:5]],
                skills=[str(s)[:40] for s in (data.get("skills") or [])[:8]],
                location=loc,
                deadline=str(data["deadline"])[:80] if data.get("deadline") else None,
                posted_at=post.posted_at,
                is_job_post=bool(data.get("is_job_post", True)),
                confidence=0.95,
                apply_url=post.apply_url,
                is_remote=post.is_remote or (loc is not None and "remote" in loc.lower()),
            )
        except Exception as exc:
            logger.warning("Gemini classification error for %s: %s", post.post_url, exc)
            return None
