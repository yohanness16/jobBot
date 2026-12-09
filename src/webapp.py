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
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover" />
  <title>Live Job Board</title>
  <script src="https://telegram.org/js/telegram-web-app.js"></script>
  <style>
    :root {
      --bg: var(--tg-theme-bg-color, #0b1120);
      --surface: var(--tg-theme-secondary-bg-color, #131c31);
      --surface-hover: #19243d;
      --surface-elevated: #1b2742;
      --text: var(--tg-theme-text-color, #f1f5f9);
      --text-secondary: #cbd5e1;
      --muted: var(--tg-theme-hint-color, #94a3b8);
      --accent: var(--tg-theme-button-color, #2563eb);
      --accent-soft: rgba(37, 99, 235, 0.14);
      --accent-text: var(--tg-theme-button-text-color, #ffffff);
      --border: rgba(148, 163, 184, 0.16);
      --border-strong: rgba(148, 163, 184, 0.28);
      --success: #10b981;
      --shadow-sm: 0 1px 2px rgba(2, 6, 23, 0.25);
      --shadow-md: 0 8px 24px rgba(2, 6, 23, 0.35);
      --ease-out: cubic-bezier(0.23, 1, 0.32, 1);
      --radius-lg: 16px;
      --radius-md: 12px;
      --radius-sm: 8px;
    }

    html[data-theme="light"] {
      --bg: #f8fafc;
      --surface: #ffffff;
      --surface-hover: #f1f5f9;
      --surface-elevated: #ffffff;
      --text: #0f172a;
      --text-secondary: #334155;
      --muted: #64748b;
      --accent: #2563eb;
      --accent-soft: rgba(37, 99, 235, 0.1);
      --accent-text: #ffffff;
      --border: rgba(15, 23, 42, 0.09);
      --border-strong: rgba(15, 23, 42, 0.18);
      --shadow-sm: 0 1px 3px rgba(15, 23, 42, 0.06);
      --shadow-md: 0 12px 32px rgba(15, 23, 42, 0.1);
    }

    * { box-sizing: border-box; margin: 0; padding: 0; }

    body {
      font-family: "Plus Jakarta Sans", "SF Pro Text", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
      min-height: 100dvh;
      padding-bottom: calc(56px + env(safe-area-inset-bottom, 0px));
      -webkit-font-smoothing: antialiased;
      -moz-osx-font-smoothing: grayscale;
    }

    button, input, select {
      font: inherit;
      color: inherit;
    }

    /* Sticky Glass Header */
    header {
      position: sticky;
      top: 0;
      z-index: 30;
      background: color-mix(in srgb, var(--bg) 86%, transparent);
      backdrop-filter: blur(14px);
      -webkit-backdrop-filter: blur(14px);
      border-bottom: 1px solid var(--border);
    }

    .header-inner {
      max-width: 820px;
      margin: 0 auto;
      padding: 14px 16px 12px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }

    .header-top {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
    }

    .brand {
      display: flex;
      align-items: center;
      gap: 10px;
      min-width: 0;
    }

    .brand-mark {
      width: 34px;
      height: 34px;
      border-radius: 10px;
      background: var(--accent-soft);
      border: 1px solid color-mix(in srgb, var(--accent) 30%, transparent);
      color: var(--accent);
      display: grid;
      place-items: center;
      flex-shrink: 0;
    }

    .brand-text h1 {
      font-size: 17px;
      font-weight: 700;
      letter-spacing: -0.02em;
      line-height: 1.2;
    }

    .brand-sub {
      display: flex;
      align-items: center;
      gap: 6px;
      font-size: 12px;
      color: var(--muted);
    }

    .live-dot {
      width: 7px;
      height: 7px;
      border-radius: 999px;
      background: var(--success);
      box-shadow: 0 0 0 3px rgba(16, 185, 129, 0.18);
      flex-shrink: 0;
    }

    .header-actions {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-shrink: 0;
    }

    .count-badge {
      font-size: 12px;
      font-weight: 600;
      font-variant-numeric: tabular-nums;
      color: var(--text-secondary);
      background: var(--surface);
      padding: 5px 11px;
      border-radius: 999px;
      border: 1px solid var(--border);
    }

    .icon-btn {
      width: 34px;
      height: 34px;
      border-radius: 10px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text-secondary);
      display: grid;
      place-items: center;
      cursor: pointer;
      transition: transform 160ms var(--ease-out), background-color 160ms ease, border-color 160ms ease;
    }

    .icon-btn:active { transform: scale(0.94); }
    @media (hover: hover) {
      .icon-btn:hover { background: var(--surface-hover); border-color: var(--border-strong); }
    }

    /* Search & Experience Controls */
    .search-row {
      display: flex;
      gap: 8px;
      align-items: center;
    }

    .search-wrap {
      position: relative;
      flex: 1;
      min-width: 0;
      display: flex;
      align-items: center;
    }

    .search-icon {
      position: absolute;
      left: 12px;
      color: var(--muted);
      pointer-events: none;
      display: flex;
    }

    .search-input {
      width: 100%;
      background: var(--surface);
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: var(--radius-md);
      padding: 10px 64px 10px 38px;
      font-size: 14px;
      outline: none;
      transition: border-color 180ms ease, box-shadow 180ms ease;
    }

    .search-input::placeholder { color: var(--muted); }
    .search-input:focus {
      border-color: var(--accent);
      box-shadow: 0 0 0 3px var(--accent-soft);
    }

    .search-kbd {
      position: absolute;
      right: 10px;
      font-size: 11px;
      font-weight: 600;
      color: var(--muted);
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 6px;
      padding: 2px 6px;
      pointer-events: none;
    }

    .clear-search-btn {
      position: absolute;
      right: 8px;
      width: 24px;
      height: 24px;
      border-radius: 999px;
      border: none;
      background: var(--surface-elevated);
      color: var(--muted);
      display: none;
      place-items: center;
      cursor: pointer;
    }
    .clear-search-btn.visible { display: grid; }
    .clear-search-btn.visible + .search-kbd { display: none; }

    /* Experience Segmented Chips */
    .exp-row {
      display: flex;
      align-items: center;
      gap: 6px;
      overflow-x: auto;
      scrollbar-width: none;
    }
    .exp-row::-webkit-scrollbar { display: none; }

    .exp-chip {
      white-space: nowrap;
      border: 1px solid var(--border);
      background: transparent;
      color: var(--muted);
      border-radius: 9px;
      padding: 5px 11px;
      font-size: 12.5px;
      font-weight: 500;
      cursor: pointer;
      transition: transform 140ms var(--ease-out), background-color 160ms ease, color 160ms ease, border-color 160ms ease;
    }
    .exp-chip:active { transform: scale(0.96); }
    .exp-chip.active {
      background: var(--surface-elevated);
      color: var(--text);
      border-color: var(--border-strong);
      font-weight: 600;
    }

    /* Department Pills */
    .pills-wrap {
      position: relative;
    }

    .pills {
      display: flex;
      gap: 7px;
      overflow-x: auto;
      padding: 2px 2px 4px;
      scrollbar-width: none;
      scroll-behavior: smooth;
    }
    .pills::-webkit-scrollbar { display: none; }

    .pill {
      white-space: nowrap;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text-secondary);
      border-radius: 999px;
      padding: 6px 12px;
      font-size: 12.5px;
      font-weight: 500;
      display: inline-flex;
      align-items: center;
      gap: 5px;
      cursor: pointer;
      transition: transform 140ms var(--ease-out), background-color 160ms ease, border-color 160ms ease, color 160ms ease;
    }
    .pill:active { transform: scale(0.96); }
    @media (hover: hover) {
      .pill:not(.active):hover { background: var(--surface-hover); border-color: var(--border-strong); }
    }
    .pill.active {
      background: var(--accent);
      color: var(--accent-text);
      border-color: var(--accent);
      font-weight: 600;
    }
    .pill-count {
      font-size: 11px;
      font-variant-numeric: tabular-nums;
      opacity: 0.78;
    }

    /* Main Content */
    .container {
      max-width: 820px;
      margin: 0 auto;
      padding: 14px 16px 24px;
    }

    .filter-summary {
      display: none;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      margin-bottom: 12px;
      padding: 8px 12px;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius-sm);
      font-size: 12.5px;
      color: var(--muted);
    }
    .filter-summary.visible { display: flex; }

    .reset-link {
      background: none;
      border: none;
      color: var(--accent);
      font-weight: 600;
      font-size: 12.5px;
      cursor: pointer;
      white-space: nowrap;
    }

    main {
      display: flex;
      flex-direction: column;
      gap: 12px;
    }

    /* Job Card */
    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius-lg);
      padding: 16px;
      display: flex;
      flex-direction: column;
      gap: 10px;
      box-shadow: var(--shadow-sm);
      cursor: pointer;
      transition: transform 180ms var(--ease-out), border-color 180ms ease, box-shadow 180ms ease, background-color 180ms ease;
    }

    @media (hover: hover) {
      .card:hover {
        border-color: var(--border-strong);
        box-shadow: var(--shadow-md);
        transform: translateY(-1px);
      }
    }
    .card:active {
      transform: scale(0.992);
    }

    .card-top {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
    }

    .dept-badge {
      display: inline-flex;
      align-items: center;
      gap: 5px;
      font-size: 12px;
      font-weight: 600;
      padding: 3px 10px;
      border-radius: 999px;
      background: var(--accent-soft);
      color: var(--accent);
      border: 1px solid color-mix(in srgb, var(--accent) 24%, transparent);
    }

    .posted-time {
      font-size: 12px;
      color: var(--muted);
      font-variant-numeric: tabular-nums;
      white-space: nowrap;
    }

    .card-title {
      font-size: 16.5px;
      font-weight: 700;
      letter-spacing: -0.015em;
      line-height: 1.35;
      color: var(--text);
    }

    .meta {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
    }

    .tag {
      display: inline-flex;
      align-items: center;
      gap: 4px;
      font-size: 12px;
      padding: 3px 9px;
      border-radius: 999px;
      background: color-mix(in srgb, var(--bg) 60%, var(--surface));
      color: var(--text-secondary);
      border: 1px solid var(--border);
    }

    .reqs {
      padding-left: 16px;
      font-size: 13.5px;
      color: var(--text-secondary);
      display: flex;
      flex-direction: column;
      gap: 4px;
    }
    .reqs li::marker { color: var(--muted); }

    .skills {
      display: flex;
      flex-wrap: wrap;
      gap: 5px;
    }

    .skill {
      font-size: 11.5px;
      font-weight: 500;
      padding: 3px 8px;
      border-radius: 6px;
      background: color-mix(in srgb, var(--muted) 12%, transparent);
      color: var(--text-secondary);
    }

    .card-footer {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-top: 2px;
      padding-top: 10px;
      border-top: 1px solid var(--border);
      gap: 10px;
    }

    .source {
      font-size: 12px;
      color: var(--muted);
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    .card-actions {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-shrink: 0;
    }

    .btn-ghost {
      border: 1px solid var(--border);
      background: transparent;
      color: var(--text-secondary);
      font-size: 12.5px;
      font-weight: 600;
      padding: 6px 11px;
      border-radius: var(--radius-sm);
      cursor: pointer;
      transition: transform 140ms var(--ease-out), background-color 140ms ease;
    }
    .btn-ghost:active { transform: scale(0.96); }

    .btn-link {
      text-decoration: none;
      background: var(--accent);
      color: var(--accent-text);
      font-size: 12.5px;
      font-weight: 600;
      padding: 7px 13px;
      border-radius: var(--radius-sm);
      white-space: nowrap;
      display: inline-flex;
      align-items: center;
      gap: 5px;
      transition: transform 140ms var(--ease-out), opacity 140ms ease;
    }
    .btn-link:active { transform: scale(0.96); }
    @media (hover: hover) {
      .btn-link:hover { opacity: 0.92; }
    }

    /* Skeleton Loader */
    .skeleton {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius-lg);
      padding: 16px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .skel-line {
      height: 12px;
      border-radius: 6px;
      background: linear-gradient(90deg, var(--surface-elevated) 25%, color-mix(in srgb, var(--muted) 18%, var(--surface-elevated)) 50%, var(--surface-elevated) 75%);
      background-size: 200% 100%;
      animation: shimmer 1.4s infinite linear;
    }
    @keyframes shimmer {
      0% { background-position: 200% 0; }
      100% { background-position: -200% 0; }
    }

    /* Empty & Error States */
    .state-box {
      text-align: center;
      padding: 44px 20px;
      background: var(--surface);
      border: 1px dashed var(--border-strong);
      border-radius: var(--radius-lg);
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 10px;
    }
    .state-box h3 { font-size: 16px; font-weight: 700; }
    .state-box p { font-size: 13.5px; color: var(--muted); max-width: 340px; }

    .btn-primary {
      background: var(--accent);
      color: var(--accent-text);
      border: none;
      border-radius: var(--radius-sm);
      padding: 9px 16px;
      font-size: 13.5px;
      font-weight: 600;
      cursor: pointer;
      transition: transform 140ms var(--ease-out);
    }
    .btn-primary:active { transform: scale(0.96); }

    /* Pagination */
    .pagination-wrap {
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 8px;
      margin-top: 6px;
    }
    .showing-text {
      font-size: 12px;
      color: var(--muted);
      font-variant-numeric: tabular-nums;
    }
    .load-more {
      width: 100%;
      padding: 12px;
      border-radius: var(--radius-md);
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
      font-size: 14px;
      font-weight: 600;
      cursor: pointer;
      transition: transform 140ms var(--ease-out), background-color 160ms ease, border-color 160ms ease;
    }
    .load-more:active { transform: scale(0.985); }
    .load-more:disabled { opacity: 0.6; cursor: not-allowed; }
    @media (hover: hover) {
      .load-more:not(:disabled):hover { background: var(--surface-hover); border-color: var(--border-strong); }
    }

    /* Job Detail Modal / Bottom Sheet */
    .modal-backdrop {
      position: fixed;
      inset: 0;
      z-index: 50;
      background: rgba(2, 6, 23, 0.65);
      backdrop-filter: blur(4px);
      display: flex;
      align-items: flex-end;
      justify-content: center;
      opacity: 0;
      pointer-events: none;
      transition: opacity 200ms var(--ease-out);
    }
    .modal-backdrop.open {
      opacity: 1;
      pointer-events: auto;
    }
    @media (min-width: 640px) {
      .modal-backdrop { align-items: center; padding: 20px; }
    }

    .modal-sheet {
      width: 100%;
      max-width: 640px;
      max-height: 86dvh;
      background: var(--surface);
      border: 1px solid var(--border-strong);
      border-radius: 20px 20px 0 0;
      box-shadow: var(--shadow-md);
      display: flex;
      flex-direction: column;
      overflow: hidden;
      transform: translateY(20px) scale(0.98);
      transition: transform 240ms var(--ease-out);
    }
    @media (min-width: 640px) {
      .modal-sheet { border-radius: 18px; }
    }
    .modal-backdrop.open .modal-sheet {
      transform: translateY(0) scale(1);
    }

    .modal-header {
      padding: 16px 18px;
      border-bottom: 1px solid var(--border);
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 12px;
    }

    .modal-body {
      padding: 16px 18px;
      overflow-y: auto;
      display: flex;
      flex-direction: column;
      gap: 14px;
    }

    .raw-box {
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: var(--radius-md);
      padding: 12px 14px;
      font-size: 13.5px;
      color: var(--text-secondary);
      white-space: pre-wrap;
      word-break: break-word;
      line-height: 1.55;
    }

    .modal-footer {
      padding: 12px 18px calc(12px + env(safe-area-inset-bottom, 0px));
      border-top: 1px solid var(--border);
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      background: var(--surface);
    }

    /* Back to top */
    .top-btn {
      position: fixed;
      right: 16px;
      bottom: calc(20px + env(safe-area-inset-bottom, 0px));
      z-index: 40;
      width: 40px;
      height: 40px;
      border-radius: 999px;
      border: 1px solid var(--border-strong);
      background: var(--surface-elevated);
      color: var(--text);
      box-shadow: var(--shadow-md);
      display: grid;
      place-items: center;
      cursor: pointer;
      opacity: 0;
      transform: translateY(10px);
      pointer-events: none;
      transition: opacity 180ms ease, transform 180ms var(--ease-out);
    }
    .top-btn.visible {
      opacity: 1;
      transform: translateY(0);
      pointer-events: auto;
    }
    .top-btn:active { transform: scale(0.92); }
  </style>
</head>
<body>
  <header>
    <div class="header-inner">
      <div class="header-top">
        <div class="brand">
          <div class="brand-mark" aria-hidden="true">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <rect x="2" y="7" width="20" height="14" rx="2" ry="2"></rect>
              <path d="M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16"></path>
            </svg>
          </div>
          <div class="brand-text">
            <h1>Live Job Board</h1>
            <div class="brand-sub">
              <span class="live-dot"></span>
              <span>Synced from Telegram channels</span>
            </div>
          </div>
        </div>
        <div class="header-actions">
          <span class="count-badge" id="countBadge">Loading...</span>
          <button class="icon-btn" id="themeToggle" type="button" title="Toggle light/dark theme" aria-label="Toggle theme">
            <svg id="themeIcon" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <circle cx="12" cy="12" r="5"></circle>
              <line x1="12" y1="1" x2="12" y2="3"></line>
              <line x1="12" y1="21" x2="12" y2="23"></line>
              <line x1="4.22" y1="4.22" x2="5.64" y2="5.64"></line>
              <line x1="18.36" y1="18.36" x2="19.78" y2="19.78"></line>
              <line x1="1" y1="12" x2="3" y2="12"></line>
              <line x1="21" y1="12" x2="23" y2="12"></line>
              <line x1="4.22" y1="19.78" x2="5.64" y2="18.36"></line>
              <line x1="18.36" y1="5.64" x2="19.78" y2="4.22"></line>
            </svg>
          </button>
        </div>
      </div>

      <div class="search-row">
        <div class="search-wrap">
          <span class="search-icon" aria-hidden="true">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <circle cx="11" cy="11" r="8"></circle>
              <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
            </svg>
          </span>
          <input id="searchInput" class="search-input" type="search" placeholder="Search job title, skill, company, or channel..." autocomplete="off" />
          <button id="clearSearchBtn" class="clear-search-btn" type="button" aria-label="Clear search">
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round">
              <line x1="18" y1="6" x2="6" y2="18"></line>
              <line x1="6" y1="6" x2="18" y2="18"></line>
            </svg>
          </button>
          <span class="search-kbd">/</span>
        </div>
      </div>

      <div class="exp-row" id="expChips" role="group" aria-label="Experience level filter">
        <button class="exp-chip active" data-exp="Any" type="button">All Levels</button>
        <button class="exp-chip" data-exp="Entry" type="button">Entry</button>
        <button class="exp-chip" data-exp="Junior" type="button">Junior</button>
        <button class="exp-chip" data-exp="Mid-Level" type="button">Mid-Level</button>
        <button class="exp-chip" data-exp="Senior" type="button">Senior</button>
      </div>

      <div class="pills-wrap">
        <div class="pills" id="deptPills" role="tablist" aria-label="Department filter"></div>
      </div>
    </div>
  </header>

  <div class="container">
    <div class="filter-summary" id="filterSummary">
      <span id="filterSummaryText"></span>
      <button class="reset-link" id="resetFiltersBtn" type="button">Clear all</button>
    </div>

    <main id="jobList"></main>
  </div>

  <!-- Job Detail Modal / Bottom Sheet -->
  <div class="modal-backdrop" id="jobModal" role="dialog" aria-modal="true" aria-labelledby="modalTitle">
    <div class="modal-sheet">
      <div class="modal-header">
        <div>
          <div id="modalDept" class="dept-badge" style="margin-bottom: 8px;"></div>
          <h2 id="modalTitle" style="font-size: 18px; font-weight: 700; line-height: 1.3;"></h2>
        </div>
        <button class="icon-btn" id="modalCloseBtn" type="button" aria-label="Close details">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round">
            <line x1="18" y1="6" x2="6" y2="18"></line>
            <line x1="6" y1="6" x2="18" y2="18"></line>
          </svg>
        </button>
      </div>
      <div class="modal-body" id="modalBody"></div>
      <div class="modal-footer">
        <span class="source" id="modalSource"></span>
        <a class="btn-link" id="modalPostLink" href="#" target="_blank" rel="noopener noreferrer">Open Original Post ↗</a>
      </div>
    </div>
  </div>

  <button class="top-btn" id="backToTop" type="button" aria-label="Back to top" title="Back to top">
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
      <polyline points="18 15 12 9 6 15"></polyline>
    </svg>
  </button>

  <script>
    const tg = window.Telegram && window.Telegram.WebApp;
    if (tg) {
      tg.ready();
      tg.expand();
      if (tg.colorScheme === "light") {
        document.documentElement.setAttribute("data-theme", "light");
      }
    } else {
      const savedTheme = localStorage.getItem("job_board_theme");
      if (savedTheme) {
        document.documentElement.setAttribute("data-theme", savedTheme);
      } else if (window.matchMedia && window.matchMedia("(prefers-color-scheme: light)").matches) {
        document.documentElement.setAttribute("data-theme", "light");
      }
    }

    let selectedDept = "All";
    let selectedExp = "Any";
    let offset = 0;
    const limit = 20;
    let searchTimer = null;
    let loadedJobs = [];

    const searchInput = document.getElementById("searchInput");
    const clearSearchBtn = document.getElementById("clearSearchBtn");
    const filterSummary = document.getElementById("filterSummary");
    const filterSummaryText = document.getElementById("filterSummaryText");
    const jobList = document.getElementById("jobList");
    const jobModal = document.getElementById("jobModal");

    function esc(str) {
      return String(str || "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
    }

    function formatRelativeTime(iso) {
      if (!iso) return "";
      const date = new Date(iso);
      if (isNaN(date.getTime())) return "";
      const diffSec = Math.floor((Date.now() - date.getTime()) / 1000);
      if (diffSec < 60) return "Just now";
      const diffMin = Math.floor(diffSec / 60);
      if (diffMin < 60) return `${diffMin}m ago`;
      const diffHr = Math.floor(diffMin / 60);
      if (diffHr < 24) return `${diffHr}h ago`;
      const diffDay = Math.floor(diffHr / 24);
      if (diffDay < 7) return `${diffDay}d ago`;
      return date.toLocaleDateString(undefined, { month: "short", day: "numeric" });
    }

    function renderSkeletons(count = 4) {
      return Array.from({ length: count }).map(() => `
        <div class="skeleton">
          <div class="skel-line" style="width: 32%; height: 18px; border-radius: 999px;"></div>
          <div class="skel-line" style="width: 78%; height: 18px;"></div>
          <div class="skel-line" style="width: 54%;"></div>
          <div class="skel-line" style="width: 90%;"></div>
        </div>
      `).join("");
    }

    function updateFilterSummary(total) {
      const q = searchInput.value.trim();
      const parts = [];
      if (selectedDept !== "All") parts.push(selectedDept);
      if (selectedExp !== "Any") parts.push(selectedExp);
      if (q) parts.push(`"${q}"`);

      if (parts.length > 0) {
        filterSummaryText.textContent = `${total} result${total === 1 ? "" : "s"} for ${parts.join(" · ")}`;
        filterSummary.classList.add("visible");
      } else {
        filterSummary.classList.remove("visible");
      }
    }

    function resetAllFilters() {
      selectedDept = "All";
      selectedExp = "Any";
      searchInput.value = "";
      clearSearchBtn.classList.remove("visible");
      document.querySelectorAll("#expChips .exp-chip").forEach(btn => {
        btn.classList.toggle("active", btn.dataset.exp === "Any");
      });
      document.querySelectorAll("#deptPills .pill").forEach(btn => {
        btn.classList.toggle("active", btn.dataset.dept === "All");
      });
      offset = 0;
      loadJobs(false);
    }

    function openJobModal(job) {
      document.getElementById("modalDept").textContent = `${job.emoji || "📌"} ${job.department}`;
      document.getElementById("modalTitle").textContent = job.title;
      document.getElementById("modalSource").textContent = `📢 ${job.channel_label || "@" + job.channel_username}`;
      document.getElementById("modalPostLink").href = job.post_url;

      const expText = job.min_years !== null && job.min_years !== undefined
        ? `${job.experience_level} (${job.min_years}+ yrs)`
        : job.experience_level;

      const reqs = (job.requirements || []).map(r => `<li>${esc(r)}</li>`).join("");
      const skills = (job.skills || []).map(s => `<span class="skill">${esc(s)}</span>`).join("");
      const posted = formatRelativeTime(job.posted_at);

      document.getElementById("modalBody").innerHTML = `
        <div class="meta">
          <span class="tag">🎯 ${esc(expText)}</span>
          ${job.location ? `<span class="tag">📍 ${esc(job.location)}</span>` : ""}
          ${job.deadline ? `<span class="tag">⏰ ${esc(job.deadline)}</span>` : ""}
          ${posted ? `<span class="tag">🕒 ${esc(posted)}</span>` : ""}
        </div>
        ${reqs ? `<div><div style="font-size:12px;font-weight:700;color:var(--muted);margin-bottom:6px;text-transform:uppercase;letter-spacing:0.04em;">Requirements</div><ul class="reqs">${reqs}</ul></div>` : ""}
        ${skills ? `<div><div style="font-size:12px;font-weight:700;color:var(--muted);margin-bottom:6px;text-transform:uppercase;letter-spacing:0.04em;">Skills</div><div class="skills">${skills}</div></div>` : ""}
        ${job.raw_text ? `<div><div style="font-size:12px;font-weight:700;color:var(--muted);margin-bottom:6px;text-transform:uppercase;letter-spacing:0.04em;">Full Post</div><div class="raw-box">${esc(job.raw_text)}</div></div>` : ""}
      `;
      jobModal.classList.add("open");
      document.body.style.overflow = "hidden";
    }

    function closeJobModal() {
      jobModal.classList.remove("open");
      document.body.style.overflow = "";
    }

    async function loadDepartments() {
      try {
        const res = await fetch("/api/departments");
        if (!res.ok) throw new Error("Failed");
        const data = await res.json();
        const container = document.getElementById("deptPills");
        const items = [{ name: "All", emoji: "🔥", count: data.total }, ...data.departments];

        container.innerHTML = items.map(d => `
          <button class="pill ${d.name === selectedDept ? "active" : ""}" data-dept="${esc(d.name)}" type="button">
            <span>${esc(d.emoji)} ${esc(d.name)}</span>
            <span class="pill-count">${d.count}</span>
          </button>
        `).join("");

        container.querySelectorAll(".pill").forEach(btn => {
          btn.addEventListener("click", () => {
            selectedDept = btn.dataset.dept;
            container.querySelectorAll(".pill").forEach(p => p.classList.remove("active"));
            btn.classList.add("active");
            btn.scrollIntoView({ behavior: "smooth", inline: "center", block: "nearest" });
            offset = 0;
            loadJobs(false);
          });
        });
      } catch (err) {
        console.error(err);
      }
    }

    async function loadJobs(append = false) {
      const q = searchInput.value.trim();
      const params = new URLSearchParams({
        department: selectedDept,
        experience: selectedExp,
        q,
        limit: String(limit),
        offset: String(offset),
      });

      if (!append) {
        loadedJobs = [];
        jobList.innerHTML = renderSkeletons(4);
      } else {
        const moreBtn = document.getElementById("loadMoreBtn");
        if (moreBtn) {
          moreBtn.disabled = true;
          moreBtn.textContent = "Loading...";
        }
      }

      try {
        const res = await fetch("/api/jobs?" + params.toString());
        if (!res.ok) throw new Error("API error");
        const data = await res.json();

        document.getElementById("countBadge").textContent = `${data.total} job${data.total === 1 ? "" : "s"}`;
        updateFilterSummary(data.total);

        if (!append) jobList.innerHTML = "";
        const oldPag = document.getElementById("paginationWrap");
        if (oldPag) oldPag.remove();

        if (!data.jobs.length && !append) {
          jobList.innerHTML = `
            <div class="state-box">
              <h3>No matching jobs found</h3>
              <p>Try clearing your filters or searching for a broader keyword.</p>
              <button class="btn-primary" id="emptyResetBtn" type="button">Reset Filters</button>
            </div>
          `;
          document.getElementById("emptyResetBtn").addEventListener("click", resetAllFilters);
          return;
        }

        const startIndex = loadedJobs.length;
        loadedJobs.push(...data.jobs);

        const cardsHtml = data.jobs.map((job, idx) => {
          const globalIdx = startIndex + idx;
          const expText = job.min_years !== null && job.min_years !== undefined
            ? `${job.experience_level} (${job.min_years}+ yrs)`
            : job.experience_level;
          const allReqs = job.requirements || [];
          const reqs = allReqs.slice(0, 3).map(r => `<li>${esc(r)}</li>`).join("");
          const extraReqs = allReqs.length > 3 ? `<li>+${allReqs.length - 3} more requirement${allReqs.length - 3 > 1 ? "s" : ""}...</li>` : "";
          const skills = (job.skills || []).slice(0, 6).map(s => `<span class="skill">${esc(s)}</span>`).join("");
          const posted = formatRelativeTime(job.posted_at);

          return `
            <article class="card" data-job-idx="${globalIdx}" tabindex="0">
              <div class="card-top">
                <span class="dept-badge">${esc(job.emoji || "📌")} ${esc(job.department)}</span>
                ${posted ? `<span class="posted-time">${esc(posted)}</span>` : ""}
              </div>
              <div class="card-title">${esc(job.title)}</div>
              <div class="meta">
                <span class="tag">🎯 ${esc(expText)}</span>
                ${job.location ? `<span class="tag">📍 ${esc(job.location)}</span>` : ""}
                ${job.deadline ? `<span class="tag">⏰ ${esc(job.deadline)}</span>` : ""}
              </div>
              ${reqs ? `<ul class="reqs">${reqs}${extraReqs}</ul>` : ""}
              ${skills ? `<div class="skills">${skills}</div>` : ""}
              <div class="card-footer">
                <span class="source">📢 ${esc(job.channel_label || "@" + job.channel_username)}</span>
                <div class="card-actions">
                  <button class="btn-ghost js-preview" data-job-idx="${globalIdx}" type="button">Details</button>
                  <a class="btn-link" href="${esc(job.post_url)}" target="_blank" rel="noopener noreferrer">View Post ↗</a>
                </div>
              </div>
            </article>
          `;
        }).join("");

        jobList.insertAdjacentHTML("beforeend", cardsHtml);

        const shown = loadedJobs.length;
        const hasMore = shown < data.total;
        jobList.insertAdjacentHTML("beforeend", `
          <div class="pagination-wrap" id="paginationWrap">
            <span class="showing-text">Showing ${shown} of ${data.total} jobs</span>
            ${hasMore ? '<button id="loadMoreBtn" class="load-more" type="button">Load More Jobs</button>' : ""}
          </div>
        `);

        if (hasMore) {
          document.getElementById("loadMoreBtn").addEventListener("click", () => {
            offset += limit;
            loadJobs(true);
          });
        }
      } catch (err) {
        if (!append) {
          jobList.innerHTML = `
            <div class="state-box">
              <h3>Could not load jobs</h3>
              <p>There was a connection issue while fetching vacancies.</p>
              <button class="btn-primary" id="retryBtn" type="button">Try Again</button>
            </div>
          `;
          document.getElementById("retryBtn").addEventListener("click", () => loadJobs(false));
        }
      }
    }

    // Card click -> open detail modal (ignore clicks on external link)
    jobList.addEventListener("click", (e) => {
      if (e.target.closest("a.btn-link")) return;
      const card = e.target.closest("[data-job-idx]");
      if (!card) return;
      const job = loadedJobs[Number(card.dataset.jobIdx)];
      if (job) openJobModal(job);
    });

    // Experience segmented chips
    document.getElementById("expChips").addEventListener("click", (e) => {
      const btn = e.target.closest(".exp-chip");
      if (!btn) return;
      selectedExp = btn.dataset.exp;
      document.querySelectorAll("#expChips .exp-chip").forEach(c => c.classList.remove("active"));
      btn.classList.add("active");
      offset = 0;
      loadJobs(false);
    });

    // Search input & clear button
    searchInput.addEventListener("input", () => {
      clearSearchBtn.classList.toggle("visible", searchInput.value.length > 0);
      clearTimeout(searchTimer);
      searchTimer = setTimeout(() => { offset = 0; loadJobs(false); }, 220);
    });

    clearSearchBtn.addEventListener("click", () => {
      searchInput.value = "";
      clearSearchBtn.classList.remove("visible");
      searchInput.focus();
      offset = 0;
      loadJobs(false);
    });

    document.getElementById("resetFiltersBtn").addEventListener("click", resetAllFilters);

    // Theme toggle
    document.getElementById("themeToggle").addEventListener("click", () => {
      const isLight = document.documentElement.getAttribute("data-theme") === "light";
      const next = isLight ? "dark" : "light";
      document.documentElement.setAttribute("data-theme", next);
      localStorage.setItem("job_board_theme", next);
    });

    // Modal controls
    document.getElementById("modalCloseBtn").addEventListener("click", closeJobModal);
    jobModal.addEventListener("click", (e) => {
      if (e.target === jobModal) closeJobModal();
    });

    // Keyboard shortcuts: "/" to search, "Escape" to close modal or clear search
    document.addEventListener("keydown", (e) => {
      if (e.key === "/" && document.activeElement !== searchInput && !jobModal.classList.contains("open")) {
        e.preventDefault();
        searchInput.focus();
      } else if (e.key === "Escape") {
        if (jobModal.classList.contains("open")) {
          closeJobModal();
        } else if (document.activeElement === searchInput && searchInput.value) {
          searchInput.value = "";
          clearSearchBtn.classList.remove("visible");
          offset = 0;
          loadJobs(false);
        }
      }
    });

    // Back to top button
    const backToTop = document.getElementById("backToTop");
    window.addEventListener("scroll", () => {
      backToTop.classList.toggle("visible", window.scrollY > 360);
    }, { passive: true });
    backToTop.addEventListener("click", () => {
      window.scrollTo({ top: 0, behavior: "smooth" });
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
                        "raw_text": j.raw_text,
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
