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


if __name__ == "__main__":
    unittest.main()
