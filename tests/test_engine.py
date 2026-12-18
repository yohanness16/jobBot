from __future__ import annotations

import unittest
from pathlib import Path

from src.classifier import JobClassifier, compute_content_hash, user_matches_job
from src.config import load_departments, normalize_channel_username
from src.formatter import format_job_card
from src.models import ChannelConfig, UserProfile
from src.scraper import parse_channel_html

SAMPLE_HTML = """
<div class="tgme_widget_message_wrap">
  <div class="tgme_widget_message" data-post="techjobs/101">
    <div class="tgme_widget_message_text">
      Position: Backend Python Developer<br/>
      Location: Addis Ababa (Hybrid)<br/>
      Experience: 2+ years<br/>
      Requirements:<br/>
      - BSc in Computer Science or Software Engineering<br/>
      - Strong experience with Python, Django, and PostgreSQL<br/>
      - Familiarity with Docker and REST APIs<br/>
      Deadline: Dec 20, 2026<br/>
      Apply at jobs@example.com
    </div>
    <a class="tgme_widget_message_date" href="https://t.me/techjobs/101">
      <time datetime="2026-12-04T08:00:00+00:00"></time>
    </a>
  </div>
</div>
<div class="tgme_widget_message_wrap">
  <div class="tgme_widget_message" data-post="techjobs/102">
    <div class="tgme_widget_message_text">
      Job Title: Senior Accountant<br/>
      Requirements:<br/>
      - BA in Accounting and Finance<br/>
      - 5+ years of experience with IFRS and Peachtree<br/>
      Deadline: Dec 25, 2026
    </div>
    <a class="tgme_widget_message_date" href="https://t.me/techjobs/102">
      <time datetime="2026-12-04T09:00:00+00:00"></time>
    </a>
  </div>
</div>
"""


class TestJobBotEngine(unittest.TestCase):
    def setUp(self) -> None:
        root = Path(__file__).resolve().parent.parent
        self.departments, self.fallback = load_departments(root / "config" / "departments.json")
        self.classifier = JobClassifier(self.departments, self.fallback, mode="rules")
        self.channel = ChannelConfig(username="techjobs", label="Tech Jobs")

    def test_normalize_channel_username(self) -> None:
        self.assertEqual(normalize_channel_username("@my_jobs"), "my_jobs")
        self.assertEqual(normalize_channel_username("https://t.me/s/my_jobs/"), "my_jobs")
        self.assertEqual(normalize_channel_username("https://t.me/my_jobs/42"), "my_jobs")

    def test_parse_channel_html(self) -> None:
        posts = parse_channel_html(SAMPLE_HTML, self.channel)
        self.assertEqual(len(posts), 2)
        self.assertEqual(posts[0].message_id, 101)
        self.assertIn("Backend Python Developer", posts[0].raw_text)
        self.assertEqual(posts[1].message_id, 102)

    def test_classify_it_and_finance_jobs(self) -> None:
        posts = parse_channel_html(SAMPLE_HTML, self.channel)

        it_job = self.classifier.classify_with_rules(posts[0])
        self.assertTrue(it_job.is_job_post)
        self.assertEqual(it_job.title, "Backend Python Developer")
        self.assertEqual(it_job.department, "IT & Software")
        self.assertEqual(it_job.experience_level, "Junior")
        self.assertEqual(it_job.min_years, 2)
        self.assertEqual(it_job.location, "Addis Ababa (Hybrid)")
        self.assertEqual(it_job.deadline, "Dec 20, 2026")
        self.assertGreaterEqual(len(it_job.requirements), 2)
        self.assertIn("python", it_job.skills)

        fin_job = self.classifier.classify_with_rules(posts[1])
        self.assertEqual(fin_job.department, "Finance & Accounting")
        self.assertEqual(fin_job.experience_level, "Mid-Level")
        self.assertEqual(fin_job.min_years, 5)

    def test_dedup_hash_ignores_channel_footer(self) -> None:
        post_a = "Hiring: Software Engineer with Python and Django. Apply now! Join @channel_one"
        post_b = "Hiring: Software Engineer with Python and Django. Apply now! Join @channel_two https://t.me/channel_two"
        self.assertEqual(compute_content_hash(post_a), compute_content_hash(post_b))

    def test_user_matching_and_formatting(self) -> None:
        posts = parse_channel_html(SAMPLE_HTML, self.channel)
        it_job = self.classifier.classify_with_rules(posts[0])
        fin_job = self.classifier.classify_with_rules(posts[1])

        it_user = UserProfile(
            telegram_id=12345,
            username="dev",
            full_name="Alex",
            departments=["IT & Software"],
            experience_level="Junior",
            keywords=["python"],
            is_active=True,
        )
        self.assertTrue(user_matches_job(it_user, it_job))
        self.assertFalse(user_matches_job(it_user, fin_job))

        card = format_job_card(it_job, {d.name: d.emoji for d in self.departments})
        self.assertIn("Backend Python Developer", card)
        self.assertIn("What's Needed / Requirements:", card)

    def test_engineering_and_entry_classification(self) -> None:
        from src.models import RawPost

        elec_post = RawPost(
            channel_username="ethiojobsofficial",
            channel_label="EthioJobs",
            message_id=201,
            post_url="https://t.me/ethiojobsofficial/201",
            raw_text="Job Title: Senior Electrician\nRequirements:\n- Diploma in Electrical Engineering\n- 6+ years experience",
            posted_at="2026-12-09T08:00:00+00:00",
        )
        elec_job = self.classifier.classify_with_rules(elec_post)
        self.assertEqual(elec_job.department, "Engineering")
        self.assertEqual(elec_job.experience_level, "Senior")

        entry_post = RawPost(
            channel_username="arifjobs",
            channel_label="Arif Jobs",
            message_id=202,
            post_url="https://t.me/arifjobs/202",
            raw_text="Position: Graduate Trainee Mechanic\nRequirements:\n- Fresh graduate in Mechanical Engineering\n- 0 years experience",
            posted_at="2026-12-09T08:00:00+00:00",
        )
        entry_job = self.classifier.classify_with_rules(entry_post)
        self.assertEqual(entry_job.department, "Engineering")
        self.assertEqual(entry_job.experience_level, "Entry")
        self.assertEqual(entry_job.min_years, 0)

    def test_department_broadcast_channels_and_bot_description(self) -> None:
        import asyncio
        import tempfile
        from unittest.mock import AsyncMock

        from src.bot import BOT_DESCRIPTION, BOT_SHORT_DESCRIPTION
        from src.database import Database
        from src.main import notify_department_channel
        from src.models import ClassifiedJob

        self.assertLessEqual(len(BOT_SHORT_DESCRIPTION), 120)
        self.assertLessEqual(len(BOT_DESCRIPTION), 512)

        dept_channels = {d.name: d.broadcast_channel for d in self.departments if d.broadcast_channel}
        self.assertEqual(dept_channels.get("IT & Software"), "@ALLITJOBS9")
        self.assertEqual(dept_channels.get("Engineering"), "@ALLENGINEERINGJOBS9")

        async def _verify() -> None:
            with tempfile.TemporaryDirectory() as tmp:
                db = Database(Path(tmp) / "test.db")
                await db.connect()
                try:
                    job = ClassifiedJob(
                        channel_username="src",
                        channel_label="Source",
                        message_id=1,
                        post_url="https://t.me/src/1",
                        content_hash="hash1",
                        raw_text="Hiring Python Developer",
                        title="Python Developer",
                        department="IT & Software",
                        experience_level="Junior",
                        min_years=2,
                        requirements=["2+ years Python"],
                        skills=["python"],
                        location="Addis Ababa",
                        deadline=None,
                        posted_at="2026-12-09T08:00:00+00:00",
                    )
                    job.job_id = await db.save_job(job)

                    bot = AsyncMock()
                    emojis = {d.name: d.emoji for d in self.departments}

                    posted_first = await notify_department_channel(bot, db, job, emojis, dept_channels)
                    self.assertTrue(posted_first)
                    bot.send_message.assert_awaited_once()
                    self.assertEqual(bot.send_message.call_args.kwargs["chat_id"], "@ALLITJOBS9")

                    posted_second = await notify_department_channel(bot, db, job, emojis, dept_channels)
                    self.assertFalse(posted_second)
                    bot.send_message.assert_awaited_once()
                finally:
                    await db.close()

        asyncio.run(_verify())

    def test_freshness_and_deadline_safeguards(self) -> None:
        from datetime import datetime, timezone

        from src.classifier import is_deadline_expired, is_post_too_old

        ref_now = datetime(2026, 12, 9, 10, 0, tzinfo=timezone.utc)

        # Age safeguard (7 days)
        self.assertTrue(is_post_too_old("2026-12-01T10:00:00+00:00", max_age_days=7, now=ref_now))
        self.assertFalse(is_post_too_old("2026-12-07T10:00:00+00:00", max_age_days=7, now=ref_now))
        self.assertFalse(is_post_too_old("2026-12-01T10:00:00+00:00", max_age_days=0, now=ref_now))

        # Deadline safeguard
        self.assertTrue(is_deadline_expired("Dec 5, 2026", now=ref_now))
        self.assertTrue(is_deadline_expired("2026-12-08", now=ref_now))
        self.assertTrue(is_deadline_expired("01/12/2026", now=ref_now))
        self.assertFalse(is_deadline_expired("Dec 9, 2026", now=ref_now))
        self.assertFalse(is_deadline_expired("Dec 20, 2026", now=ref_now))
        self.assertFalse(is_deadline_expired("ASAP", now=ref_now))
        self.assertFalse(is_deadline_expired(None, now=ref_now))

    def test_remote_channels_removed_and_remote_sites_configured(self) -> None:
        from src.config import load_channels, load_remote_sources

        root = Path(__file__).resolve().parent.parent
        channels = load_channels(root / "config" / "channels.json")
        usernames = {c.username.lower() for c in channels}
        for removed in ("remotejobss", "remoteit", "remoteok", "remotejobs", "frontend_remote"):
            self.assertNotIn(removed, usernames)

        remote_sources = load_remote_sources(root / "config" / "remote_sources.json")
        source_ids = {s.id for s in remote_sources if s.enabled}
        self.assertIn("weworkremotely", source_ids)
        self.assertIn("djinni_remote", source_ids)
        self.assertIn("remotive", source_ids)

    def test_remote_scrapers_rss_djinni_remotive(self) -> None:
        from src.models import RemoteSourceConfig
        from src.remote_scraper import parse_djinni_html, parse_remotive_json, parse_rss_feed

        wwr_rss = """<?xml version="1.0" encoding="UTF-8"?>
        <rss version="2.0"><channel>
          <item>
            <title>Acme Labs: Senior Python Engineer</title>
            <link>https://weworkremotely.com/remote-jobs/acme-senior-python</link>
            <guid>https://weworkremotely.com/remote-jobs/acme-senior-python</guid>
            <pubDate>Thu, 18 Dec 2026 10:00:00 +0000</pubDate>
            <region>Anywhere in the World</region>
            <category>Full-Stack Programming</category>
            <description><![CDATA[<p>Build Python &amp; PostgreSQL APIs. <a href="https://boards.greenhouse.io/acme/jobs/123">Apply Here</a></p>]]></description>
          </item>
        </channel></rss>"""
        wwr_src = RemoteSourceConfig(id="weworkremotely", label="We Work Remotely", source_type="rss", url="https://weworkremotely.com/remote-jobs.rss")
        posts = parse_rss_feed(wwr_rss, wwr_src, limit=5)
        self.assertEqual(len(posts), 1)
        self.assertTrue(posts[0].is_remote)
        self.assertEqual(posts[0].apply_url, "https://boards.greenhouse.io/acme/jobs/123")
        self.assertIn("Senior Python Engineer", posts[0].raw_text)

        djinni_html = """
        <li id="job-item-991">
          <a class="job-item__title-link" href="/jobs/991-python-backend/">Python Backend Engineer</a>
          <div class="job-item__description">Django, FastAPI, AWS remote role</div>
        </li>"""
        djinni_src = RemoteSourceConfig(id="djinni_remote", label="Djinni Remote", source_type="djinni", url="https://djinni.co/jobs/rss/?employment=remote")
        d_posts = parse_djinni_html(djinni_html, djinni_src, limit=5)
        self.assertEqual(len(d_posts), 1)
        self.assertEqual(d_posts[0].post_url, "https://djinni.co/jobs/991-python-backend/")

        rem_src = RemoteSourceConfig(id="remotive", label="Remotive", source_type="remotive", url="https://remotive.com/api/remote-jobs")
        r_posts = parse_remotive_json(
            {
                "jobs": [
                    {
                        "id": 55,
                        "title": "DevOps Engineer",
                        "company_name": "CloudCo",
                        "url": "https://remotive.com/remote-jobs/devops/devops-engineer-55",
                        "candidate_required_location": "Worldwide",
                        "category": "DevOps / Sysadmin",
                        "tags": ["docker", "kubernetes"],
                        "publication_date": "2026-12-18T08:00:00Z",
                        "description": "<p>Manage Kubernetes clusters.</p>",
                    }
                ]
            },
            rem_src,
            limit=5,
        )
        self.assertEqual(len(r_posts), 1)
        self.assertTrue(r_posts[0].is_remote)

    def test_link_resolver_extract_and_ssrf_guard(self) -> None:
        import asyncio
        from src.link_resolver import extract_apply_url_from_html, extract_candidate_urls, is_safe_public_url, resolve_real_job_link

        self.assertFalse(is_safe_public_url("http://127.0.0.1:8080/admin"))
        self.assertFalse(is_safe_public_url("http://localhost/test"))
        self.assertFalse(is_safe_public_url("ftp://example.com/file"))
        self.assertTrue(is_safe_public_url("https://boards.greenhouse.io/company/jobs/1"))

        candidates = extract_candidate_urls(
            "Join @channel https://t.me/somechannel Apply via https://bit.ly/3xyz or https://boards.greenhouse.io/acme/jobs/77."
        )
        self.assertEqual(candidates[0], "https://boards.greenhouse.io/acme/jobs/77")

        wrapper_html = """
        <html><body>
          <a href="https://twitter.com/intent/tweet?url=x">Share</a>
          <a id="job-cta-apply" href="https://jobs.lever.co/acme/999">Apply for this position</a>
        </body></html>"""
        self.assertEqual(
            extract_apply_url_from_html(wrapper_html, "https://weworkremotely.com/remote-jobs/acme"),
            "https://jobs.lever.co/acme/999",
        )

        class FakeResp:
            def __init__(self, url: str, body: str) -> None:
                self.url = url
                self._body = body.encode("utf-8")
                self.headers = {"Content-Type": "text/html"}

            async def __aenter__(self) -> "FakeResp":
                return self

            async def __aexit__(self, *args: object) -> None:
                return None

            class _Content:
                def __init__(self, raw: bytes) -> None:
                    self._raw = raw

                async def read(self, _: int) -> bytes:
                    return self._raw

            @property
            def content(self) -> "_Content":
                return self._Content(self._body)

        class FakeSession:
            def get(self, url: str, **_: object) -> FakeResp:
                if "bit.ly" in url:
                    return FakeResp("https://weworkremotely.com/remote-jobs/acme", wrapper_html)
                return FakeResp("https://jobs.lever.co/acme/999", "<html><body>Lever Application Form</body></html>")

        resolved = asyncio.run(resolve_real_job_link(FakeSession(), ["https://bit.ly/abc"]))
        self.assertEqual(resolved, "https://jobs.lever.co/acme/999")

    def test_cv_pdf_generation_and_ats_analyzer(self) -> None:
        from src.cv_pdf import analyze_cv_ats, generate_cv_pdf

        sample_cv = {
            "template": "ats_classic",
            "target_role": "Backend Python Engineer",
            "personal": {
                "full_name": "Abebe Kebede",
                "headline": "Backend Python Engineer",
                "email": "abebe@example.com",
                "phone": "+251911223344",
                "location": "Addis Ababa, Ethiopia",
                "linkedin": "linkedin.com/in/abebe",
            },
            "summary": "Backend engineer with 4 years of experience building scalable Python, Django, and PostgreSQL services for fintech and job platforms.",
            "experiences": [
                {
                    "title": "Software Engineer",
                    "company": "EthioPay",
                    "location": "Addis Ababa",
                    "start_date": "Jan 2023",
                    "end_date": "Present",
                    "is_current": True,
                    "bullets": [
                        "Engineered FastAPI microservices handling 50k+ daily requests.",
                        "Reduced SQL query latency by 42% through indexing.",
                    ],
                },
                {
                    "title": "Junior Developer",
                    "company": "AddisSoft",
                    "location": "Remote",
                    "start_date": "Jun 2021",
                    "end_date": "Dec 2022",
                    "is_current": False,
                    "bullets": ["Built automated Docker CI pipelines and REST endpoints."],
                },
            ],
            "education": [
                {
                    "degree": "BSc in Computer Science",
                    "school": "Addis Ababa University",
                    "start_date": "Oct 2017",
                    "end_date": "Jul 2021",
                }
            ],
            "skills": ["Python", "Django", "FastAPI", "PostgreSQL", "Docker"],
            "certifications": ["AWS Cloud Practitioner"],
            "languages": ["English", "Amharic"],
        }

        analysis = analyze_cv_ats(sample_cv, target_keywords=["Python", "Docker", "Kubernetes"])
        self.assertEqual(analysis["score"], 100)
        self.assertEqual(analysis["keyword_match_pct"], 67)
        self.assertIn("Kubernetes", analysis["missing_keywords"])

        for tpl in ("ats_classic", "modern_minimal", "executive_tech"):
            sample_cv["template"] = tpl
            pdf_bytes = generate_cv_pdf(sample_cv)
            self.assertTrue(pdf_bytes.startswith(b"%PDF-1.4"))
            self.assertTrue(pdf_bytes.rstrip().endswith(b"%%EOF"))
            self.assertIn(b"Abebe Kebede", pdf_bytes)
            self.assertIn(b"EthioPay", pdf_bytes)
            self.assertIn(b"Jan 2023 - Present", pdf_bytes)

    def test_web_app_endpoints_and_db_cv_storage(self) -> None:
        import asyncio
        import tempfile
        from aiohttp.test_utils import TestClient, TestServer
        from src.database import Database
        from src.models import ClassifiedJob
        from src.webapp import create_web_app

        async def _verify() -> None:
            with tempfile.TemporaryDirectory() as tmp:
                db = Database(Path(tmp) / "test.db")
                await db.connect()
                try:
                    job = ClassifiedJob(
                        channel_username="remote_weworkremotely",
                        channel_label="We Work Remotely",
                        message_id=9001,
                        post_url="https://weworkremotely.com/remote-jobs/test",
                        apply_url="https://boards.greenhouse.io/test/jobs/1",
                        is_remote=True,
                        content_hash="remote_hash_1",
                        raw_text="Senior Python Developer Remote",
                        title="Senior Python Developer",
                        department="IT & Software",
                        experience_level="Senior",
                        min_years=5,
                        requirements=["5+ yrs Python"],
                        skills=["python", "docker"],
                        location="Worldwide Remote",
                        deadline=None,
                        posted_at="2026-12-18T08:00:00+00:00",
                    )
                    await db.save_job(job)

                    await db.save_user_cv(42, {"personal": {"full_name": "Sara Tesfaye"}, "skills": ["Python"]}, template="modern_minimal")
                    saved_cv = await db.get_user_cv(42)
                    self.assertIsNotNone(saved_cv)
                    assert saved_cv is not None
                    self.assertEqual(saved_cv["template"], "modern_minimal")

                    root = Path(__file__).resolve().parent.parent
                    app = create_web_app(
                        db,
                        self.departments,
                        self.fallback,
                        channels_config_path=root / "config" / "channels.json",
                        remote_sources_config_path=root / "config" / "remote_sources.json",
                        bot_username="alljobsfinderbot",
                    )
                    async with TestClient(TestServer(app)) as client:
                        r_home = await client.get("/app")
                        self.assertEqual(r_home.status, 200)
                        html_body = await r_home.text()
                        self.assertIn("Filtered <span>Job Board</span>", html_body)
                        self.assertIn('href="/cv"', html_body)
                        self.assertIn('href="/sources"', html_body)
                        self.assertNotIn("heroCanvas", html_body)

                        r_cv = await client.get("/cv")
                        self.assertEqual(r_cv.status, 200)
                        cv_html = await r_cv.text()
                        self.assertIn("ATS <span>CV Studio</span>", cv_html)
                        self.assertIn("/api/cv/pdf", cv_html)

                        r_sources = await client.get("/sources")
                        self.assertEqual(r_sources.status, 200)
                        self.assertIn("Monitored <span>Feeds", await r_sources.text())

                        r_jobs = await client.get("/api/jobs?scope=remote")
                        self.assertEqual(r_jobs.status, 200)
                        jobs_data = await r_jobs.json()
                        self.assertEqual(jobs_data["total"], 1)
                        job_id = jobs_data["jobs"][0]["id"]
                        self.assertEqual(jobs_data["jobs"][0]["apply_url"], "https://boards.greenhouse.io/test/jobs/1")
                        self.assertTrue(jobs_data["jobs"][0]["is_remote"])

                        r_job_one = await client.get(f"/api/jobs/{job_id}")
                        self.assertEqual(r_job_one.status, 200)
                        self.assertEqual((await r_job_one.json())["title"], "Senior Python Developer")

                        r_src = await client.get("/api/sources")
                        self.assertEqual(r_src.status, 200)
                        src_data = await r_src.json()
                        self.assertEqual(src_data["bot_username"], "alljobsfinderbot")
                        self.assertGreaterEqual(len(src_data["remote_sources"]), 3)

                        r_pdf = await client.post(
                            "/api/cv/pdf",
                            json={"template": "ats_classic", "personal": {"full_name": "Sara Tesfaye"}, "skills": ["Python"]},
                        )
                        self.assertEqual(r_pdf.status, 200)
                        self.assertEqual(r_pdf.headers.get("Content-Type"), "application/pdf")
                        self.assertTrue((await r_pdf.read()).startswith(b"%PDF-1.4"))
                finally:
                    await db.close()

        asyncio.run(_verify())

    def test_bot_cv_delivery_and_tailor_flow(self) -> None:
        import asyncio
        import tempfile
        from unittest.mock import AsyncMock
        from aiogram.fsm.context import FSMContext
        from aiogram.fsm.storage.base import StorageKey
        from aiogram.fsm.storage.memory import MemoryStorage
        from src.cv_bot import deliver_cv_pdf, open_cv_for_job
        from src.database import Database
        from src.models import ClassifiedJob

        async def _verify() -> None:
            with tempfile.TemporaryDirectory() as tmp:
                db = Database(Path(tmp) / "test.db")
                await db.connect()
                try:
                    msg = AsyncMock()
                    cv_payload = {
                        "template": "ats_classic",
                        "target_role": "Python Developer",
                        "personal": {
                            "full_name": "Dawit Bekele",
                            "headline": "Python Developer",
                            "email": "dawit@example.com",
                            "phone": "+251911000111",
                            "location": "Addis Ababa",
                        },
                        "summary": "Backend engineer with 3 years of experience delivering Python and PostgreSQL APIs.",
                        "experiences": [
                            {
                                "title": "Python Developer",
                                "company": "Sheger Tech",
                                "location": "Remote",
                                "start_date": "Feb 2023",
                                "end_date": "Present",
                                "is_current": True,
                                "bullets": ["Built async scrapers handling 10k posts daily."],
                            }
                        ],
                        "education": [
                            {
                                "degree": "BSc Software Engineering",
                                "school": "AAiT",
                                "start_date": "2018",
                                "end_date": "2022",
                            }
                        ],
                        "skills": ["Python", "Django", "PostgreSQL"],
                    }

                    await deliver_cv_pdf(
                        msg,
                        db,
                        telegram_id=777,
                        raw_cv=cv_payload,
                        target_keywords=["Python", "Docker"],
                    )
                    msg.answer_document.assert_awaited_once()
                    doc = msg.answer_document.call_args.kwargs["document"]
                    self.assertTrue(doc.data.startswith(b"%PDF-1.4"))
                    self.assertIn("Target Job Keyword Match", msg.answer_document.call_args.kwargs["caption"])

                    job = ClassifiedJob(
                        channel_username="remote_weworkremotely",
                        channel_label="We Work Remotely",
                        message_id=501,
                        post_url="https://weworkremotely.com/remote-jobs/501",
                        apply_url="https://jobs.lever.co/acme/501",
                        is_remote=True,
                        content_hash="tailor_hash_501",
                        raw_text="Senior Python Engineer",
                        title="Senior Python Engineer",
                        department="IT & Software",
                        experience_level="Senior",
                        min_years=4,
                        requirements=["Python"],
                        skills=["python", "docker"],
                        location="Remote",
                        deadline=None,
                        posted_at="2026-12-18T08:00:00+00:00",
                    )
                    job_id = await db.save_job(job)
                    assert job_id is not None

                    storage = MemoryStorage()
                    state = FSMContext(storage=storage, key=StorageKey(bot_id=1, chat_id=777, user_id=777))
                    tailor_msg = AsyncMock()
                    await open_cv_for_job(tailor_msg, db, 777, job_id, state)
                    tailor_msg.answer.assert_awaited_once()
                    self.assertIn("Tailor CV for: Senior Python Engineer", tailor_msg.answer.call_args.args[0])
                finally:
                    await db.close()

        asyncio.run(_verify())


if __name__ == "__main__":
    unittest.main()
