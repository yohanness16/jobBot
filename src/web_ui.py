from __future__ import annotations

HTML_JOB_BOARD = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
  <title>JobPulse — Ethiopian &amp; Remote Job Radar + ATS CV Studio</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Inter:wght@400;500;600;700&family=Noto+Sans+Ethiopic:wght@400;700&display=swap" rel="stylesheet" />
  <script src="https://telegram.org/js/telegram-web-app.js"></script>
  <style>
    :root {
      --k: #0a0a0a;
      --w: #f5f2ea;
      --l: #cf0;
      --muted: #b7b7b0;
      --line: #323232;
      --g: #181816;
      --g2: #242421;
      --rule: #c8c5bc;
      --card-light: #ffffff;
      --ink-muted-light: #57554e;
      --coral: #ff7a5c;
      --sky: #7cc4ff;
      --focus: #7297ff;
      --gutter: 5vw;
      --head: 74px;
      color-scheme: dark;
      font-family: 'Inter', 'Noto Sans Ethiopic', -apple-system, BlinkMacSystemFont, sans-serif;
      background: var(--k);
      color: var(--w);
      scroll-behavior: smooth;
      scroll-padding-top: calc(var(--head) + 12px);
      -webkit-font-smoothing: antialiased;
      letter-spacing: -0.015em;
    }

    * { box-sizing: border-box; }
    body, h1, h2, h3, h4, p, ul, ol { margin: 0; }
    body { overflow-x: clip; background: var(--k); color: var(--w); }
    a, button { color: inherit; text-decoration: none; -webkit-tap-highlight-color: transparent; }
    button, input, textarea, select { font: inherit; letter-spacing: inherit; color: inherit; }
    button { cursor: pointer; background: none; border: 0; padding: 0; }
    button:disabled { cursor: not-allowed; opacity: 0.55; }
    :focus-visible { outline: 3px solid var(--focus); outline-offset: 3px; }
    ::selection { background: var(--l); color: var(--k); }

    .mono, small, .label, .location, .pill-count, .meta-code {
      font-family: 'DM Mono', ui-monospace, SFMono-Regular, monospace;
      letter-spacing: 0;
    }
    .label {
      display: block;
      font-size: 0.86rem;
      line-height: 1.35;
      color: var(--muted);
      text-transform: uppercase;
    }
    .light .label { color: var(--ink-muted-light); }

    .bound {
      width: min(calc(100% - 2 * var(--gutter)), 1440px);
      margin: 0 auto;
      position: relative;
      z-index: 2;
    }
    .section { padding: clamp(56px, 6.5vw, 108px) 0; position: relative; }
    .light { background: var(--w); color: var(--k); color-scheme: light; }
    .lime-band { background: var(--l); color: var(--k); color-scheme: light; }

    h1, h2, h3 { font-weight: 700; letter-spacing: -0.042em; line-height: 0.99; }
    h2.display { font-size: clamp(2.4rem, 4.8vw, 4.8rem); }
    h2.display span { color: var(--l); }
    .light h2.display span { color: #1f3300; text-decoration: underline; text-decoration-color: var(--l); text-decoration-thickness: 4px; text-underline-offset: 6px; }

    /* Pills & Switches (SWCTOR primitives) */
    .pill {
      padding: 0 1.45em;
      height: 3.1em;
      border-radius: 999px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 0.65em;
      font-size: 0.95rem;
      font-weight: 600;
      letter-spacing: -0.02em;
      white-space: nowrap;
      transition: color 0.18s, background 0.18s, border-color 0.18s, transform 0.15s;
    }
    .pill:active { transform: scale(0.97); }
    .pill.outline { height: 2.7em; border: 1px solid #666660; background: #121210; color: var(--w); }
    .pill.outline:hover { background: var(--w); color: var(--k); border-color: var(--w); }
    .pill.lime { background: var(--l); color: var(--k); font-weight: 700; }
    .pill.lime:hover:not(:disabled) { background: var(--w); color: var(--k); }
    .pill.dark { background: var(--k); color: var(--w); font-weight: 700; }
    .pill.dark:hover:not(:disabled) { background: var(--w); color: var(--k); }
    .light .pill.dark:hover:not(:disabled) { background: var(--l); color: var(--k); }
    .textbtn {
      text-decoration: underline;
      text-underline-offset: 0.28em;
      text-decoration-thickness: 1.5px;
      font-weight: 600;
    }
    .textbtn:hover { color: var(--l); }

    input:not([type=range],[type=checkbox]), textarea, select {
      min-width: 0;
      width: 100%;
      border: 1px solid #484842;
      background: #141412;
      color: var(--w);
      border-radius: 10px;
      padding: 0.72em 0.9em;
      font-size: 0.94rem;
      transition: border-color 0.18s, box-shadow 0.18s;
    }
    input:focus, textarea:focus, select:focus {
      outline: none;
      border-color: var(--l);
      box-shadow: 0 0 0 3px rgba(204, 255, 0, 0.18);
    }
    .light input:not([type=range],[type=checkbox]), .light select {
      background: var(--card-light);
      color: var(--k);
      border-color: var(--rule);
    }
    .light input:focus, .light select:focus {
      border-color: var(--k);
      box-shadow: 0 0 0 3px rgba(10, 10, 10, 0.12);
    }
    textarea { resize: vertical; line-height: 1.5; }

    .switch { display: inline-flex; align-items: center; gap: 10px; min-height: 38px; cursor: pointer; font-size: 0.9rem; }
    .switch input { position: absolute; opacity: 0; width: 44px; height: 26px; }
    .switch span { width: 44px; height: 26px; border-radius: 13px; background: #4a4a44; flex: none; position: relative; transition: background 0.2s; }
    .switch span::after { content: ''; position: absolute; width: 20px; height: 20px; border-radius: 50%; background: var(--w); top: 3px; left: 3px; transition: transform 0.2s; }
    .switch input:checked + span { background: var(--l); }
    .switch input:checked + span::after { transform: translateX(18px); background: var(--k); }

    /* Sticky Header (.top) */
    .top {
      position: sticky;
      top: 0;
      z-index: 40;
      background: rgba(10, 10, 10, 0.92);
      backdrop-filter: blur(12px);
      -webkit-backdrop-filter: blur(12px);
      border-bottom: 1px solid var(--line);
    }
    .top .bound {
      height: var(--head);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
    }
    .brand {
      display: inline-flex;
      align-items: center;
      gap: 10px;
      font-weight: 700;
      font-size: 1.05rem;
      letter-spacing: -0.04em;
    }
    .brand-dot {
      width: 12px;
      height: 12px;
      border-radius: 3px;
      background: var(--l);
      display: inline-block;
    }
    nav, .utils { display: flex; align-items: center; }
    #nav {
      gap: clamp(18px, 2.4vw, 40px);
      position: absolute;
      left: 50%;
      transform: translateX(-50%);
    }
    #nav a {
      padding: 10px 0;
      font-size: 0.94rem;
      color: var(--muted);
      transition: color 0.18s;
      white-space: nowrap;
    }
    #nav a:hover, #nav a[aria-current="true"] { color: var(--l); }
    .utils { gap: 10px; }
    .hamb { display: none; }

    @media (max-width: 880px) {
      #nav {
        display: none;
        background: var(--k);
        left: calc(-1 * var(--gutter));
        right: calc(-1 * var(--gutter));
        transform: none;
        top: 100%;
        padding: 10px var(--gutter) 24px;
        border-bottom: 1px solid var(--line);
      }
      #nav.open { display: grid; gap: 0; }
      #nav a { font-size: 1.35rem; padding: 14px 0; border-top: 1px solid var(--line); color: var(--w); }
      .hamb {
        display: grid;
        place-content: center;
        gap: 6px;
        width: 42px;
        height: 42px;
      }
      .hamb span { width: 22px; height: 1.5px; background: var(--w); transition: transform 0.22s; }
      .hamb[aria-expanded=true] span:first-child { transform: translateY(3.75px) rotate(45deg); }
      .hamb[aria-expanded=true] span + span { transform: translateY(-3.75px) rotate(-45deg); }
    }

    /* Sector Rail (#sectors) */
    #sectors {
      position: fixed;
      right: 0;
      top: 50%;
      transform: translateY(-50%);
      z-index: 30;
      display: flex;
      flex-direction: column;
      color: var(--w);
    }
    #sectors:not([data-ink=lime]) { color: var(--k); }
    #sectors a {
      display: flex;
      align-items: center;
      justify-content: flex-end;
      height: 30px;
      padding-right: 16px;
      font: 400 0.8rem 'DM Mono', monospace;
    }
    #sectors i {
      font-style: normal;
      width: 22px;
      height: 22px;
      display: grid;
      place-items: center;
      border-radius: 50%;
      opacity: 0.62;
    }
    #sectors a[aria-current="true"] i { opacity: 1; background: var(--k); color: var(--l); }
    #sectors[data-ink=lime] a[aria-current="true"] i { background: var(--l); color: var(--k); }
    #sectors span {
      opacity: 0;
      background: var(--k);
      color: var(--w);
      padding: 4px 10px;
      border-radius: 6px;
      margin-right: 8px;
      font-family: 'Inter', sans-serif;
      font-size: 0.8rem;
      pointer-events: none;
      transition: opacity 0.15s;
      white-space: nowrap;
    }
    #sectors a:hover span, #sectors a:focus-visible span { opacity: 1; }
    @media (max-width: 1180px) { #sectors { display: none; } }

    /* Hero (.landing) */
    .landing {
      display: flex;
      flex-direction: column;
      min-height: calc(100svh - var(--head));
      position: relative;
      overflow-x: clip;
      border-bottom: 1px solid var(--line);
    }
    .hero {
      display: grid;
      grid-template-columns: 1.15fr 0.85fr;
      align-items: center;
      gap: 32px;
      flex: 1;
      padding: clamp(32px, 4.5vw, 72px) 0 24px;
    }
    .pitch h1 {
      font-size: clamp(2.5rem, 5.4vw, 5.8rem);
      margin-left: -0.04em;
    }
    .pitch h1 span { display: block; }
    .pitch h1 span:last-child { color: var(--l); }
    .pitch p {
      font-size: clamp(1.02rem, 1.3vw, 1.32rem);
      line-height: 1.5;
      max-width: 34em;
      color: #c4c4bd;
      margin-top: 1.25em;
    }
    .actions { display: flex; flex-wrap: wrap; align-items: center; gap: 18px; margin-top: 1.8rem; }
    .hero-visual {
      position: relative;
      height: clamp(240px, 38vw, 420px);
      border: 1px solid var(--line);
      border-radius: 18px;
      background: radial-gradient(circle at 50% 45%, #191c12 0%, #0d0d0b 75%);
      overflow: hidden;
    }
    #heroCanvas { width: 100%; height: 100%; display: block; }
    .hero-base {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      padding: 14px 0 26px;
      border-top: 1px solid #22221f;
    }
    .location {
      display: flex;
      align-items: center;
      gap: 12px;
      font-size: 0.84rem;
      color: var(--muted);
    }
    .live-dot {
      width: 8px;
      height: 8px;
      border-radius: 999px;
      background: var(--l);
      box-shadow: 0 0 0 4px rgba(204, 255, 0, 0.16);
    }
    .location time {
      padding-left: 12px;
      border-left: 1px solid var(--line);
      font-variant-numeric: tabular-nums;
      color: var(--w);
    }
    .sculpture-controls {
      display: flex;
      align-items: center;
      flex-wrap: wrap;
      gap: 10px;
    }
    .sculpture-controls input {
      width: 9.5em;
      height: 40px;
      border-radius: 999px;
      padding: 0 14px;
      color: var(--l);
      font-size: 0.86rem;
    }
    .shape-picker {
      display: inline-flex;
      border: 1px solid #41413d;
      border-radius: 999px;
      padding: 3px;
      gap: 3px;
      background: #121210;
    }
    .shape-picker button, #pauseCanvas {
      height: 34px;
      padding: 0 12px;
      border-radius: 999px;
      font-size: 0.8rem;
      font-family: 'DM Mono', monospace;
      color: #d2d2ca;
      transition: background 0.16s, color 0.16s;
    }
    .shape-picker button[aria-pressed=true] { background: var(--l); color: var(--k); font-weight: 700; }
    #pauseCanvas { border: 1px solid #41413d; background: #121210; }
    #pauseCanvas:hover, .shape-picker button:hover { background: #2a2a26; color: var(--w); }

    @media (max-width: 880px) {
      .hero { grid-template-columns: 1fr; padding-top: 28px; }
      .hero-visual { height: 220px; }
    }

    /* Job Board Section (Warm Paper .light) */
    .board-head {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: flex-end;
      gap: 18px;
      margin-bottom: 24px;
      padding-bottom: 18px;
      border-bottom: 1px solid var(--rule);
    }
    .board-controls {
      display: grid;
      gap: 14px;
      margin-bottom: 20px;
    }
    .search-row {
      display: grid;
      grid-template-columns: 1fr auto;
      gap: 10px;
      align-items: center;
    }
    .search-wrap { position: relative; }
    .search-wrap input { padding-left: 40px; padding-right: 44px; height: 46px; }
    .search-icon {
      position: absolute;
      left: 14px;
      top: 50%;
      transform: translateY(-50%);
      color: var(--ink-muted-light);
      pointer-events: none;
    }
    .clear-search {
      position: absolute;
      right: 10px;
      top: 50%;
      transform: translateY(-50%);
      width: 26px;
      height: 26px;
      border-radius: 50%;
      background: #e7e3d8;
      color: var(--k);
      display: none;
      place-items: center;
      font-weight: 700;
    }
    .clear-search.visible { display: grid; }

    .scope-tabs, .exp-row, .dept-pills {
      display: flex;
      flex-wrap: wrap;
      gap: 7px;
      align-items: center;
    }
    .dept-pills {
      flex-wrap: nowrap;
      overflow-x: auto;
      padding-bottom: 4px;
      scrollbar-width: none;
    }
    .dept-pills::-webkit-scrollbar { display: none; }

    .chip {
      white-space: nowrap;
      border: 1px solid var(--rule);
      background: var(--card-light);
      color: var(--k);
      border-radius: 999px;
      padding: 6px 13px;
      font-size: 0.84rem;
      font-weight: 500;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      transition: background 0.15s, color 0.15s, border-color 0.15s;
    }
    .chip:hover { border-color: var(--k); }
    .chip.active { background: var(--k); color: var(--l); border-color: var(--k); font-weight: 700; }
    .chip.scope.active { background: var(--l); color: var(--k); border-color: var(--k); }

    .filter-bar {
      display: none;
      justify-content: space-between;
      align-items: center;
      padding: 10px 14px;
      border: 1px solid var(--rule);
      border-radius: 10px;
      background: #ebe7dc;
      margin-bottom: 14px;
      font-size: 0.86rem;
    }
    .filter-bar.visible { display: flex; }

    .jobs-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(340px, 1fr));
      gap: 14px;
    }
    @media (max-width: 480px) { .jobs-grid { grid-template-columns: 1fr; } }

    .job-card {
      background: var(--card-light);
      border: 1px solid var(--rule);
      border-radius: 14px;
      padding: 18px;
      display: flex;
      flex-direction: column;
      gap: 11px;
      cursor: pointer;
      transition: transform 0.16s, border-color 0.16s, box-shadow 0.16s;
    }
    .job-card:hover {
      border-color: var(--k);
      transform: translateY(-2px);
      box-shadow: 0 10px 26px rgba(10, 10, 10, 0.08);
    }
    .card-top {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
    }
    .dept-tag {
      font-size: 0.78rem;
      font-weight: 700;
      padding: 4px 10px;
      border-radius: 999px;
      background: var(--k);
      color: var(--l);
    }
    .remote-pill {
      font-size: 0.74rem;
      font-weight: 700;
      padding: 3px 8px;
      border-radius: 999px;
      background: #e5f5b5;
      color: #1d2b00;
      border: 1px solid #a3c938;
    }
    .card-title { font-size: 1.12rem; font-weight: 700; letter-spacing: -0.025em; line-height: 1.3; }
    .card-meta { display: flex; flex-wrap: wrap; gap: 6px; }
    .meta-tag {
      font-size: 0.78rem;
      padding: 3px 9px;
      border-radius: 6px;
      background: #f2efe6;
      border: 1px solid #dedad0;
      color: #2f2e29;
    }
    .reqs {
      padding-left: 16px;
      font-size: 0.87rem;
      color: #3a3832;
      display: grid;
      gap: 4px;
    }
    .skills-row { display: flex; flex-wrap: wrap; gap: 5px; }
    .skill-tag {
      font-size: 0.75rem;
      font-family: 'DM Mono', monospace;
      padding: 2px 7px;
      border-radius: 5px;
      background: #ebe7dc;
      color: #222;
    }
    .card-foot {
      margin-top: auto;
      padding-top: 12px;
      border-top: 1px solid #e6e2d8;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }
    .source-label {
      font-size: 0.76rem;
      color: var(--ink-muted-light);
      max-width: 170px;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
    .card-btns { display: flex; gap: 6px; flex-wrap: wrap; }
    .btn-sm {
      font-size: 0.78rem;
      font-weight: 600;
      padding: 6px 10px;
      border-radius: 8px;
      border: 1px solid var(--rule);
      background: var(--w);
      color: var(--k);
    }
    .btn-sm:hover { border-color: var(--k); background: #e9e4d7; }
    .btn-sm.primary { background: var(--k); color: var(--l); border-color: var(--k); }
    .btn-sm.primary:hover { background: var(--l); color: var(--k); }

    .pagination-bar {
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 10px;
      margin-top: 24px;
    }

    /* ATS CV Studio (Obsidian dark section) */
    .cv-section { border-top: 1px solid var(--line); border-bottom: 1px solid var(--line); }
    .cv-layout {
      display: grid;
      grid-template-columns: 1.05fr 0.95fr;
      gap: 28px;
      align-items: start;
      margin-top: 28px;
    }
    @media (max-width: 1020px) { .cv-layout { grid-template-columns: 1fr; } }

    .cv-builder-card {
      background: var(--g);
      border: 1px solid var(--line);
      border-radius: 18px;
      padding: 22px;
      display: grid;
      gap: 18px;
    }
    .cv-steps-nav {
      display: flex;
      gap: 6px;
      overflow-x: auto;
      padding-bottom: 6px;
      scrollbar-width: none;
      border-bottom: 1px solid var(--line);
    }
    .cv-steps-nav::-webkit-scrollbar { display: none; }
    .step-tab {
      white-space: nowrap;
      padding: 7px 12px;
      border-radius: 999px;
      font-size: 0.82rem;
      font-weight: 600;
      border: 1px solid var(--line);
      color: var(--muted);
    }
    .step-tab[aria-selected="true"] {
      background: var(--l);
      color: var(--k);
      border-color: var(--l);
    }
    .step-panel { display: none; gap: 14px; }
    .step-panel.active { display: grid; }

    .tpl-grid {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 10px;
    }
    @media (max-width: 620px) { .tpl-grid { grid-template-columns: 1fr; } }
    .tpl-card {
      text-align: left;
      padding: 14px;
      border-radius: 12px;
      border: 1px solid var(--line);
      background: #121210;
      display: grid;
      gap: 6px;
      transition: border-color 0.16s, background 0.16s;
    }
    .tpl-card[aria-pressed="true"] {
      border-color: var(--l);
      background: #1d2110;
    }
    .tpl-card strong { font-size: 0.95rem; color: var(--w); }
    .tpl-card[aria-pressed="true"] strong { color: var(--l); }
    .tpl-card small { font-size: 0.78rem; line-height: 1.4; }

    .field-grid {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 12px;
    }
    @media (max-width: 560px) { .field-grid { grid-template-columns: 1fr; } }
    .field { display: grid; gap: 6px; }
    .field label { font-size: 0.82rem; color: var(--muted); font-weight: 600; }

    .repeater-item {
      border: 1px solid #3c3c37;
      border-radius: 12px;
      padding: 14px;
      background: #121210;
      display: grid;
      gap: 12px;
    }
    .repeater-head {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      padding-bottom: 8px;
      border-bottom: 1px solid #2b2b27;
    }
    .guide-badge {
      font-size: 0.75rem;
      color: var(--l);
      font-family: 'DM Mono', monospace;
    }
    .remove-btn {
      font-size: 0.78rem;
      color: var(--coral);
      font-weight: 600;
      padding: 4px 8px;
      border-radius: 6px;
      border: 1px solid rgba(255, 122, 92, 0.35);
    }
    .verb-chips { display: flex; flex-wrap: wrap; gap: 6px; }
    .verb-chip {
      font-size: 0.75rem;
      padding: 4px 9px;
      border-radius: 999px;
      border: 1px solid #44443e;
      color: var(--muted);
    }
    .verb-chip:hover { border-color: var(--l); color: var(--l); }

    .step-footer {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      padding-top: 8px;
      border-top: 1px solid var(--line);
    }

    /* Live Preview & ATS Meter */
    .cv-preview-wrap {
      display: grid;
      gap: 14px;
      position: sticky;
      top: calc(var(--head) + 18px);
    }
    .ats-panel {
      background: var(--g);
      border: 1px solid var(--line);
      border-radius: 16px;
      padding: 16px 18px;
      display: grid;
      gap: 10px;
    }
    .ats-head {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
    }
    .ats-score-num {
      font-family: 'DM Mono', monospace;
      font-size: 1.5rem;
      font-weight: 700;
      color: var(--l);
    }
    .ats-bar {
      height: 6px;
      border-radius: 999px;
      background: #2f2f2b;
      overflow: hidden;
    }
    .ats-bar > i { display: block; height: 100%; background: var(--l); width: 0%; transition: width 0.25s; }
    .ats-checks {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 6px;
      font-size: 0.78rem;
      color: #d0d0c8;
    }
    @media (max-width: 560px) { .ats-checks { grid-template-columns: 1fr; } }

    .paper-preview {
      background: #ffffff;
      color: #111111;
      border-radius: 12px;
      padding: 24px 26px;
      box-shadow: 0 18px 42px rgba(0, 0, 0, 0.45);
      font-size: 12px;
      line-height: 1.45;
      max-height: 640px;
      overflow-y: auto;
    }
    .paper-preview.tpl-executive_tech .pv-header {
      background: #0f0f0f;
      color: #f5f2ea;
      margin: -24px -26px 14px;
      padding: 18px 26px;
      border-bottom: 3px solid #cf0;
    }
    .paper-preview.tpl-modern_minimal { border-top: 6px solid #2461d8; }
    .pv-name { font-size: 20px; font-weight: 700; letter-spacing: -0.02em; }
    .pv-headline { font-size: 12.5px; font-weight: 600; color: #2461d8; margin-top: 2px; }
    .paper-preview.tpl-executive_tech .pv-headline { color: #cf0; }
    .paper-preview.tpl-ats_classic .pv-headline { color: #222; }
    .pv-contact { font-size: 10.5px; color: #555; margin-top: 4px; }
    .paper-preview.tpl-executive_tech .pv-contact { color: #c7c7be; }
    .pv-sec { margin-top: 12px; }
    .pv-sec h4 {
      font-size: 10.5px;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      border-bottom: 1px solid #d4d4d4;
      padding-bottom: 3px;
      margin-bottom: 6px;
      color: #111;
    }
    .paper-preview.tpl-modern_minimal .pv-sec h4 { color: #2461d8; border-color: #d6e1f7; }
    .paper-preview.tpl-executive_tech .pv-sec h4 { color: #466900; }
    .pv-row { display: flex; justify-content: space-between; gap: 10px; font-weight: 700; }
    .pv-sub { color: #555; font-style: italic; font-size: 11px; margin-bottom: 3px; }
    .pv-ul { margin: 2px 0 8px 16px; padding: 0; }
    .pv-ul li { margin-bottom: 2px; }

    /* Sources & FAQ (.light, swctor-faq-accordion style) */
    .faq-grid {
      display: grid;
      grid-template-columns: 36% 58%;
      justify-content: space-between;
      gap: 28px;
    }
    @media (max-width: 820px) { .faq-grid { grid-template-columns: 1fr; } }
    .sources-pills {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 18px;
    }
    .source-chip {
      font-size: 0.8rem;
      font-family: 'DM Mono', monospace;
      padding: 6px 10px;
      border-radius: 8px;
      border: 1px solid var(--rule);
      background: var(--card-light);
    }
    .faq details { border-top: 1px solid var(--rule); }
    .faq details:last-child { border-bottom: 1px solid var(--rule); }
    .faq summary {
      display: flex;
      justify-content: space-between;
      gap: 16px;
      cursor: pointer;
      list-style: none;
      font-size: clamp(1.08rem, 1.5vw, 1.45rem);
      font-weight: 600;
      letter-spacing: -0.03em;
      padding: 0.9em 0;
    }
    .faq summary::-webkit-details-marker { display: none; }
    .faq summary::after { content: '+'; font-weight: 400; }
    .faq [open] summary { font-weight: 700; }
    .faq [open] summary::after { content: '−'; }
    .faq details p { font-size: 0.98rem; line-height: 1.55; color: #36342e; padding-bottom: 1.2em; }

    /* Modal */
    .modal-backdrop {
      position: fixed;
      inset: 0;
      z-index: 60;
      background: rgba(10, 10, 10, 0.78);
      backdrop-filter: blur(5px);
      display: none;
      align-items: center;
      justify-content: center;
      padding: 18px;
    }
    .modal-backdrop.open { display: flex; }
    .modal-sheet {
      width: 100%;
      max-width: 680px;
      max-height: 86dvh;
      background: var(--w);
      color: var(--k);
      border-radius: 18px;
      border: 1px solid var(--k);
      display: flex;
      flex-direction: column;
      overflow: hidden;
    }
    .modal-head {
      padding: 18px 20px;
      border-bottom: 1px solid var(--rule);
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 12px;
    }
    .modal-body {
      padding: 18px 20px;
      overflow-y: auto;
      display: grid;
      gap: 14px;
    }
    .raw-box {
      background: #ebe7dc;
      border: 1px solid var(--rule);
      border-radius: 10px;
      padding: 12px 14px;
      white-space: pre-wrap;
      word-break: break-word;
      font-size: 0.88rem;
      line-height: 1.55;
    }
    .modal-foot {
      padding: 14px 20px;
      border-top: 1px solid var(--rule);
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
    }

    .tailor-banner {
      display: none;
      padding: 12px 14px;
      border-radius: 12px;
      background: rgba(204, 255, 0, 0.1);
      border: 1px solid var(--l);
      gap: 8px;
    }
    .tailor-banner.visible { display: grid; }

    .state-box {
      grid-column: 1 / -1;
      text-align: center;
      padding: 44px 20px;
      border: 1px dashed var(--rule);
      border-radius: 16px;
      background: var(--card-light);
      display: grid;
      gap: 10px;
      justify-items: center;
    }

    @media (prefers-reduced-motion: reduce) {
      :root { scroll-behavior: auto; }
      *, *::before, *::after { transition: none !important; animation: none !important; }
    }
  </style>
</head>
<body>
  <header class="top">
    <div class="bound">
      <a class="brand" href="#overview">
        <span class="brand-dot" aria-hidden="true"></span>
        <span>JOBPULSE</span>
      </a>
      <nav id="nav" aria-label="Primary navigation">
        <a href="#jobs" aria-current="true">Live Jobs</a>
        <a href="#jobs" data-jump-remote="1">Remote Feed</a>
        <a href="#cv-studio">ATS CV Studio</a>
        <a href="#sources">Sources &amp; FAQ</a>
      </nav>
      <div class="utils">
        <a class="pill outline" href="#cv-studio">Build ATS CV</a>
        <button class="hamb" id="hambBtn" type="button" aria-label="Toggle menu" aria-expanded="false">
          <span></span><span></span>
        </button>
      </div>
    </div>
  </header>

  <main>
    <!-- 1. OBSIDIAN HERO -->
    <section id="overview" class="landing" data-ink="lime">
      <div class="bound hero">
        <div class="pitch">
          <span class="label">ETHIOPIAN CHANNELS + GLOBAL REMOTE BOARDS</span>
          <h1 style="margin-top: 12px;">
            <span>CURATED VACANCIES.</span>
            <span>REAL APPLY LINKS.</span>
            <span>ATS-READY IN MINUTES.</span>
          </h1>
          <p>
            Verified local Telegram listings paired with capped, high-signal feeds from
            We Work Remotely, Djinni, Remotive, and Jobicy—plus deep link resolution and
            an interactive ATS CV PDF studio.
          </p>
          <div class="actions">
            <a class="pill lime" href="#jobs">Explore Live Jobs →</a>
            <a class="textbtn" href="#cv-studio">Open ATS CV Studio</a>
          </div>
        </div>

        <div class="hero-visual">
          <canvas id="heroCanvas" aria-hidden="true"></canvas>
        </div>
      </div>

      <div class="bound hero-base">
        <div class="location">
          <span class="live-dot" aria-hidden="true"></span>
          <span>ADDIS ABABA · REMOTE FEED</span>
          <time id="eatClock" datetime="">--:--:-- EAT</time>
          <span class="mono" id="heroCountBadge">Loading jobs...</span>
        </div>

        <div class="sculpture-controls">
          <input id="sayInput" type="text" maxlength="12" placeholder="Type skill..." aria-label="Morph particle word" />
          <div class="shape-picker" role="group" aria-label="Particle shape">
            <button type="button" data-shape="radar" aria-pressed="true">RADAR</button>
            <button type="button" data-shape="globe" aria-pressed="false">REMOTE</button>
            <button type="button" data-shape="cv" aria-pressed="false">CV</button>
          </div>
          <button id="pauseCanvas" type="button" aria-pressed="false">Pause</button>
        </div>
      </div>
    </section>

    <!-- 2. WARM-PAPER LIVE JOB BOARD -->
    <section id="jobs" class="section light" data-ink="black">
      <div class="bound">
        <div class="board-head">
          <div>
            <span class="label">02 / LIVE VACANCY INDEX</span>
            <h2 class="display" style="margin-top: 8px;">Filtered <span>Job Radar</span></h2>
          </div>
          <div class="mono" id="boardCountLabel" style="font-size: 0.9rem; font-weight: 700;">0 vacancies</div>
        </div>

        <div class="board-controls">
          <div class="search-row">
            <div class="search-wrap">
              <span class="search-icon" aria-hidden="true">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
              </span>
              <input id="searchInput" type="search" placeholder="Search title, skill, company, or press / ..." autocomplete="off" />
              <button id="clearSearchBtn" class="clear-search" type="button" aria-label="Clear search">×</button>
            </div>
            <button id="resetFiltersBtn" class="pill dark" type="button" style="height: 46px;">Reset</button>
          </div>

          <div class="scope-tabs" id="scopeTabs" role="group" aria-label="Job location scope">
            <button class="chip scope active" data-scope="all" type="button">All Vacancies</button>
            <button class="chip scope" data-scope="remote" type="button">🌍 Remote Only (WWR / Djinni / Remotive)</button>
            <button class="chip scope" data-scope="local" type="button">🇪🇹 Local Channels</button>
          </div>

          <div class="exp-row" id="expChips" role="group" aria-label="Experience level">
            <button class="chip active" data-exp="Any" type="button">All Levels</button>
            <button class="chip" data-exp="Entry" type="button">Entry</button>
            <button class="chip" data-exp="Junior" type="button">Junior</button>
            <button class="chip" data-exp="Mid-Level" type="button">Mid-Level</button>
            <button class="chip" data-exp="Senior" type="button">Senior</button>
          </div>

          <div class="dept-pills" id="deptPills" role="tablist" aria-label="Department filter"></div>
        </div>

        <div class="filter-bar" id="filterSummary">
          <span id="filterSummaryText"></span>
          <button id="clearSummaryBtn" type="button" style="font-weight: 700; text-decoration: underline;">Clear filters</button>
        </div>

        <div class="jobs-grid" id="jobList"></div>
        <div class="pagination-bar" id="paginationWrap"></div>
      </div>
    </section>

    <!-- 3. OBSIDIAN ATS CV STUDIO -->
    <section id="cv-studio" class="section cv-section" data-ink="lime">
      <div class="bound">
        <span class="label">03 / GUIDED RESUME &amp; PDF ENGINE</span>
        <h2 class="display" style="margin-top: 8px;">ATS <span>CV Studio</span></h2>
        <p style="margin-top: 12px; max-width: 44em; color: var(--muted); line-height: 1.55;">
          Build an ATS-parseable or modern executive CV step by step. Add multiple experiences and education
          entries with guided Start &amp; End dates, check target-job keyword alignment, and download a crisp PDF.
        </p>

        <div class="cv-layout">
          <div class="cv-builder-card">
            <div class="tailor-banner" id="tailorBanner">
              <div style="display:flex; justify-content:space-between; align-items:center; gap:8px;">
                <strong style="color:var(--l); font-size:0.9rem;">Tailoring CV for: <span id="tailorJobTitle"></span></strong>
                <button type="button" id="clearTailorBtn" style="font-size:0.78rem; color:var(--muted); text-decoration:underline;">Clear</button>
              </div>
              <div id="tailorKeywordsWrap" style="display:flex; flex-wrap:wrap; gap:6px;"></div>
            </div>

            <div class="cv-steps-nav" id="cvStepsNav" role="tablist">
              <button class="step-tab" type="button" data-step="0" aria-selected="true">1. Style &amp; Target</button>
              <button class="step-tab" type="button" data-step="1" aria-selected="false">2. Contact</button>
              <button class="step-tab" type="button" data-step="2" aria-selected="false">3. Summary</button>
              <button class="step-tab" type="button" data-step="3" aria-selected="false">4. Experience (+)</button>
              <button class="step-tab" type="button" data-step="4" aria-selected="false">5. Education (+)</button>
              <button class="step-tab" type="button" data-step="5" aria-selected="false">6. Skills &amp; Extras</button>
            </div>

            <!-- Step 0: Template & Target -->
            <div class="step-panel active" data-step-panel="0">
              <span class="label">Step 1 — Choose CV Layout Type</span>
              <div class="tpl-grid" id="tplGrid">
                <button class="tpl-card" type="button" data-tpl="ats_classic" aria-pressed="true">
                  <strong>ATS Classic</strong>
                  <small>Pure monochrome, strict single-column structure built for Workday, Greenhouse &amp; Lever.</small>
                </button>
                <button class="tpl-card" type="button" data-tpl="modern_minimal" aria-pressed="false">
                  <strong>Modern Minimal</strong>
                  <small>Editorial header rule with blue accents while keeping 100% linear ATS text order.</small>
                </button>
                <button class="tpl-card" type="button" data-tpl="executive_tech" aria-pressed="false">
                  <strong>Executive / Tech</strong>
                  <small>Obsidian banner with acid-lime accent and Core Competencies spotlight.</small>
                </button>
              </div>
              <div class="field">
                <label for="cvTargetRole">Target Role / Professional Headline</label>
                <input id="cvTargetRole" type="text" placeholder="e.g., Senior Backend Python Developer" />
              </div>
            </div>

            <!-- Step 1: Personal & Contact -->
            <div class="step-panel" data-step-panel="1">
              <span class="label">Step 2 — Personal &amp; Contact Information</span>
              <div class="field-grid">
                <div class="field">
                  <label for="cvFullName">Full Name *</label>
                  <input id="cvFullName" type="text" placeholder="e.g., Abebe Bikila" />
                </div>
                <div class="field">
                  <label for="cvEmail">Email Address *</label>
                  <input id="cvEmail" type="email" placeholder="abebe@example.com" />
                </div>
                <div class="field">
                  <label for="cvPhone">Phone Number *</label>
                  <input id="cvPhone" type="text" placeholder="+251 911 234 567" />
                </div>
                <div class="field">
                  <label for="cvLocation">Location</label>
                  <input id="cvLocation" type="text" placeholder="Addis Ababa, Ethiopia / Remote" />
                </div>
                <div class="field">
                  <label for="cvLinkedin">LinkedIn URL</label>
                  <input id="cvLinkedin" type="text" placeholder="linkedin.com/in/yourname" />
                </div>
                <div class="field">
                  <label for="cvWebsite">GitHub / Portfolio URL</label>
                  <input id="cvWebsite" type="text" placeholder="github.com/yourname" />
                </div>
              </div>
            </div>

            <!-- Step 2: Summary -->
            <div class="step-panel" data-step-panel="2">
              <span class="label">Step 3 — Professional Summary</span>
              <div class="field">
                <label for="cvSummary">2–4 sentences covering years of experience, core stack, and measurable impact</label>
                <textarea id="cvSummary" rows="4" placeholder="Backend Software Engineer with 4+ years of experience building scalable Python/Django APIs and distributed scrapers..."></textarea>
              </div>
              <div class="verb-chips">
                <button class="verb-chip js-summary-tpl" type="button" data-tpl="tech">Insert Tech Template</button>
                <button class="verb-chip js-summary-tpl" type="button" data-tpl="finance">Insert Finance Template</button>
                <button class="verb-chip js-summary-tpl" type="button" data-tpl="grad">Insert Entry/Grad Template</button>
              </div>
            </div>

            <!-- Step 3: Experience Loop -->
            <div class="step-panel" data-step-panel="3">
              <div style="display:flex; justify-content:space-between; align-items:center; gap:10px; flex-wrap:wrap;">
                <span class="label">Step 4 — Work Experience (Iterative Breakdown)</span>
                <button id="addExpBtn" class="pill lime" type="button" style="height:2.4em; font-size:0.84rem;">+ Add Experience</button>
              </div>
              <div id="expList" style="display:grid; gap:12px;"></div>
            </div>

            <!-- Step 4: Education Loop -->
            <div class="step-panel" data-step-panel="4">
              <div style="display:flex; justify-content:space-between; align-items:center; gap:10px; flex-wrap:wrap;">
                <span class="label">Step 5 — Education History</span>
                <button id="addEduBtn" class="pill lime" type="button" style="height:2.4em; font-size:0.84rem;">+ Add Education</button>
              </div>
              <div id="eduList" style="display:grid; gap:12px;"></div>
            </div>

            <!-- Step 5: Skills, Projects, Certifications -->
            <div class="step-panel" data-step-panel="5">
              <span class="label">Step 6 — Skills, Projects &amp; Certifications</span>
              <div class="field">
                <label for="cvSkills">Skills (comma-separated — matched directly against ATS job keywords)</label>
                <textarea id="cvSkills" rows="2" placeholder="Python, Django, FastAPI, PostgreSQL, Docker, AWS, REST APIs, Git"></textarea>
              </div>
              <div style="display:flex; justify-content:space-between; align-items:center; gap:10px;">
                <span class="label">Key Projects (Optional)</span>
                <button id="addProjBtn" class="pill outline" type="button" style="height:2.2em; font-size:0.8rem;">+ Add Project</button>
              </div>
              <div id="projList" style="display:grid; gap:10px;"></div>
              <div class="field-grid">
                <div class="field">
                  <label for="cvCertifications">Certifications (one per line)</label>
                  <textarea id="cvCertifications" rows="3" placeholder="AWS Certified Cloud Practitioner&#10;Google Data Analytics Certificate"></textarea>
                </div>
                <div class="field">
                  <label for="cvLanguages">Languages (comma-separated)</label>
                  <input id="cvLanguages" type="text" placeholder="English (Fluent), Amharic (Native)" />
                </div>
              </div>
            </div>

            <div class="step-footer">
              <div style="display:flex; gap:8px;">
                <button id="prevStepBtn" class="pill outline" type="button" style="height:2.6em;">← Back</button>
                <button id="nextStepBtn" class="pill outline" type="button" style="height:2.6em;">Next Step →</button>
              </div>
              <button id="downloadPdfBtn" class="pill lime" type="button">⬇ Download PDF CV</button>
            </div>
          </div>

          <div class="cv-preview-wrap">
            <div class="ats-panel">
              <div class="ats-head">
                <div>
                  <span class="label">ATS READINESS CHECK</span>
                  <div style="font-size:0.84rem; color:var(--muted); margin-top:2px;" id="atsKwSummary">Fill sections to reach 90+ ATS score</div>
                </div>
                <div class="ats-score-num" id="atsScoreNum">0/100</div>
              </div>
              <div class="ats-bar"><i id="atsBarFill"></i></div>
              <div class="ats-checks" id="atsChecks"></div>
            </div>

            <div class="paper-preview tpl-ats_classic" id="cvPreview"></div>
          </div>
        </div>
      </div>
    </section>

    <!-- 4. WARM-PAPER SOURCES & FAQ -->
    <section id="sources" class="section light" data-ink="black">
      <div class="bound faq-grid">
        <div>
          <span class="label">04 / ACTIVE SOURCES &amp; ARCHITECTURE</span>
          <h2 class="display" style="margin-top: 8px;">Monitored <span>Feeds</span></h2>
          <p style="margin-top: 12px; color: var(--ink-muted-light); line-height: 1.55;">
            Noisy Telegram remote spam channels are disabled. Remote roles now pull directly from structured
            feeds with per-source caps and real apply-link resolution.
          </p>
          <div class="sources-pills" id="sourcesList"></div>
        </div>

        <div class="faq">
          <details open>
            <summary>How are real job links discovered from posts?</summary>
            <p>
              When scraping Telegram posts or remote job boards (We Work Remotely, Djinni, Remotive, Jobicy),
              the link resolver inspects inline anchors and buttons, unwraps URL shorteners, and follows
              aggregator "Apply" buttons up to the destination company or ATS URL (Greenhouse, Lever, Ashby, Workable).
            </p>
          </details>
          <details>
            <summary>Why were Telegram remote channels replaced?</summary>
            <p>
              High-volume Telegram remote channels repost hundreds of duplicate or promo items daily.
              Scraping official RSS and JSON feeds from We Work Remotely, Djinni, Remotive, Jobicy, Arbeitnow,
              and Remote OK with a strict per-cycle cap keeps remote jobs clean and high-signal.
            </p>
          </details>
          <details>
            <summary>Is the generated PDF CV truly ATS-readable?</summary>
            <p>
              Yes. The backend PDF engine writes pure selectable Helvetica Type1 text streams in strict top-to-bottom
              reading order with standard section headings, clear date ranges, and zero image-rasterized text.
              You can also build and download your CV directly inside Telegram using <code>/cv</code>.
            </p>
          </details>
          <details>
            <summary>Can I tailor my CV to a specific job listing?</summary>
            <p>
              Click <strong>Tailor CV</strong> on any job card or detail modal. Your target role and the job's detected
              skills load into ATS CV Studio so you can see keyword match percentage and add missing skills in one tap.
            </p>
          </details>
        </div>
      </div>
    </section>

    <!-- 5. ACID-LIME CTA BAND -->
    <section id="export-cta" class="section lime-band" data-ink="onlime" style="padding: 54px 0;">
      <div class="bound" style="display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:20px;">
        <div>
          <span class="label" style="color: #1e2900;">READY TO APPLY</span>
          <h2 class="display" style="font-size: clamp(1.9rem, 3.6vw, 3.2rem); margin-top: 6px;">
            Export your CV &amp; apply directly.
          </h2>
        </div>
        <div style="display:flex; flex-wrap:wrap; gap:12px;">
          <a class="pill dark" href="#jobs">Back to Job Feed ↑</a>
          <button class="pill dark" id="footerDownloadPdfBtn" type="button">⬇ Download PDF CV</button>
        </div>
      </div>
    </section>
  </main>

  <nav id="sectors" data-ink="lime" aria-label="Section quick rail">
    <a href="#overview" aria-current="true"><span>Overview</span><i>1</i></a>
    <a href="#jobs"><span>Live Jobs</span><i>2</i></a>
    <a href="#cv-studio"><span>CV Studio</span><i>3</i></a>
    <a href="#sources"><span>Sources &amp; FAQ</span><i>4</i></a>
  </nav>

  <div class="modal-backdrop" id="jobModal" role="dialog" aria-modal="true" aria-labelledby="modalTitle">
    <div class="modal-sheet">
      <div class="modal-head">
        <div>
          <div id="modalDept" class="dept-tag" style="display:inline-block; margin-bottom:8px;"></div>
          <h2 id="modalTitle" style="font-size:1.25rem; line-height:1.25;"></h2>
        </div>
        <button type="button" id="modalCloseBtn" aria-label="Close modal" style="font-size:1.5rem; line-height:1; padding:4px 8px;">×</button>
      </div>
      <div class="modal-body" id="modalBody"></div>
      <div class="modal-foot">
        <span class="mono" id="modalSource" style="font-size:0.78rem; color:var(--ink-muted-light);"></span>
        <div style="display:flex; gap:8px; flex-wrap:wrap;">
          <button class="btn-sm" id="modalTailorBtn" type="button">✨ Tailor CV</button>
          <a class="btn-sm" id="modalOrigLink" href="#" target="_blank" rel="noopener noreferrer" style="display:none;">Source Post ↗</a>
          <a class="btn-sm primary" id="modalApplyLink" href="#" target="_blank" rel="noopener noreferrer">Apply Direct ↗</a>
        </div>
      </div>
    </div>
  </div>

  <script>
    const tg = window.Telegram && window.Telegram.WebApp;
    if (tg) { tg.ready(); tg.expand(); }

    // Mobile drawer
    const hambBtn = document.getElementById("hambBtn");
    const navEl = document.getElementById("nav");
    hambBtn.addEventListener("click", () => {
      const open = navEl.classList.toggle("open");
      hambBtn.setAttribute("aria-expanded", String(open));
    });
    navEl.querySelectorAll("a").forEach(a => {
      a.addEventListener("click", () => {
        navEl.classList.remove("open");
        hambBtn.setAttribute("aria-expanded", "false");
        if (a.dataset.jumpRemote) {
          setScope("remote");
        }
      });
    });

    // Live EAT Clock
    function updateClock() {
      try {
        const fmt = new Intl.DateTimeFormat("en-GB", {
          timeZone: "Africa/Addis_Ababa",
          hour: "2-digit",
          minute: "2-digit",
          second: "2-digit",
          hour12: false,
        }).format(new Date());
        document.getElementById("eatClock").textContent = fmt + " EAT";
      } catch (_) {}
    }
    updateClock();
    setInterval(updateClock, 1000);

    // Scroll-aware sector rail
    const sectorsNav = document.getElementById("sectors");
    const sectionEls = [...document.querySelectorAll("main > section[data-ink]")];
    const railLinks = [...sectorsNav.querySelectorAll("a")];
    function syncSectorRail() {
      const mid = window.innerHeight * 0.45;
      let current = sectionEls[0];
      for (const sec of sectionEls) {
        const rect = sec.getBoundingClientRect();
        if (rect.top <= mid && rect.bottom >= mid * 0.4) current = sec;
      }
      if (current) {
        sectorsNav.setAttribute("data-ink", current.dataset.ink || "lime");
        railLinks.forEach(a => a.setAttribute("aria-current", String(a.getAttribute("href") === "#" + current.id)));
      }
    }
    window.addEventListener("scroll", syncSectorRail, { passive: true });
    syncSectorRail();

    // Halftone Canvas Particle Sculpture (Job-domain glyphs + word morph)
    (function initCanvas() {
      const canvas = document.getElementById("heroCanvas");
      const ctx = canvas.getContext("2d");
      if (!ctx) return;
      const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      let paused = reduced;
      let shape = "radar";
      let word = "";
      let points = [];
      let pointer = { x: -999, y: -999 };
      const pauseBtn = document.getElementById("pauseCanvas");
      pauseBtn.textContent = paused ? "Play" : "Pause";
      pauseBtn.setAttribute("aria-pressed", String(paused));

      function sampleGlyph(kind, textVal) {
        const off = document.createElement("canvas");
        off.width = 240;
        off.height = 160;
        const octx = off.getContext("2d");
        octx.clearRect(0, 0, off.width, off.height);
        octx.fillStyle = "#fff";
        octx.strokeStyle = "#fff";
        octx.lineWidth = 10;

        if (textVal) {
          octx.font = "700 44px Inter, sans-serif";
          octx.textAlign = "center";
          octx.textBaseline = "middle";
          octx.fillText(textVal.toUpperCase().slice(0, 10), 120, 80);
        } else if (kind === "globe") {
          octx.beginPath(); octx.arc(120, 80, 54, 0, Math.PI * 2); octx.stroke();
          octx.beginPath(); octx.ellipse(120, 80, 26, 54, 0, 0, Math.PI * 2); octx.stroke();
          octx.beginPath(); octx.moveTo(66, 80); octx.lineTo(174, 80); octx.stroke();
          octx.beginPath(); octx.moveTo(76, 52); octx.lineTo(164, 52); octx.stroke();
          octx.beginPath(); octx.moveTo(76, 108); octx.lineTo(164, 108); octx.stroke();
        } else if (kind === "cv") {
          octx.strokeRect(72, 24, 96, 114);
          octx.fillRect(88, 44, 40, 10);
          octx.fillRect(88, 66, 64, 7);
          octx.fillRect(88, 84, 64, 7);
          octx.fillRect(88, 102, 48, 7);
        } else {
          // radar / pulse rings
          [56, 36, 16].forEach(r => {
            octx.beginPath(); octx.arc(120, 80, r, 0, Math.PI * 2); octx.stroke();
          });
          octx.beginPath(); octx.moveTo(120, 80); octx.lineTo(168, 40); octx.stroke();
        }

        const img = octx.getImageData(0, 0, off.width, off.height).data;
        const pts = [];
        for (let y = 0; y < off.height; y += 5) {
          for (let x = 0; x < off.width; x += 5) {
            if (img[(y * off.width + x) * 4 + 3] > 90) {
              pts.push({ tx: x / off.width, ty: y / off.height });
            }
          }
        }
        return pts;
      }

      function rebuildTargets() {
        const targets = sampleGlyph(shape, word);
        const w = canvas.width || 480;
        const h = canvas.height || 320;
        if (!points.length) {
          points = targets.map(t => ({
            x: t.tx * w, y: t.ty * h,
            vx: 0, vy: 0,
            tx: t.tx, ty: t.ty,
          }));
        } else {
          const next = [];
          for (let i = 0; i < targets.length; i++) {
            const prev = points[i % points.length];
            next.push({ x: prev.x, y: prev.y, vx: prev.vx, vy: prev.vy, tx: targets[i].tx, ty: targets[i].ty });
          }
          points = next;
        }
      }

      function resize() {
        const rect = canvas.getBoundingClientRect();
        canvas.width = Math.max(240, Math.floor(rect.width * (window.devicePixelRatio || 1)));
        canvas.height = Math.max(180, Math.floor(rect.height * (window.devicePixelRatio || 1)));
        rebuildTargets();
      }
      window.addEventListener("resize", resize);
      resize();

      canvas.addEventListener("pointermove", e => {
        const r = canvas.getBoundingClientRect();
        const dpr = window.devicePixelRatio || 1;
        pointer.x = (e.clientX - r.left) * dpr;
        pointer.y = (e.clientY - r.top) * dpr;
      });
      canvas.addEventListener("pointerleave", () => { pointer.x = -999; pointer.y = -999; });

      document.querySelectorAll(".shape-picker button").forEach(btn => {
        btn.addEventListener("click", () => {
          shape = btn.dataset.shape;
          word = "";
          document.getElementById("sayInput").value = "";
          document.querySelectorAll(".shape-picker button").forEach(b => b.setAttribute("aria-pressed", String(b === btn)));
          rebuildTargets();
        });
      });

      document.getElementById("sayInput").addEventListener("input", e => {
        word = e.target.value.trim();
        rebuildTargets();
      });

      pauseBtn.addEventListener("click", () => {
        paused = !paused;
        pauseBtn.textContent = paused ? "Play" : "Pause";
        pauseBtn.setAttribute("aria-pressed", String(paused));
      });

      let t = 0;
      function frame() {
        t += 0.02;
        const w = canvas.width;
        const h = canvas.height;
        ctx.clearRect(0, 0, w, h);
        const padX = w * 0.1;
        const padY = h * 0.12;
        const spanW = w * 0.8;
        const spanH = h * 0.76;

        for (let i = 0; i < points.length; i++) {
          const p = points[i];
          const targetX = padX + p.tx * spanW + (paused ? 0 : Math.sin(t + i * 0.07) * 2.2);
          const targetY = padY + p.ty * spanH + (paused ? 0 : Math.cos(t + i * 0.05) * 2.2);
          if (!paused) {
            const dx = p.x - pointer.x;
            const dy = p.y - pointer.y;
            const dist2 = dx * dx + dy * dy;
            if (dist2 < 5200 && dist2 > 1) {
              const force = (5200 - dist2) / 5200 * 4.5;
              p.vx += (dx / Math.sqrt(dist2)) * force;
              p.vy += (dy / Math.sqrt(dist2)) * force;
            }
            p.vx = (p.vx + (targetX - p.x) * 0.08) * 0.82;
            p.vy = (p.vy + (targetY - p.y) * 0.08) * 0.82;
            p.x += p.vx;
            p.y += p.vy;
          } else {
            p.x = targetX;
            p.y = targetY;
          }
          ctx.fillStyle = i % 5 === 0 ? "#f5f2ea" : "#cf0";
          ctx.beginPath();
          ctx.arc(p.x, p.y, Math.max(1.8, w * 0.0042), 0, Math.PI * 2);
          ctx.fill();
        }
        requestAnimationFrame(frame);
      }
      requestAnimationFrame(frame);
    })();

    // =========================================================================
    // JOB BOARD LOGIC
    // =========================================================================
    let selectedDept = "All";
    let selectedExp = "Any";
    let selectedScope = "all";
    let offset = 0;
    const limit = 18;
    let searchTimer = null;
    let loadedJobs = [];
    let activeModalJob = null;

    const searchInput = document.getElementById("searchInput");
    const clearSearchBtn = document.getElementById("clearSearchBtn");
    const filterSummary = document.getElementById("filterSummary");
    const filterSummaryText = document.getElementById("filterSummaryText");
    const jobList = document.getElementById("jobList");
    const paginationWrap = document.getElementById("paginationWrap");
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
      if (diffMin < 60) return diffMin + "m ago";
      const diffHr = Math.floor(diffMin / 60);
      if (diffHr < 24) return diffHr + "h ago";
      const diffDay = Math.floor(diffHr / 24);
      if (diffDay < 7) return diffDay + "d ago";
      return date.toLocaleDateString(undefined, { month: "short", day: "numeric" });
    }

    function setScope(scope) {
      selectedScope = scope;
      document.querySelectorAll("#scopeTabs .chip").forEach(b => {
        b.classList.toggle("active", b.dataset.scope === scope);
      });
      offset = 0;
      loadJobs(false);
    }

    function resetAllFilters() {
      selectedDept = "All";
      selectedExp = "Any";
      selectedScope = "all";
      searchInput.value = "";
      clearSearchBtn.classList.remove("visible");
      document.querySelectorAll("#scopeTabs .chip").forEach(b => b.classList.toggle("active", b.dataset.scope === "all"));
      document.querySelectorAll("#expChips .chip").forEach(b => b.classList.toggle("active", b.dataset.exp === "Any"));
      document.querySelectorAll("#deptPills .chip").forEach(b => b.classList.toggle("active", b.dataset.dept === "All"));
      offset = 0;
      loadJobs(false);
    }

    function updateFilterSummary(total) {
      const q = searchInput.value.trim();
      const parts = [];
      if (selectedScope === "remote") parts.push("Remote Only");
      if (selectedScope === "local") parts.push("Local Channels");
      if (selectedDept !== "All") parts.push(selectedDept);
      if (selectedExp !== "Any") parts.push(selectedExp);
      if (q) parts.push('"' + q + '"');
      if (parts.length) {
        filterSummaryText.textContent = total + " match" + (total === 1 ? "" : "es") + " for " + parts.join(" · ");
        filterSummary.classList.add("visible");
      } else {
        filterSummary.classList.remove("visible");
      }
    }

    function openJobModal(job) {
      activeModalJob = job;
      document.getElementById("modalDept").textContent = (job.emoji || "📌") + " " + job.department;
      document.getElementById("modalTitle").textContent = job.title;
      document.getElementById("modalSource").textContent = job.channel_label || ("@" + job.channel_username);

      const primaryLink = job.apply_url || job.post_url;
      document.getElementById("modalApplyLink").href = primaryLink;
      document.getElementById("modalApplyLink").textContent = (job.apply_url && job.apply_url !== job.post_url)
        ? "Apply Direct ↗"
        : "Open Job Link ↗";

      const origLink = document.getElementById("modalOrigLink");
      if (job.apply_url && job.apply_url !== job.post_url) {
        origLink.href = job.post_url;
        origLink.style.display = "inline-flex";
      } else {
        origLink.style.display = "none";
      }

      const expText = (job.min_years !== null && job.min_years !== undefined)
        ? job.experience_level + " (" + job.min_years + "+ yrs)"
        : job.experience_level;
      const reqs = (job.requirements || []).map(r => "<li>" + esc(r) + "</li>").join("");
      const skills = (job.skills || []).map(s => '<span class="skill-tag">' + esc(s) + "</span>").join("");
      const posted = formatRelativeTime(job.posted_at);

      document.getElementById("modalBody").innerHTML = `
        <div class="card-meta">
          <span class="meta-tag">🎯 ${esc(expText)}</span>
          ${job.is_remote ? '<span class="remote-pill">🌍 Remote</span>' : ""}
          ${job.location ? '<span class="meta-tag">📍 ' + esc(job.location) + '</span>' : ""}
          ${job.deadline ? '<span class="meta-tag">⏰ ' + esc(job.deadline) + '</span>' : ""}
          ${posted ? '<span class="meta-tag">🕒 ' + esc(posted) + '</span>' : ""}
        </div>
        ${(job.apply_url && job.apply_url !== job.post_url)
          ? '<div style="font-size:0.82rem; padding:8px 12px; background:#e5f5b5; border:1px solid #a3c938; border-radius:8px;"><strong>Resolved Real Job Link:</strong> <a href="' + esc(job.apply_url) + '" target="_blank" rel="noopener noreferrer" style="text-decoration:underline; word-break:break-all;">' + esc(job.apply_url) + '</a></div>'
          : ""}
        ${reqs ? '<div><span class="label" style="margin-bottom:6px;">Requirements</span><ul class="reqs">' + reqs + '</ul></div>' : ""}
        ${skills ? '<div><span class="label" style="margin-bottom:6px;">Detected Skills</span><div class="skills-row">' + skills + '</div></div>' : ""}
        ${job.raw_text ? '<div><span class="label" style="margin-bottom:6px;">Full Listing</span><div class="raw-box">' + esc(job.raw_text) + '</div></div>' : ""}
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
        if (!res.ok) return;
        const data = await res.json();
        const container = document.getElementById("deptPills");
        const items = [{ name: "All", emoji: "🔥", count: data.total }, ...data.departments];
        container.innerHTML = items.map(d => `
          <button class="chip ${d.name === selectedDept ? "active" : ""}" data-dept="${esc(d.name)}" type="button">
            <span>${esc(d.emoji)} ${esc(d.name)}</span>
            <span class="pill-count">${d.count}</span>
          </button>
        `).join("");
        container.querySelectorAll(".chip").forEach(btn => {
          btn.addEventListener("click", () => {
            selectedDept = btn.dataset.dept;
            container.querySelectorAll(".chip").forEach(p => p.classList.remove("active"));
            btn.classList.add("active");
            offset = 0;
            loadJobs(false);
          });
        });
      } catch (e) { console.error(e); }
    }

    async function loadSources() {
      try {
        const res = await fetch("/api/sources");
        if (!res.ok) return;
        const data = await res.json();
        const el = document.getElementById("sourcesList");
        const pills = [];
        (data.remote_sources || []).forEach(s => {
          pills.push('<span class="source-chip">🌍 ' + esc(s.label) + ' (' + esc(s.max_posts) + '/cycle)</span>');
        });
        (data.channels || []).forEach(c => {
          pills.push('<span class="source-chip">📢 @' + esc(c.username) + '</span>');
        });
        el.innerHTML = pills.join("");
      } catch (e) { console.error(e); }
    }

    async function loadJobs(append = false) {
      const params = new URLSearchParams({
        department: selectedDept,
        experience: selectedExp,
        scope: selectedScope,
        q: searchInput.value.trim(),
        limit: String(limit),
        offset: String(offset),
      });

      if (!append) {
        loadedJobs = [];
        jobList.innerHTML = '<div class="state-box"><strong>Loading vacancies...</strong></div>';
      }

      try {
        const res = await fetch("/api/jobs?" + params.toString());
        if (!res.ok) throw new Error("API error");
        const data = await res.json();
        document.getElementById("boardCountLabel").textContent = data.total + " vacancies";
        document.getElementById("heroCountBadge").textContent = data.total + " indexed";
        updateFilterSummary(data.total);

        if (!append) jobList.innerHTML = "";
        paginationWrap.innerHTML = "";

        if (!data.jobs.length && !append) {
          jobList.innerHTML = `
            <div class="state-box">
              <h3>No matching jobs found</h3>
              <p style="color:var(--ink-muted-light);">Clear your filters or switch between Local Channels and Remote Feed.</p>
              <button class="pill dark" id="emptyResetBtn" type="button">Reset Filters</button>
            </div>
          `;
          document.getElementById("emptyResetBtn").addEventListener("click", resetAllFilters);
          return;
        }

        const startIdx = loadedJobs.length;
        loadedJobs.push(...data.jobs);

        const cardsHtml = data.jobs.map((job, i) => {
          const idx = startIdx + i;
          const expText = (job.min_years !== null && job.min_years !== undefined)
            ? job.experience_level + " (" + job.min_years + "+ yrs)"
            : job.experience_level;
          const reqs = (job.requirements || []).slice(0, 3).map(r => "<li>" + esc(r) + "</li>").join("");
          const skills = (job.skills || []).slice(0, 5).map(s => '<span class="skill-tag">' + esc(s) + "</span>").join("");
          const posted = formatRelativeTime(job.posted_at);
          const directUrl = job.apply_url || job.post_url;
          const hasResolved = Boolean(job.apply_url && job.apply_url !== job.post_url);

          return `
            <article class="job-card" data-job-idx="${idx}">
              <div class="card-top">
                <div style="display:flex; gap:6px; align-items:center; flex-wrap:wrap;">
                  <span class="dept-tag">${esc(job.emoji || "📌")} ${esc(job.department)}</span>
                  ${job.is_remote ? '<span class="remote-pill">🌍 Remote</span>' : ""}
                </div>
                ${posted ? '<span class="mono" style="font-size:0.75rem; color:var(--ink-muted-light);">' + esc(posted) + '</span>' : ""}
              </div>
              <div class="card-title">${esc(job.title)}</div>
              <div class="card-meta">
                <span class="meta-tag">🎯 ${esc(expText)}</span>
                ${job.location ? '<span class="meta-tag">📍 ' + esc(job.location) + '</span>' : ""}
                ${job.deadline ? '<span class="meta-tag">⏰ ' + esc(job.deadline) + '</span>' : ""}
              </div>
              ${reqs ? '<ul class="reqs">' + reqs + '</ul>' : ""}
              ${skills ? '<div class="skills-row">' + skills + '</div>' : ""}
              <div class="card-foot">
                <span class="source-label mono">${esc(job.channel_label || "@" + job.channel_username)}</span>
                <div class="card-btns">
                  <button class="btn-sm js-tailor" data-job-idx="${idx}" type="button">Tailor CV</button>
                  <a class="btn-sm primary" href="${esc(directUrl)}" target="_blank" rel="noopener noreferrer">${hasResolved ? "Apply Direct ↗" : "View Post ↗"}</a>
                </div>
              </div>
            </article>
          `;
        }).join("");

        jobList.insertAdjacentHTML("beforeend", cardsHtml);

        const shown = loadedJobs.length;
        const hasMore = shown < data.total;
        paginationWrap.innerHTML = `
          <span class="mono" style="font-size:0.8rem; color:var(--ink-muted-light);">Showing ${shown} of ${data.total} vacancies</span>
          ${hasMore ? '<button id="loadMoreBtn" class="pill dark" type="button">Load More Jobs</button>' : ""}
        `;
        if (hasMore) {
          document.getElementById("loadMoreBtn").addEventListener("click", () => {
            offset += limit;
            loadJobs(true);
          });
        }
      } catch (err) {
        jobList.innerHTML = '<div class="state-box"><h3>Could not load jobs</h3><button class="pill dark" id="retryBtn" type="button">Retry</button></div>';
        document.getElementById("retryBtn").addEventListener("click", () => loadJobs(false));
      }
    }

    jobList.addEventListener("click", e => {
      if (e.target.closest("a.btn-sm")) return;
      const tailorBtn = e.target.closest(".js-tailor");
      if (tailorBtn) {
        const job = loadedJobs[Number(tailorBtn.dataset.jobIdx)];
        if (job) tailorCvForJob(job);
        return;
      }
      const card = e.target.closest("[data-job-idx]");
      if (!card) return;
      const job = loadedJobs[Number(card.dataset.jobIdx)];
      if (job) openJobModal(job);
    });

    document.getElementById("scopeTabs").addEventListener("click", e => {
      const btn = e.target.closest(".chip");
      if (btn) setScope(btn.dataset.scope);
    });
    document.getElementById("expChips").addEventListener("click", e => {
      const btn = e.target.closest(".chip");
      if (!btn) return;
      selectedExp = btn.dataset.exp;
      document.querySelectorAll("#expChips .chip").forEach(c => c.classList.remove("active"));
      btn.classList.add("active");
      offset = 0;
      loadJobs(false);
    });
    searchInput.addEventListener("input", () => {
      clearSearchBtn.classList.toggle("visible", searchInput.value.length > 0);
      clearTimeout(searchTimer);
      searchTimer = setTimeout(() => { offset = 0; loadJobs(false); }, 220);
    });
    clearSearchBtn.addEventListener("click", () => {
      searchInput.value = "";
      clearSearchBtn.classList.remove("visible");
      offset = 0;
      loadJobs(false);
    });
    document.getElementById("resetFiltersBtn").addEventListener("click", resetAllFilters);
    document.getElementById("clearSummaryBtn").addEventListener("click", resetAllFilters);
    document.getElementById("modalCloseBtn").addEventListener("click", closeJobModal);
    document.getElementById("modalTailorBtn").addEventListener("click", () => {
      if (activeModalJob) {
        closeJobModal();
        tailorCvForJob(activeModalJob);
      }
    });
    jobModal.addEventListener("click", e => { if (e.target === jobModal) closeJobModal(); });

    // Global keyboard shortcuts ("/" search, "Escape" close modal, "1-4" rail)
    document.addEventListener("keydown", e => {
      const tag = (document.activeElement && document.activeElement.tagName || "").toLowerCase();
      const typing = ["input", "textarea", "select"].includes(tag);
      if (e.key === "/" && !typing && !jobModal.classList.contains("open")) {
        e.preventDefault();
        searchInput.focus();
      } else if (e.key === "Escape") {
        if (jobModal.classList.contains("open")) closeJobModal();
        navEl.classList.remove("open");
        hambBtn.setAttribute("aria-expanded", "false");
      } else if (!typing && ["1", "2", "3", "4"].includes(e.key)) {
        const target = railLinks[Number(e.key) - 1];
        if (target) target.click();
      }
    });

    // =========================================================================
    // ATS CV STUDIO LOGIC
    // =========================================================================
    const CV_STORAGE_KEY = "jobpulse_cv_draft_v1";
    let currentStep = 0;
    let targetJobKeywords = [];
    let tailorTitle = "";

    function defaultCvState() {
      return {
        template: "ats_classic",
        target_role: "",
        personal: { full_name: "", headline: "", email: "", phone: "", location: "", linkedin: "", website: "" },
        summary: "",
        experiences: [{ title: "", company: "", location: "", start_date: "", end_date: "", is_current: false, bullets: "" }],
        education: [{ degree: "", school: "", location: "", start_date: "", end_date: "", is_current: false, details: "" }],
        projects: [],
        skills: "",
        certifications: "",
        languages: "",
      };
    }

    let cvState = (() => {
      try {
        const raw = localStorage.getItem(CV_STORAGE_KEY);
        if (raw) return { ...defaultCvState(), ...JSON.parse(raw) };
      } catch (_) {}
      return defaultCvState();
    })();

    function saveCvDraft() {
      try { localStorage.setItem(CV_STORAGE_KEY, JSON.stringify(cvState)); } catch (_) {}
    }

    function setStep(idx) {
      currentStep = Math.max(0, Math.min(5, idx));
      document.querySelectorAll("#cvStepsNav .step-tab").forEach(btn => {
        btn.setAttribute("aria-selected", String(Number(btn.dataset.step) === currentStep));
      });
      document.querySelectorAll("[data-step-panel]").forEach(panel => {
        panel.classList.toggle("active", Number(panel.dataset.stepPanel) === currentStep);
      });
      document.getElementById("prevStepBtn").disabled = currentStep === 0;
      document.getElementById("nextStepBtn").disabled = currentStep === 5;
    }

    document.getElementById("cvStepsNav").addEventListener("click", e => {
      const btn = e.target.closest(".step-tab");
      if (btn) setStep(Number(btn.dataset.step));
    });
    document.getElementById("prevStepBtn").addEventListener("click", () => setStep(currentStep - 1));
    document.getElementById("nextStepBtn").addEventListener("click", () => setStep(currentStep + 1));

    // Template switcher
    function syncTemplateUI() {
      document.querySelectorAll("#tplGrid .tpl-card").forEach(card => {
        card.setAttribute("aria-pressed", String(card.dataset.tpl === cvState.template));
      });
      const pv = document.getElementById("cvPreview");
      pv.className = "paper-preview tpl-" + cvState.template;
    }
    document.getElementById("tplGrid").addEventListener("click", e => {
      const card = e.target.closest(".tpl-card");
      if (!card) return;
      cvState.template = card.dataset.tpl;
      syncTemplateUI();
      saveCvDraft();
      renderPreviewAndScore();
    });

    // Bind scalar inputs
    const scalarBindings = [
      ["cvTargetRole", v => { cvState.target_role = v; cvState.personal.headline = v; }, () => cvState.target_role || cvState.personal.headline || ""],
      ["cvFullName", v => { cvState.personal.full_name = v; }, () => cvState.personal.full_name || ""],
      ["cvEmail", v => { cvState.personal.email = v; }, () => cvState.personal.email || ""],
      ["cvPhone", v => { cvState.personal.phone = v; }, () => cvState.personal.phone || ""],
      ["cvLocation", v => { cvState.personal.location = v; }, () => cvState.personal.location || ""],
      ["cvLinkedin", v => { cvState.personal.linkedin = v; }, () => cvState.personal.linkedin || ""],
      ["cvWebsite", v => { cvState.personal.website = v; }, () => cvState.personal.website || ""],
      ["cvSummary", v => { cvState.summary = v; }, () => cvState.summary || ""],
      ["cvSkills", v => { cvState.skills = v; }, () => Array.isArray(cvState.skills) ? cvState.skills.join(", ") : (cvState.skills || "")],
      ["cvCertifications", v => { cvState.certifications = v; }, () => Array.isArray(cvState.certifications) ? cvState.certifications.join("\n") : (cvState.certifications || "")],
      ["cvLanguages", v => { cvState.languages = v; }, () => Array.isArray(cvState.languages) ? cvState.languages.join(", ") : (cvState.languages || "")],
    ];
    scalarBindings.forEach(([id, setter, getter]) => {
      const el = document.getElementById(id);
      el.value = getter();
      el.addEventListener("input", () => {
        setter(el.value);
        saveCvDraft();
        renderPreviewAndScore();
      });
    });

    // Quick summary templates
    const SUMMARY_TEMPLATES = {
      tech: "Results-driven Software Engineer with hands-on experience designing scalable backend APIs, web applications, and automated data pipelines. Skilled in Python, SQL, Docker, and cloud deployment with a track record of improving latency and reliability.",
      finance: "Detail-oriented Finance & Accounting professional experienced in financial reporting, IFRS compliance, budgeting, and audit preparation. Strong analytical capabilities in Peachtree, Excel modeling, and cash-flow optimization.",
      grad: "Motivated recent graduate with strong academic foundations, hands-on project delivery, and eagerness to contribute immediately in a fast-paced engineering or business environment.",
    };
    document.querySelectorAll(".js-summary-tpl").forEach(btn => {
      btn.addEventListener("click", () => {
        const txt = SUMMARY_TEMPLATES[btn.dataset.tpl] || "";
        document.getElementById("cvSummary").value = txt;
        cvState.summary = txt;
        saveCvDraft();
        renderPreviewAndScore();
      });
    });

    // Render Experience Repeater
    function renderExperiences() {
      const host = document.getElementById("expList");
      host.innerHTML = cvState.experiences.map((exp, idx) => `
        <div class="repeater-item" data-exp-idx="${idx}">
          <div class="repeater-head">
            <span class="guide-badge">EXPERIENCE #${idx + 1} · FILL TITLE → COMPANY → START DATE → END DATE</span>
            ${cvState.experiences.length > 1 ? '<button type="button" class="remove-btn js-remove-exp">Remove</button>' : ""}
          </div>
          <div class="field-grid">
            <div class="field">
              <label>1. Job Title *</label>
              <input type="text" data-field="title" value="${esc(exp.title)}" placeholder="e.g., Backend Developer" />
            </div>
            <div class="field">
              <label>2. Company / Organization *</label>
              <input type="text" data-field="company" value="${esc(exp.company)}" placeholder="e.g., EthioTech Labs" />
            </div>
            <div class="field">
              <label>3. Start Date (Month &amp; Year)</label>
              <input type="text" data-field="start_date" value="${esc(exp.start_date)}" placeholder="e.g., Jan 2023" />
            </div>
            <div class="field">
              <label>4. End Date</label>
              <input type="text" data-field="end_date" value="${esc(exp.is_current ? "Present" : exp.end_date)}" ${exp.is_current ? "disabled" : ""} placeholder="e.g., Nov 2025" />
            </div>
          </div>
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
            <label class="switch">
              <input type="checkbox" data-field="is_current" ${exp.is_current ? "checked" : ""} />
              <span></span>
              Currently working here (Present)
            </label>
            <input type="text" data-field="location" value="${esc(exp.location)}" placeholder="Location (e.g., Addis Ababa / Remote)" style="max-width:240px;" />
          </div>
          <div class="field">
            <label>5. Key Responsibilities &amp; Measurable Achievements (one per line)</label>
            <textarea rows="3" data-field="bullets" placeholder="Built REST APIs serving 30k+ users&#10;Reduced query latency by 40%">${esc(Array.isArray(exp.bullets) ? exp.bullets.join("\n") : exp.bullets)}</textarea>
          </div>
          <div class="verb-chips">
            <button type="button" class="verb-chip js-verb" data-verb="Engineered ">+ Engineered</button>
            <button type="button" class="verb-chip js-verb" data-verb="Automated ">+ Automated</button>
            <button type="button" class="verb-chip js-verb" data-verb="Reduced ">+ Reduced</button>
            <button type="button" class="verb-chip js-verb" data-verb="Led ">+ Led</button>
          </div>
        </div>
      `).join("");
    }

    document.getElementById("addExpBtn").addEventListener("click", () => {
      cvState.experiences.push({ title: "", company: "", location: "", start_date: "", end_date: "", is_current: false, bullets: "" });
      renderExperiences();
      saveCvDraft();
      renderPreviewAndScore();
    });

    document.getElementById("expList").addEventListener("input", e => {
      const card = e.target.closest("[data-exp-idx]");
      if (!card) return;
      const idx = Number(card.dataset.expIdx);
      const field = e.target.dataset.field;
      if (!field) return;
      if (field === "is_current") {
        cvState.experiences[idx].is_current = e.target.checked;
        renderExperiences();
      } else {
        cvState.experiences[idx][field] = e.target.value;
      }
      saveCvDraft();
      renderPreviewAndScore();
    });

    document.getElementById("expList").addEventListener("click", e => {
      const card = e.target.closest("[data-exp-idx]");
      if (!card) return;
      const idx = Number(card.dataset.expIdx);
      if (e.target.closest(".js-remove-exp")) {
        cvState.experiences.splice(idx, 1);
        renderExperiences();
        saveCvDraft();
        renderPreviewAndScore();
      } else if (e.target.closest(".js-verb")) {
        const verb = e.target.closest(".js-verb").dataset.verb;
        const ta = card.querySelector("textarea[data-field='bullets']");
        ta.value = (ta.value ? ta.value.trimEnd() + "\n" : "") + verb;
        cvState.experiences[idx].bullets = ta.value;
        ta.focus();
        saveCvDraft();
        renderPreviewAndScore();
      }
    });

    // Education Repeater
    function renderEducation() {
      const host = document.getElementById("eduList");
      host.innerHTML = cvState.education.map((edu, idx) => `
        <div class="repeater-item" data-edu-idx="${idx}">
          <div class="repeater-head">
            <span class="guide-badge">EDUCATION #${idx + 1} · DEGREE → INSTITUTION → DATES</span>
            ${cvState.education.length > 1 ? '<button type="button" class="remove-btn js-remove-edu">Remove</button>' : ""}
          </div>
          <div class="field-grid">
            <div class="field">
              <label>Degree / Qualification *</label>
              <input type="text" data-field="degree" value="${esc(edu.degree)}" placeholder="e.g., BSc in Computer Science" />
            </div>
            <div class="field">
              <label>Institution / University *</label>
              <input type="text" data-field="school" value="${esc(edu.school)}" placeholder="e.g., Addis Ababa University" />
            </div>
            <div class="field">
              <label>Start Date</label>
              <input type="text" data-field="start_date" value="${esc(edu.start_date)}" placeholder="e.g., Oct 2019" />
            </div>
            <div class="field">
              <label>Graduation / End Date</label>
              <input type="text" data-field="end_date" value="${esc(edu.is_current ? "Present" : edu.end_date)}" ${edu.is_current ? "disabled" : ""} placeholder="e.g., Jul 2023" />
            </div>
          </div>
          <div class="field-grid">
            <label class="switch">
              <input type="checkbox" data-field="is_current" ${edu.is_current ? "checked" : ""} />
              <span></span>
              Currently studying
            </label>
            <input type="text" data-field="details" value="${esc(edu.details)}" placeholder="Honors / GPA (optional)" />
          </div>
        </div>
      `).join("");
    }

    document.getElementById("addEduBtn").addEventListener("click", () => {
      cvState.education.push({ degree: "", school: "", location: "", start_date: "", end_date: "", is_current: false, details: "" });
      renderEducation();
      saveCvDraft();
      renderPreviewAndScore();
    });
    document.getElementById("eduList").addEventListener("input", e => {
      const card = e.target.closest("[data-edu-idx]");
      if (!card) return;
      const idx = Number(card.dataset.eduIdx);
      const field = e.target.dataset.field;
      if (!field) return;
      if (field === "is_current") {
        cvState.education[idx].is_current = e.target.checked;
        renderEducation();
      } else {
        cvState.education[idx][field] = e.target.value;
      }
      saveCvDraft();
      renderPreviewAndScore();
    });
    document.getElementById("eduList").addEventListener("click", e => {
      const card = e.target.closest("[data-edu-idx]");
      if (card && e.target.closest(".js-remove-edu")) {
        cvState.education.splice(Number(card.dataset.eduIdx), 1);
        renderEducation();
        saveCvDraft();
        renderPreviewAndScore();
      }
    });

    // Projects Repeater
    function renderProjects() {
      const host = document.getElementById("projList");
      host.innerHTML = (cvState.projects || []).map((proj, idx) => `
        <div class="repeater-item" data-proj-idx="${idx}">
          <div class="repeater-head">
            <span class="guide-badge">PROJECT #${idx + 1}</span>
            <button type="button" class="remove-btn js-remove-proj">Remove</button>
          </div>
          <div class="field-grid">
            <input type="text" data-field="name" value="${esc(proj.name)}" placeholder="Project Name" />
            <input type="text" data-field="tech" value="${esc(proj.tech)}" placeholder="Tech Stack (e.g., Python, React)" />
            <input type="text" data-field="date" value="${esc(proj.date)}" placeholder="Date (e.g., 2025)" />
            <input type="text" data-field="link" value="${esc(proj.link)}" placeholder="GitHub / Live URL" />
          </div>
          <textarea rows="2" data-field="bullets" placeholder="What it does &amp; measurable outcome (one per line)">${esc(Array.isArray(proj.bullets) ? proj.bullets.join("\n") : proj.bullets)}</textarea>
        </div>
      `).join("");
    }
    document.getElementById("addProjBtn").addEventListener("click", () => {
      cvState.projects = cvState.projects || [];
      cvState.projects.push({ name: "", tech: "", date: "", link: "", bullets: "" });
      renderProjects();
      saveCvDraft();
      renderPreviewAndScore();
    });
    document.getElementById("projList").addEventListener("input", e => {
      const card = e.target.closest("[data-proj-idx]");
      if (!card) return;
      const idx = Number(card.dataset.projIdx);
      const field = e.target.dataset.field;
      if (field) cvState.projects[idx][field] = e.target.value;
      saveCvDraft();
      renderPreviewAndScore();
    });
    document.getElementById("projList").addEventListener("click", e => {
      const card = e.target.closest("[data-proj-idx]");
      if (card && e.target.closest(".js-remove-proj")) {
        cvState.projects.splice(Number(card.dataset.projIdx), 1);
        renderProjects();
        saveCvDraft();
        renderPreviewAndScore();
      }
    });

    // Tailor CV for Job
    function tailorCvForJob(job) {
      tailorTitle = job.title;
      targetJobKeywords = (job.skills || []).slice(0, 10);
      document.getElementById("cvTargetRole").value = job.title;
      cvState.target_role = job.title;
      cvState.personal.headline = job.title;

      const banner = document.getElementById("tailorBanner");
      document.getElementById("tailorJobTitle").textContent = job.title;
      const kwHost = document.getElementById("tailorKeywordsWrap");
      kwHost.innerHTML = targetJobKeywords.map(k => `<button type="button" class="verb-chip js-add-kw" data-kw="${esc(k)}">+ Add ${esc(k)}</button>`).join("");
      banner.classList.add("visible");
      saveCvDraft();
      renderPreviewAndScore();
      document.getElementById("cv-studio").scrollIntoView({ behavior: "smooth" });
    }
    document.getElementById("tailorKeywordsWrap").addEventListener("click", e => {
      const btn = e.target.closest(".js-add-kw");
      if (!btn) return;
      const kw = btn.dataset.kw;
      const el = document.getElementById("cvSkills");
      const current = el.value.split(",").map(s => s.trim()).filter(Boolean);
      if (!current.some(s => s.toLowerCase() === kw.toLowerCase())) {
        current.push(kw);
        el.value = current.join(", ");
        cvState.skills = el.value;
        saveCvDraft();
        renderPreviewAndScore();
      }
    });
    document.getElementById("clearTailorBtn").addEventListener("click", () => {
      targetJobKeywords = [];
      tailorTitle = "";
      document.getElementById("tailorBanner").classList.remove("visible");
      renderPreviewAndScore();
    });

    let analyzeTimer = null;
    function renderPreviewAndScore() {
      const p = cvState.personal || {};
      const contact = [p.email, p.phone, p.location, p.linkedin, p.website].filter(Boolean).join("  |  ");
      const skillsArr = (Array.isArray(cvState.skills) ? cvState.skills : String(cvState.skills || "").split(/[,;\n]+/)).map(s => s.trim()).filter(Boolean);
      const exps = (cvState.experiences || []).filter(e => e.title || e.company);
      const edus = (cvState.education || []).filter(e => e.degree || e.school);
      const projs = (cvState.projects || []).filter(pr => pr.name);
      const certs = String(cvState.certifications || "").split(/\n+/).map(s => s.trim()).filter(Boolean);
      const langs = String(cvState.languages || "").split(/[,;\n]+/).map(s => s.trim()).filter(Boolean);

      const pv = document.getElementById("cvPreview");
      pv.innerHTML = `
        <div class="pv-header">
          <div class="pv-name">${esc(p.full_name || "Your Full Name")}</div>
          ${p.headline ? '<div class="pv-headline">' + esc(p.headline) + '</div>' : ""}
          <div class="pv-contact">${esc(contact || "email@domain.com  |  +251 900 000 000  |  City, Country")}</div>
        </div>
        ${cvState.summary ? '<div class="pv-sec"><h4>Professional Summary</h4><p>' + esc(cvState.summary) + '</p></div>' : ""}
        ${exps.length ? '<div class="pv-sec"><h4>Work Experience</h4>' + exps.map(e => {
          const dt = [e.start_date, e.is_current ? "Present" : e.end_date].filter(Boolean).join(" – ");
          const bullets = (Array.isArray(e.bullets) ? e.bullets : String(e.bullets || "").split("\n")).map(b => b.replace(/^[•\-*]\s*/, "").trim()).filter(Boolean);
          return '<div class="pv-row"><span>' + esc(e.title || "Role") + '</span><span>' + esc(dt) + '</span></div>' +
            '<div class="pv-sub">' + esc([e.company, e.location].filter(Boolean).join(" — ")) + '</div>' +
            (bullets.length ? '<ul class="pv-ul">' + bullets.map(b => '<li>' + esc(b) + '</li>').join("") + '</ul>' : "");
        }).join("") + '</div>' : ""}
        ${edus.length ? '<div class="pv-sec"><h4>Education</h4>' + edus.map(ed => {
          const dt = [ed.start_date, ed.is_current ? "Present" : ed.end_date].filter(Boolean).join(" – ");
          return '<div class="pv-row"><span>' + esc(ed.degree || "Degree") + '</span><span>' + esc(dt) + '</span></div>' +
            '<div class="pv-sub">' + esc([ed.school, ed.details].filter(Boolean).join(" — ")) + '</div>';
        }).join("") + '</div>' : ""}
        ${skillsArr.length ? '<div class="pv-sec"><h4>Skills</h4><p>' + esc(skillsArr.join(", ")) + '</p></div>' : ""}
        ${projs.length ? '<div class="pv-sec"><h4>Projects</h4>' + projs.map(pr => {
          const bullets = (Array.isArray(pr.bullets) ? pr.bullets : String(pr.bullets || "").split("\n")).map(b => b.trim()).filter(Boolean);
          return '<div class="pv-row"><span>' + esc(pr.name + (pr.tech ? " (" + pr.tech + ")" : "")) + '</span><span>' + esc(pr.date || "") + '</span></div>' +
            (bullets.length ? '<ul class="pv-ul">' + bullets.map(b => '<li>' + esc(b) + '</li>').join("") + '</ul>' : "");
        }).join("") + '</div>' : ""}
        ${certs.length ? '<div class="pv-sec"><h4>Certifications</h4><ul class="pv-ul">' + certs.map(c => '<li>' + esc(c) + '</li>').join("") + '</ul></div>' : ""}
        ${langs.length ? '<div class="pv-sec"><h4>Languages</h4><p>' + esc(langs.join("  |  ")) + '</p></div>' : ""}
      `;

      clearTimeout(analyzeTimer);
      analyzeTimer = setTimeout(runAtsAnalysis, 240);
    }

    async function runAtsAnalysis() {
      try {
        const res = await fetch("/api/cv/analyze", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ cv: cvState, target_keywords: targetJobKeywords }),
        });
        if (!res.ok) return;
        const data = await res.json();
        document.getElementById("atsScoreNum").textContent = data.score + "/100";
        document.getElementById("atsBarFill").style.width = data.score + "%";
        document.getElementById("atsChecks").innerHTML = (data.checks || []).map(c => `
          <div>${c.ok ? "✅" : "⚠️"} ${esc(c.label)}</div>
        `).join("");
        if (data.keyword_match_pct !== null && data.keyword_match_pct !== undefined) {
          document.getElementById("atsKwSummary").textContent =
            "Target job keyword match: " + data.keyword_match_pct + "% (" + data.matched_keywords.length + "/" + (data.matched_keywords.length + data.missing_keywords.length) + ")";
        } else {
          document.getElementById("atsKwSummary").textContent = data.score >= 85 ? "Strong ATS structure — ready to export!" : "Complete missing checks to maximize ATS pass rate";
        }
      } catch (_) {}
    }

    async function downloadPdf() {
      const btn = document.getElementById("downloadPdfBtn");
      const origText = btn.textContent;
      btn.disabled = true;
      btn.textContent = "Generating PDF...";
      try {
        const res = await fetch("/api/cv/pdf", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(cvState),
        });
        if (!res.ok) throw new Error("PDF error");
        const blob = await res.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        const safeName = (cvState.personal.full_name || "Candidate").replace(/[^a-zA-Z0-9]+/g, "_").replace(/^_|_$/g, "") || "Candidate";
        a.href = url;
        a.download = safeName + "_" + cvState.template + ".pdf";
        document.body.appendChild(a);
        a.click();
        a.remove();
        setTimeout(() => URL.revokeObjectURL(url), 1500);
      } catch (err) {
        alert("Could not generate PDF. Please check your entries and try again.");
      } finally {
        btn.disabled = false;
        btn.textContent = origText;
      }
    }
    document.getElementById("downloadPdfBtn").addEventListener("click", downloadPdf);
    document.getElementById("footerDownloadPdfBtn").addEventListener("click", downloadPdf);

    // Boot
    syncTemplateUI();
    renderExperiences();
    renderEducation();
    renderProjects();
    renderPreviewAndScore();
    loadDepartments().then(() => loadJobs(false));
    loadSources();
  </script>
</body>
</html>
"""
