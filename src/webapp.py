from __future__ import annotations

import logging
import os
from typing import Optional

from aiohttp import web

from src.database import Database
from src.models import DepartmentConfig

logger = logging.getLogger(__name__)

HTML_JOB_BOARD = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
  <title>Job Board — Telegram Job Bot</title>
  <script src="https://telegram.org/js/telegram-web-app.js"></script>
  <style>
    :root {
      --bg: var(--tg-theme-bg-color, #0f172a);
      --surface: var(--tg-theme-secondary-bg-color, #1e293b);
      --text: var(--tg-theme-text-color, #f8fafc);
      --muted: var(--tg-theme-hint-color, #94a3b8);
      --accent: var(--tg-theme-button-color, #3b82f6);
      --accent-text: var(--tg-theme-button-text-color, #ffffff);
      --border: rgba(148, 163, 184, 0.18);
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.45;
      padding-bottom: 40px;
    }
    header {
      position: sticky;
      top: 0;
      z-index: 20;
      background: var(--bg);
      border-bottom: 1px solid var(--border);
      padding: 14px 16px 10px;
    }
    .header-top {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 10px;
    }
    h1 { font-size: 18px; font-weight: 700; }
    .count-badge {
      font-size: 12px;
      color: var(--muted);
      background: var(--surface);
      padding: 4px 10px;
      border-radius: 999px;
      border: 1px solid var(--border);
    }
    .controls {
      display: flex;
      gap: 8px;
      margin-bottom: 10px;
    }
    input[type="search"], select {
      background: var(--surface);
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 9px 12px;
      font-size: 14px;
      outline: none;
    }
    input[type="search"] { flex: 1; min-width: 0; }
    select { max-width: 145px; }
    .pills {
      display: flex;
      gap: 6px;
      overflow-x: auto;
      padding-bottom: 4px;
      scrollbar-width: none;
    }
    .pills::-webkit-scrollbar { display: none; }
    .pill {
      white-space: nowrap;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
      border-radius: 999px;
      padding: 6px 12px;
      font-size: 13px;
      cursor: pointer;
      transition: opacity 0.15s;
    }
    .pill.active {
      background: var(--accent);
      color: var(--accent-text);
      border-color: var(--accent);
      font-weight: 600;
    }
    main {
      max-width: 720px;
      margin: 0 auto;
      padding: 14px 16px;
      display: flex;
      flex-direction: column;
      gap: 12px;
    }
    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 14px;
      display: flex;
      flex-direction: column;
      gap: 8px;
    }
    .card-title {
      font-size: 16px;
      font-weight: 700;
      line-height: 1.3;
    }
    .meta {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
    }
    .tag {
      font-size: 12px;
      padding: 3px 9px;
      border-radius: 999px;
      background: rgba(59, 130, 246, 0.14);
      color: var(--text);
      border: 1px solid var(--border);
    }
    .tag.accent {
      background: var(--accent);
      color: var(--accent-text);
      border-color: transparent;
      font-weight: 600;
    }
    .reqs {
      padding-left: 16px;
      font-size: 13px;
      color: var(--text);
      opacity: 0.92;
      display: flex;
      flex-direction: column;
      gap: 3px;
    }
    .skills {
      display: flex;
      flex-wrap: wrap;
      gap: 5px;
    }
    .skill {
      font-size: 11px;
      padding: 2px 8px;
      border-radius: 6px;
      background: rgba(148, 163, 184, 0.14);
      color: var(--muted);
    }
    .card-footer {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-top: 4px;
      padding-top: 8px;
      border-top: 1px solid var(--border);
      gap: 8px;
    }
    .source {
      font-size: 12px;
      color: var(--muted);
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
    .btn-link {
      text-decoration: none;
      background: var(--accent);
      color: var(--accent-text);
      font-size: 13px;
      font-weight: 600;
      padding: 7px 12px;
      border-radius: 8px;
      white-space: nowrap;
    }
    .empty, .loading {
      text-align: center;
      color: var(--muted);
      padding: 36px 16px;
      font-size: 14px;
    }
    .load-more {
      width: 100%;
      padding: 11px;
      border-radius: 10px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
      font-size: 14px;
      font-weight: 600;
      cursor: pointer;
    }
  </style>
</head>
<body>
  <header>
    <div class="header-top">
      <h1>💼 Live Job Board</h1>
      <span class="count-badge" id="countBadge">Loading...</span>
    </div>
    <div class="controls">
      <input id="searchInput" type="search" placeholder="Search skills, title, keyword..." />
      <select id="expSelect">
        <option value="Any">All Levels</option>
        <option value="Entry / Junior">Entry / Junior</option>
        <option value="Mid-Level">Mid-Level</option>
        <option value="Senior">Senior</option>
      </select>
    </div>
    <div class="pills" id="deptPills"></div>
  </header>

  <main id="jobList">
    <div class="loading">Fetching latest jobs...</div>
  </main>

  <script>
    if (window.Telegram && window.Telegram.WebApp) {
      window.Telegram.WebApp.ready();
      window.Telegram.WebApp.expand();
    }

    let selectedDept = "All";
    let offset = 0;
    const limit = 20;
    let searchTimer = null;

    function esc(str) {
      return String(str || "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
    }

    async function loadDepartments() {
      const res = await fetch("/api/departments");
      const data = await res.json();
      const container = document.getElementById("deptPills");
      const items = [{ name: "All", emoji: "🔥", count: data.total }, ...data.departments];

      container.innerHTML = items.map(d => `
        <button class="pill ${d.name === selectedDept ? "active" : ""}" data-dept="${esc(d.name)}">
          ${esc(d.emoji)} ${esc(d.name)} (${d.count})
        </button>
      `).join("");

      container.querySelectorAll(".pill").forEach(btn => {
        btn.addEventListener("click", () => {
          selectedDept = btn.dataset.dept;
          container.querySelectorAll(".pill").forEach(p => p.classList.remove("active"));
          btn.classList.add("active");
          offset = 0;
          loadJobs(false);
        });
      });
    }

    async function loadJobs(append = false) {
      const q = document.getElementById("searchInput").value.trim();
      const exp = document.getElementById("expSelect").value;
      const params = new URLSearchParams({
        department: selectedDept,
        experience: exp,
        q,
        limit: String(limit),
        offset: String(offset),
      });

      const list = document.getElementById("jobList");
      if (!append) list.innerHTML = '<div class="loading">Loading jobs...</div>';

      const res = await fetch("/api/jobs?" + params.toString());
      const data = await res.json();
      document.getElementById("countBadge").textContent = `${data.total} job${data.total === 1 ? "" : "s"}`;

      if (!append) list.innerHTML = "";
      const oldBtn = document.getElementById("loadMoreBtn");
      if (oldBtn) oldBtn.remove();

      if (!data.jobs.length && !append) {
        list.innerHTML = '<div class="empty">No matching jobs found yet. Try another department or keyword!</div>';
        return;
      }

      const cardsHtml = data.jobs.map(job => {
        const expText = job.min_years !== null && job.min_years !== undefined
          ? `${job.experience_level} (${job.min_years}+ yrs)`
          : job.experience_level;
        const reqs = (job.requirements || []).slice(0, 4)
          .map(r => `<li>${esc(r)}</li>`).join("");
        const skills = (job.skills || []).slice(0, 6)
          .map(s => `<span class="skill">${esc(s)}</span>`).join("");

        return `
          <article class="card">
            <div class="card-title">${esc(job.title)}</div>
            <div class="meta">
              <span class="tag accent">${esc(job.emoji || "📌")} ${esc(job.department)}</span>
              <span class="tag">🎯 ${esc(expText)}</span>
              ${job.location ? `<span class="tag">📍 ${esc(job.location)}</span>` : ""}
              ${job.deadline ? `<span class="tag">⏰ ${esc(job.deadline)}</span>` : ""}
            </div>
            ${reqs ? `<ul class="reqs">${reqs}</ul>` : ""}
            ${skills ? `<div class="skills">${skills}</div>` : ""}
            <div class="card-footer">
              <span class="source">📢 ${esc(job.channel_label || "@" + job.channel_username)}</span>
              <a class="btn-link" href="${esc(job.post_url)}" target="_blank" rel="noopener">View Post ↗</a>
            </div>
          </article>
        `;
      }).join("");

      list.insertAdjacentHTML("beforeend", cardsHtml);

      if (offset + data.jobs.length < data.total) {
        list.insertAdjacentHTML("beforeend", '<button id="loadMoreBtn" class="load-more">Load More Jobs</button>');
        document.getElementById("loadMoreBtn").addEventListener("click", () => {
          offset += limit;
          loadJobs(true);
        });
      }
    }

    document.getElementById("searchInput").addEventListener("input", () => {
      clearTimeout(searchTimer);
      searchTimer = setTimeout(() => { offset = 0; loadJobs(false); }, 250);
    });
    document.getElementById("expSelect").addEventListener("change", () => {
      offset = 0;
      loadJobs(false);
    });

    loadDepartments().then(() => loadJobs(false));
  </script>
</body>
</html>
"""


def create_web_app(
    db: Database,
    departments: list[DepartmentConfig],
    fallback: DepartmentConfig,
) -> web.Application:
    all_depts = departments + [fallback]
    emoji_map = {d.name: d.emoji for d in all_depts}

    async def handle_health(_: web.Request) -> web.Response:
        return web.Response(text="OK")

    async def handle_board(_: web.Request) -> web.Response:
        return web.Response(text=HTML_JOB_BOARD, content_type="text/html")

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

    async def handle_api_jobs(request: web.Request) -> web.Response:
        dept = request.query.get("department", "All").strip()
        exp = request.query.get("experience", "Any").strip()
        q = request.query.get("q", "").strip()
        try:
            limit = min(50, max(1, int(request.query.get("limit", "20"))))
            offset = max(0, int(request.query.get("offset", "0")))
        except ValueError:
            limit, offset = 20, 0

        jobs, total = await db.list_jobs(
            department=None if dept in {"", "All"} else dept,
            experience_level=None if exp in {"", "Any"} else exp,
            query=q or None,
            limit=limit,
            offset=offset,
        )
        return web.json_response(
            {
                "total": total,
                "jobs": [
                    {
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
                        "posted_at": j.posted_at,
                    }
                    for j in jobs
                ],
            }
        )

    app = web.Application()
    app.router.add_get("/", handle_board)
    app.router.add_get("/app", handle_board)
    app.router.add_get("/health", handle_health)
    app.router.add_get("/api/departments", handle_api_departments)
    app.router.add_get("/api/jobs", handle_api_jobs)
    return app


async def start_web_server(
    db: Database,
    departments: list[DepartmentConfig],
    fallback: DepartmentConfig,
    port: Optional[int] = None,
) -> web.AppRunner:
    app = create_web_app(db, departments, fallback)
    runner = web.AppRunner(app)
    await runner.setup()
    bind_port = port or int(os.getenv("PORT", "10000"))
    site = web.TCPSite(runner, "0.0.0.0", bind_port)
    await site.start()
    logger.info("Web Job Board & healthcheck server listening on 0.0.0.0:%s", bind_port)
    return runner
