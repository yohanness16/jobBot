from __future__ import annotations

SHARED_HEAD = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
  <title>__PAGE_TITLE__</title>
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
      --g: #161614;
      --g2: #22221e;
      --rule: #c8c5bc;
      --card-light: #ffffff;
      --ink-muted-light: #57554e;
      --coral: #ff7a5c;
      --focus: #7297ff;
      --gutter: clamp(14px, 4vw, 48px);
      --head: 70px;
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
    body {
      overflow-x: clip;
      min-height: 100dvh;
      display: flex;
      flex-direction: column;
      background: var(--k);
      color: var(--w);
    }
    body.light-body { background: var(--w); color: var(--k); color-scheme: light; }
    main { flex: 1; }
    a, button { color: inherit; text-decoration: none; -webkit-tap-highlight-color: transparent; }
    button, input, textarea, select { font: inherit; letter-spacing: inherit; color: inherit; }
    button { cursor: pointer; background: none; border: 0; padding: 0; }
    button:disabled { cursor: not-allowed; opacity: 0.55; }
    :focus-visible { outline: 3px solid var(--focus); outline-offset: 3px; }
    ::selection { background: var(--l); color: var(--k); }

    .mono, small, .label, .pill-count {
      font-family: 'DM Mono', ui-monospace, SFMono-Regular, monospace;
      letter-spacing: 0;
    }
    .label {
      display: block;
      font-size: 0.8rem;
      line-height: 1.35;
      color: var(--muted);
      text-transform: uppercase;
    }
    .light-body .label, .light .label { color: var(--ink-muted-light); }

    .bound {
      width: min(calc(100% - 2 * var(--gutter)), 1380px);
      margin: 0 auto;
    }
    .page-pad { padding: clamp(20px, 3vw, 40px) 0 clamp(44px, 5vw, 72px); }

    h1, h2, h3 { font-weight: 700; letter-spacing: -0.04em; line-height: 1.04; }
    h1.page-title { font-size: clamp(1.7rem, 3.3vw, 2.9rem); }
    h1.page-title span { color: var(--l); }
    .light-body h1.page-title span {
      color: #1c2e00;
      text-decoration: underline;
      text-decoration-color: var(--l);
      text-decoration-thickness: 4px;
      text-underline-offset: 5px;
    }

    /* Pills & Switches */
    .pill {
      padding: 0 1.25em;
      height: 2.85em;
      border-radius: 999px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 0.55em;
      font-size: 0.9rem;
      font-weight: 600;
      letter-spacing: -0.02em;
      white-space: nowrap;
      transition: color 0.16s, background 0.16s, border-color 0.16s, transform 0.14s;
    }
    .pill:active { transform: scale(0.97); }
    .pill.outline { height: 2.55em; border: 1px solid #666660; background: #141412; color: var(--w); }
    .pill.outline:hover { background: var(--w); color: var(--k); border-color: var(--w); }
    .pill.lime { background: var(--l); color: var(--k); font-weight: 700; }
    .pill.lime:hover:not(:disabled) { background: var(--w); color: var(--k); }
    .pill.dark { background: var(--k); color: var(--w); font-weight: 700; }
    .pill.dark:hover:not(:disabled) { background: var(--l); color: var(--k); }

    input:not([type=checkbox]), textarea, select {
      min-width: 0;
      width: 100%;
      border: 1px solid #484842;
      background: #121210;
      color: var(--w);
      border-radius: 10px;
      padding: 0.72em 0.9em;
      font-size: 0.93rem;
      transition: border-color 0.16s, box-shadow 0.16s;
    }
    input:focus, textarea:focus, select:focus {
      outline: none;
      border-color: var(--l);
      box-shadow: 0 0 0 3px rgba(204, 255, 0, 0.18);
    }
    .light-body input:not([type=checkbox]), .light-body select {
      background: var(--card-light);
      color: var(--k);
      border-color: var(--rule);
    }
    .light-body input:focus, .light-body select:focus {
      border-color: var(--k);
      box-shadow: 0 0 0 3px rgba(10, 10, 10, 0.11);
    }
    textarea { resize: vertical; line-height: 1.5; }

    .switch { display: inline-flex; align-items: center; gap: 10px; min-height: 38px; cursor: pointer; font-size: 0.88rem; }
    .switch input { position: absolute; opacity: 0; width: 44px; height: 26px; }
    .switch span { width: 44px; height: 26px; border-radius: 13px; background: #4a4a44; flex: none; position: relative; transition: background 0.2s; }
    .switch span::after { content: ''; position: absolute; width: 20px; height: 20px; border-radius: 50%; background: var(--w); top: 3px; left: 3px; transition: transform 0.2s; }
    .switch input:checked + span { background: var(--l); }
    .switch input:checked + span::after { transform: translateX(18px); background: var(--k); }

    /* Sticky Top Navigation (.top) */
    .top {
      position: sticky;
      top: 0;
      z-index: 40;
      background: rgba(10, 10, 10, 0.95);
      backdrop-filter: blur(12px);
      -webkit-backdrop-filter: blur(12px);
      border-bottom: 1px solid var(--line);
      color: var(--w);
    }
    .top .bound {
      height: var(--head);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      position: relative;
    }
    .brand {
      display: inline-flex;
      align-items: center;
      gap: 9px;
      font-weight: 700;
      font-size: 1.02rem;
      letter-spacing: -0.04em;
      flex-shrink: 0;
    }
    .brand-dot {
      width: 11px;
      height: 11px;
      border-radius: 3px;
      background: var(--l);
      display: inline-block;
    }
    #nav {
      display: flex;
      align-items: center;
      gap: clamp(16px, 2.3vw, 36px);
      position: absolute;
      left: 50%;
      transform: translateX(-50%);
    }
    #nav a {
      padding: 10px 2px;
      font-size: 0.92rem;
      font-weight: 500;
      color: var(--muted);
      transition: color 0.16s;
      white-space: nowrap;
      border-bottom: 2px solid transparent;
    }
    #nav a:hover { color: var(--w); }
    #nav a[aria-current="page"] {
      color: var(--l);
      font-weight: 700;
      border-bottom-color: var(--l);
    }
    .utils { display: flex; align-items: center; gap: 8px; flex-shrink: 0; }
    .hamb { display: none; }

    @media (max-width: 860px) {
      :root { --head: 64px; }
      #nav {
        display: none;
        background: var(--k);
        left: calc(-1 * var(--gutter));
        right: calc(-1 * var(--gutter));
        transform: none;
        top: 100%;
        padding: 8px var(--gutter) 22px;
        border-bottom: 1px solid var(--line);
      }
      #nav.open { display: grid; gap: 0; }
      #nav a {
        font-size: 1.2rem;
        padding: 14px 0;
        border-top: 1px solid var(--line);
        border-bottom: 0;
        color: var(--w);
      }
      #nav a[aria-current="page"] { color: var(--l); }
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
    @media (max-width: 460px) {
      .utils .pill.outline { padding: 0 0.9em; font-size: 0.8rem; }
    }

    /* Page Head Strip */
    .page-head {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: flex-end;
      gap: 14px;
      padding-bottom: 16px;
      margin-bottom: 18px;
      border-bottom: 1px solid var(--rule);
    }
    body:not(.light-body) .page-head { border-bottom-color: var(--line); }

    /* Jobs Page Controls & Cards */
    .board-controls { display: grid; gap: 12px; margin-bottom: 16px; }
    .search-row {
      display: grid;
      grid-template-columns: 1fr auto;
      gap: 8px;
      align-items: center;
    }
    @media (max-width: 520px) {
      .search-row { grid-template-columns: 1fr; }
      .search-row .pill { width: 100%; }
    }
    .search-wrap { position: relative; }
    .search-wrap input { padding-left: 40px; padding-right: 42px; height: 44px; }
    .search-icon {
      position: absolute;
      left: 13px;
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

    .scope-tabs, .exp-row { display: flex; flex-wrap: wrap; gap: 7px; align-items: center; }
    .dept-pills {
      display: flex;
      flex-wrap: nowrap;
      gap: 7px;
      overflow-x: auto;
      padding-bottom: 4px;
      scrollbar-width: none;
      -webkit-overflow-scrolling: touch;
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
      gap: 10px;
      flex-wrap: wrap;
      padding: 9px 13px;
      border: 1px solid var(--rule);
      border-radius: 10px;
      background: #ebe7dc;
      margin-bottom: 14px;
      font-size: 0.85rem;
    }
    .filter-bar.visible { display: flex; }

    .jobs-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(min(100%, 330px), 1fr));
      gap: 14px;
    }
    .job-card {
      background: var(--card-light);
      border: 1px solid var(--rule);
      border-radius: 14px;
      padding: 16px;
      display: flex;
      flex-direction: column;
      gap: 10px;
      cursor: pointer;
      transition: transform 0.16s, border-color 0.16s, box-shadow 0.16s;
    }
    @media (hover: hover) {
      .job-card:hover {
        border-color: var(--k);
        transform: translateY(-2px);
        box-shadow: 0 10px 24px rgba(10, 10, 10, 0.08);
      }
    }
    .card-top { display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; }
    .dept-tag {
      font-size: 0.76rem;
      font-weight: 700;
      padding: 4px 10px;
      border-radius: 999px;
      background: var(--k);
      color: var(--l);
    }
    .remote-pill {
      font-size: 0.73rem;
      font-weight: 700;
      padding: 3px 8px;
      border-radius: 999px;
      background: #e5f5b5;
      color: #1d2b00;
      border: 1px solid #a3c938;
    }
    .card-title { font-size: 1.08rem; font-weight: 700; letter-spacing: -0.025em; line-height: 1.3; }
    .card-meta { display: flex; flex-wrap: wrap; gap: 6px; }
    .meta-tag {
      font-size: 0.77rem;
      padding: 3px 8px;
      border-radius: 6px;
      background: #f2efe6;
      border: 1px solid #dedad0;
      color: #2f2e29;
    }
    .reqs { padding-left: 16px; font-size: 0.86rem; color: #3a3832; display: grid; gap: 4px; }
    .skills-row { display: flex; flex-wrap: wrap; gap: 5px; }
    .skill-tag {
      font-size: 0.74rem;
      font-family: 'DM Mono', monospace;
      padding: 2px 7px;
      border-radius: 5px;
      background: #ebe7dc;
      color: #222;
    }
    .card-foot {
      margin-top: auto;
      padding-top: 11px;
      border-top: 1px solid #e6e2d8;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }
    .source-label {
      font-size: 0.75rem;
      color: var(--ink-muted-light);
      max-width: 160px;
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

    .pagination-bar { display: flex; flex-direction: column; align-items: center; gap: 10px; margin-top: 22px; }
    .state-box {
      grid-column: 1 / -1;
      text-align: center;
      padding: 40px 18px;
      border: 1px dashed var(--rule);
      border-radius: 16px;
      background: var(--card-light);
      display: grid;
      gap: 10px;
      justify-items: center;
    }

    /* Job Modal */
    .modal-backdrop {
      position: fixed;
      inset: 0;
      z-index: 60;
      background: rgba(10, 10, 10, 0.78);
      backdrop-filter: blur(5px);
      display: none;
      align-items: flex-end;
      justify-content: center;
    }
    .modal-backdrop.open { display: flex; }
    @media (min-width: 640px) { .modal-backdrop { align-items: center; padding: 18px; } }
    .modal-sheet {
      width: 100%;
      max-width: 680px;
      max-height: 88dvh;
      background: var(--w);
      color: var(--k);
      border-radius: 18px 18px 0 0;
      border: 1px solid var(--k);
      display: flex;
      flex-direction: column;
      overflow: hidden;
    }
    @media (min-width: 640px) { .modal-sheet { border-radius: 18px; } }
    .modal-head {
      padding: 16px 18px;
      border-bottom: 1px solid var(--rule);
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 12px;
    }
    .modal-body { padding: 16px 18px; overflow-y: auto; display: grid; gap: 13px; }
    .raw-box {
      background: #ebe7dc;
      border: 1px solid var(--rule);
      border-radius: 10px;
      padding: 12px 14px;
      white-space: pre-wrap;
      word-break: break-word;
      font-size: 0.87rem;
      line-height: 1.55;
    }
    .modal-foot {
      padding: 12px 18px calc(12px + env(safe-area-inset-bottom, 0px));
      border-top: 1px solid var(--rule);
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
    }

    /* CV Studio Page */
    .cv-layout {
      display: grid;
      grid-template-columns: 1.05fr 0.95fr;
      gap: 24px;
      align-items: start;
    }
    @media (max-width: 980px) { .cv-layout { grid-template-columns: 1fr; } }

    .cv-builder-card {
      background: var(--g);
      border: 1px solid var(--line);
      border-radius: 18px;
      padding: clamp(14px, 2.5vw, 22px);
      display: grid;
      gap: 16px;
    }
    .cv-steps-nav {
      display: flex;
      gap: 6px;
      overflow-x: auto;
      padding-bottom: 8px;
      scrollbar-width: none;
      border-bottom: 1px solid var(--line);
      -webkit-overflow-scrolling: touch;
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
    .step-tab[aria-selected="true"] { background: var(--l); color: var(--k); border-color: var(--l); }
    .step-panel { display: none; gap: 14px; }
    .step-panel.active { display: grid; }

    .tpl-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }
    @media (max-width: 640px) { .tpl-grid { grid-template-columns: 1fr; } }
    .tpl-card {
      text-align: left;
      padding: 13px;
      border-radius: 12px;
      border: 1px solid var(--line);
      background: #10100e;
      display: grid;
      gap: 5px;
    }
    .tpl-card[aria-pressed="true"] { border-color: var(--l); background: #1d2110; }
    .tpl-card strong { font-size: 0.94rem; color: var(--w); }
    .tpl-card[aria-pressed="true"] strong { color: var(--l); }
    .tpl-card small { font-size: 0.77rem; line-height: 1.4; color: var(--muted); }

    .field-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
    @media (max-width: 560px) { .field-grid { grid-template-columns: 1fr; } }
    .field { display: grid; gap: 6px; }
    .field label { font-size: 0.81rem; color: var(--muted); font-weight: 600; }

    .repeater-item {
      border: 1px solid #3c3c37;
      border-radius: 12px;
      padding: 13px;
      background: #10100e;
      display: grid;
      gap: 11px;
    }
    .repeater-head {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
      padding-bottom: 8px;
      border-bottom: 1px solid #282824;
    }
    .guide-badge { font-size: 0.73rem; color: var(--l); font-family: 'DM Mono', monospace; }
    .remove-btn {
      font-size: 0.76rem;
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
      gap: 10px;
      flex-wrap: wrap;
      padding-top: 10px;
      border-top: 1px solid var(--line);
    }
    .cv-preview-wrap { display: grid; gap: 14px; }
    @media (min-width: 981px) {
      .cv-preview-wrap { position: sticky; top: calc(var(--head) + 16px); }
    }
    .ats-panel {
      background: var(--g);
      border: 1px solid var(--line);
      border-radius: 16px;
      padding: 15px 17px;
      display: grid;
      gap: 10px;
    }
    .ats-head { display: flex; justify-content: space-between; align-items: center; gap: 12px; }
    .ats-score-num { font-family: 'DM Mono', monospace; font-size: 1.45rem; font-weight: 700; color: var(--l); }
    .ats-bar { height: 6px; border-radius: 999px; background: #2f2f2b; overflow: hidden; }
    .ats-bar > i { display: block; height: 100%; background: var(--l); width: 0%; transition: width 0.25s; }
    .ats-checks { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; font-size: 0.78rem; color: #d0d0c8; }
    @media (max-width: 560px) { .ats-checks { grid-template-columns: 1fr; } }

    .paper-preview {
      background: #ffffff;
      color: #111111;
      border-radius: 12px;
      padding: clamp(16px, 2.5vw, 24px);
      box-shadow: 0 18px 42px rgba(0, 0, 0, 0.45);
      font-size: 12px;
      line-height: 1.45;
      max-height: 620px;
      overflow-y: auto;
    }
    .paper-preview.tpl-executive_tech .pv-header {
      background: #0f0f0f;
      color: #f5f2ea;
      margin: -24px -24px 14px;
      padding: 18px 24px;
      border-bottom: 3px solid #cf0;
    }
    .paper-preview.tpl-modern_minimal { border-top: 6px solid #2461d8; }
    .pv-name { font-size: 19px; font-weight: 700; letter-spacing: -0.02em; }
    .pv-headline { font-size: 12px; font-weight: 600; color: #2461d8; margin-top: 2px; }
    .paper-preview.tpl-executive_tech .pv-headline { color: #cf0; }
    .paper-preview.tpl-ats_classic .pv-headline { color: #222; }
    .pv-contact { font-size: 10.5px; color: #555; margin-top: 4px; word-break: break-word; }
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
    .tailor-banner {
      display: none;
      padding: 11px 13px;
      border-radius: 12px;
      background: rgba(204, 255, 0, 0.1);
      border: 1px solid var(--l);
      gap: 8px;
    }
    .tailor-banner.visible { display: grid; }

    /* Sources & FAQ Page */
    .faq-grid {
      display: grid;
      grid-template-columns: 38% 58%;
      justify-content: space-between;
      gap: 28px;
    }
    @media (max-width: 820px) { .faq-grid { grid-template-columns: 1fr; } }
    .sources-pills { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 16px; }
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
      font-size: clamp(1.05rem, 1.45vw, 1.35rem);
      font-weight: 600;
      letter-spacing: -0.03em;
      padding: 0.9em 0;
    }
    .faq summary::-webkit-details-marker { display: none; }
    .faq summary::after { content: '+'; font-weight: 400; }
    .faq [open] summary { font-weight: 700; }
    .faq [open] summary::after { content: '−'; }
    .faq details p { font-size: 0.96rem; line-height: 1.55; color: #36342e; padding-bottom: 1.2em; }

    @media (prefers-reduced-motion: reduce) {
      :root { scroll-behavior: auto; }
      *, *::before, *::after { transition: none !important; animation: none !important; }
    }
  </style>
</head>
<body class="__BODY_CLASS__">
"""

HEADER_TEMPLATE = r"""  <header class="top">
    <div class="bound">
      <a class="brand" href="/app">
        <span class="brand-dot" aria-hidden="true"></span>
        <span>JOBPULSE</span>
      </a>
      <nav id="nav" aria-label="Primary navigation">
        <a href="/app" __CURR_JOBS__>Jobs</a>
        <a href="/app?scope=remote" __CURR_REMOTE__>Remote Feed</a>
        <a href="/cv" __CURR_CV__>CV Studio</a>
        <a href="/sources" __CURR_SOURCES__>Sources &amp; FAQ</a>
      </nav>
      <div class="utils">
        <a class="pill outline" id="headerRightBtn" href="__RIGHT_HREF__">__RIGHT_LABEL__</a>
        <button class="hamb" id="hambBtn" type="button" aria-label="Toggle menu" aria-expanded="false">
          <span></span><span></span>
        </button>
      </div>
    </div>
  </header>
"""

NAV_SCRIPT = r"""
  <script>
    const tg = window.Telegram && window.Telegram.WebApp;
    if (tg) { tg.ready(); tg.expand(); }

    const hambBtn = document.getElementById("hambBtn");
    const navEl = document.getElementById("nav");
    if (hambBtn && navEl) {
      hambBtn.addEventListener("click", () => {
        const open = navEl.classList.toggle("open");
        hambBtn.setAttribute("aria-expanded", String(open));
      });
      document.addEventListener("keydown", e => {
        if (e.key === "Escape") {
          navEl.classList.remove("open");
          hambBtn.setAttribute("aria-expanded", "false");
        }
      });
    }
  </script>
"""


def _render_header(active: str) -> str:
    right_href = "/app" if active == "cv" else "/cv"
    right_label = "Browse Jobs" if active == "cv" else "ATS CV Studio"
    return (
        HEADER_TEMPLATE
        .replace("__CURR_JOBS__", 'aria-current="page"' if active == "jobs" else "")
        .replace("__CURR_REMOTE__", 'aria-current="page"' if active == "remote" else "")
        .replace("__CURR_CV__", 'aria-current="page"' if active == "cv" else "")
        .replace("__CURR_SOURCES__", 'aria-current="page"' if active == "sources" else "")
        .replace("__RIGHT_HREF__", right_href)
        .replace("__RIGHT_LABEL__", right_label)
    )


def render_jobs_page() -> str:
    head = SHARED_HEAD.replace("__PAGE_TITLE__", "JobPulse — Live Jobs").replace("__BODY_CLASS__", "light-body")
    body = r"""
  <main class="bound page-pad">
    <div class="page-head">
      <div>
        <span class="label">LIVE VACANCY INDEX · ETHIOPIA &amp; REMOTE</span>
        <h1 class="page-title" style="margin-top: 6px;">Filtered <span>Job Board</span></h1>
      </div>
      <div style="display:flex; align-items:center; gap:12px; flex-wrap:wrap;">
        <span class="mono" id="boardCountLabel" style="font-size: 0.88rem; font-weight: 700;">Loading...</span>
        <a class="pill dark" href="/cv" style="height:2.45em; font-size:0.84rem;">Build ATS CV →</a>
      </div>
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
        <button id="resetFiltersBtn" class="pill dark" type="button" style="height: 44px;">Reset</button>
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
  </main>

  <div class="modal-backdrop" id="jobModal" role="dialog" aria-modal="true" aria-labelledby="modalTitle">
    <div class="modal-sheet">
      <div class="modal-head">
        <div>
          <div id="modalDept" class="dept-tag" style="display:inline-block; margin-bottom:8px;"></div>
          <h2 id="modalTitle" style="font-size:1.2rem; line-height:1.25;"></h2>
        </div>
        <button type="button" id="modalCloseBtn" aria-label="Close modal" style="font-size:1.5rem; line-height:1; padding:4px 8px;">×</button>
      </div>
      <div class="modal-body" id="modalBody"></div>
      <div class="modal-foot">
        <span class="mono" id="modalSource" style="font-size:0.78rem; color:var(--ink-muted-light);"></span>
        <div style="display:flex; gap:8px; flex-wrap:wrap;">
          <a class="btn-sm" id="modalTailorVisualBtn" href="/cv">✨ Visual CV Studio</a>
          <a class="btn-sm" id="modalTailorBotBtn" href="https://t.me" target="_blank" rel="noopener noreferrer" style="display:none;">🤖 CV in Bot</a>
          <a class="btn-sm" id="modalOrigLink" href="#" target="_blank" rel="noopener noreferrer" style="display:none;">Source Post ↗</a>
          <a class="btn-sm primary" id="modalApplyLink" href="#" target="_blank" rel="noopener noreferrer">Apply Direct ↗</a>
        </div>
      </div>
    </div>
  </div>
""" + NAV_SCRIPT + r"""
  <script>
    let botUsername = "";
    const urlParams = new URLSearchParams(window.location.search);
    let selectedDept = urlParams.get("department") || "All";
    let selectedExp = urlParams.get("experience") || "Any";
    let selectedScope = urlParams.get("scope") || "all";
    let offset = 0;
    const limit = 18;
    let searchTimer = null;
    let loadedJobs = [];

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

    function syncFilterButtons() {
      document.querySelectorAll("#scopeTabs .chip").forEach(b => b.classList.toggle("active", b.dataset.scope === selectedScope));
      document.querySelectorAll("#expChips .chip").forEach(b => b.classList.toggle("active", b.dataset.exp === selectedExp));
    }

    function setScope(scope) {
      selectedScope = scope;
      syncFilterButtons();
      offset = 0;
      loadJobs(false);
    }

    function resetAllFilters() {
      selectedDept = "All";
      selectedExp = "Any";
      selectedScope = "all";
      searchInput.value = "";
      clearSearchBtn.classList.remove("visible");
      syncFilterButtons();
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
      document.getElementById("modalDept").textContent = (job.emoji || "📌") + " " + job.department;
      document.getElementById("modalTitle").textContent = job.title;
      document.getElementById("modalSource").textContent = job.channel_label || ("@" + job.channel_username);

      const primaryLink = job.apply_url || job.post_url;
      document.getElementById("modalApplyLink").href = primaryLink;
      document.getElementById("modalApplyLink").textContent = (job.apply_url && job.apply_url !== job.post_url)
        ? "Apply Direct ↗"
        : "Open Job Link ↗";

      document.getElementById("modalTailorVisualBtn").href = "/cv?job_id=" + encodeURIComponent(job.id);
      const botBtn = document.getElementById("modalTailorBotBtn");
      if (botUsername) {
        botBtn.href = "https://t.me/" + encodeURIComponent(botUsername) + "?start=cv_job_" + encodeURIComponent(job.id);
        botBtn.style.display = "inline-flex";
      } else {
        botBtn.style.display = "none";
      }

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

    async function loadBotInfo() {
      try {
        const res = await fetch("/api/sources");
        if (!res.ok) return;
        const data = await res.json();
        botUsername = data.bot_username || "";
      } catch (_) {}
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
                  <a class="btn-sm js-tailor" href="/cv?job_id=${encodeURIComponent(job.id)}">Tailor CV</a>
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
      syncFilterButtons();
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
    jobModal.addEventListener("click", e => { if (e.target === jobModal) closeJobModal(); });

    document.addEventListener("keydown", e => {
      const tag = (document.activeElement && document.activeElement.tagName || "").toLowerCase();
      const typing = ["input", "textarea", "select"].includes(tag);
      if (e.key === "/" && !typing && !jobModal.classList.contains("open")) {
        e.preventDefault();
        searchInput.focus();
      } else if (e.key === "Escape" && jobModal.classList.contains("open")) {
        closeJobModal();
      }
    });

    syncFilterButtons();
    loadBotInfo();
    loadDepartments().then(() => loadJobs(false));
  </script>
</body>
</html>
"""
    return head + _render_header("jobs") + body


def render_cv_page() -> str:
    head = SHARED_HEAD.replace("__PAGE_TITLE__", "JobPulse — ATS CV Studio").replace("__BODY_CLASS__", "")
    body = r"""
  <main class="bound page-pad">
    <div class="page-head">
      <div>
        <span class="label">GUIDED RESUME &amp; PDF ENGINE</span>
        <h1 class="page-title" style="margin-top: 6px;">ATS <span>CV Studio</span></h1>
      </div>
      <div style="display:flex; gap:10px; flex-wrap:wrap; align-items:center;">
        <a class="pill outline" id="botCvLink" href="https://t.me" target="_blank" rel="noopener noreferrer" style="height:2.45em; font-size:0.84rem;">🤖 Use /cv in Telegram Bot ↗</a>
      </div>
    </div>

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

        <!-- Step 0 -->
        <div class="step-panel active" data-step-panel="0">
          <span class="label">Step 1 — Choose CV Layout Type</span>
          <div class="tpl-grid" id="tplGrid">
            <button class="tpl-card" type="button" data-tpl="ats_classic" aria-pressed="true">
              <strong>ATS Classic</strong>
              <small>Pure monochrome single-column structure built for Workday, Greenhouse &amp; Lever.</small>
            </button>
            <button class="tpl-card" type="button" data-tpl="modern_minimal" aria-pressed="false">
              <strong>Modern Minimal</strong>
              <small>Editorial accent bar while keeping 100% linear ATS reading order.</small>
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

        <!-- Step 1 -->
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

        <!-- Step 2 -->
        <div class="step-panel" data-step-panel="2">
          <span class="label">Step 3 — Professional Summary</span>
          <div class="field">
            <label for="cvSummary">2–4 sentences covering years of experience, core stack, and measurable impact</label>
            <textarea id="cvSummary" rows="4" placeholder="Backend Software Engineer with 4+ years of experience building scalable Python/Django APIs..."></textarea>
          </div>
          <div class="verb-chips">
            <button class="verb-chip js-summary-tpl" type="button" data-tpl="tech">Insert Tech Template</button>
            <button class="verb-chip js-summary-tpl" type="button" data-tpl="finance">Insert Finance Template</button>
            <button class="verb-chip js-summary-tpl" type="button" data-tpl="grad">Insert Entry/Grad Template</button>
          </div>
        </div>

        <!-- Step 3 -->
        <div class="step-panel" data-step-panel="3">
          <div style="display:flex; justify-content:space-between; align-items:center; gap:10px; flex-wrap:wrap;">
            <span class="label">Step 4 — Work Experience (Iterative Breakdown)</span>
            <button id="addExpBtn" class="pill lime" type="button" style="height:2.35em; font-size:0.83rem;">+ Add Experience</button>
          </div>
          <div id="expList" style="display:grid; gap:12px;"></div>
        </div>

        <!-- Step 4 -->
        <div class="step-panel" data-step-panel="4">
          <div style="display:flex; justify-content:space-between; align-items:center; gap:10px; flex-wrap:wrap;">
            <span class="label">Step 5 — Education History</span>
            <button id="addEduBtn" class="pill lime" type="button" style="height:2.35em; font-size:0.83rem;">+ Add Education</button>
          </div>
          <div id="eduList" style="display:grid; gap:12px;"></div>
        </div>

        <!-- Step 5 -->
        <div class="step-panel" data-step-panel="5">
          <span class="label">Step 6 — Skills, Projects &amp; Certifications</span>
          <div class="field">
            <label for="cvSkills">Skills (comma-separated — matched directly against ATS job keywords)</label>
            <textarea id="cvSkills" rows="2" placeholder="Python, Django, FastAPI, PostgreSQL, Docker, AWS, REST APIs, Git"></textarea>
          </div>
          <div style="display:flex; justify-content:space-between; align-items:center; gap:10px; flex-wrap:wrap;">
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
          <div style="display:flex; gap:8px; flex-wrap:wrap;">
            <button id="prevStepBtn" class="pill outline" type="button" style="height:2.55em;">← Back</button>
            <button id="nextStepBtn" class="pill outline" type="button" style="height:2.55em;">Next →</button>
          </div>
          <div style="display:flex; gap:8px; flex-wrap:wrap;">
            <button id="sendToBotBtn" class="pill outline" type="button" style="display:none; height:2.85em;">📩 Send PDF to Bot</button>
            <button id="downloadPdfBtn" class="pill lime" type="button">⬇ Download PDF CV</button>
          </div>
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
  </main>
""" + NAV_SCRIPT + r"""
  <script>
    const CV_STORAGE_KEY = "jobpulse_cv_draft_v1";
    let currentStep = 0;
    let targetJobKeywords = [];

    function esc(str) {
      return String(str || "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
    }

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

    function syncTemplateUI() {
      document.querySelectorAll("#tplGrid .tpl-card").forEach(card => {
        card.setAttribute("aria-pressed", String(card.dataset.tpl === cvState.template));
      });
      document.getElementById("cvPreview").className = "paper-preview tpl-" + cvState.template;
    }
    document.getElementById("tplGrid").addEventListener("click", e => {
      const card = e.target.closest(".tpl-card");
      if (!card) return;
      cvState.template = card.dataset.tpl;
      syncTemplateUI();
      saveCvDraft();
      renderPreviewAndScore();
    });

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

    function renderExperiences() {
      const host = document.getElementById("expList");
      host.innerHTML = cvState.experiences.map((exp, idx) => `
        <div class="repeater-item" data-exp-idx="${idx}">
          <div class="repeater-head">
            <span class="guide-badge">EXPERIENCE #${idx + 1} · TITLE → COMPANY → START DATE → END DATE</span>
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
            <input type="text" data-field="location" value="${esc(exp.location)}" placeholder="Location (Addis Ababa / Remote)" style="max-width:240px;" />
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

    function applyTailorJob(job) {
      targetJobKeywords = (job.skills || []).slice(0, 10);
      document.getElementById("cvTargetRole").value = job.title;
      cvState.target_role = job.title;
      cvState.personal.headline = job.title;
      document.getElementById("tailorJobTitle").textContent = job.title;
      document.getElementById("tailorKeywordsWrap").innerHTML = targetJobKeywords
        .map(k => `<button type="button" class="verb-chip js-add-kw" data-kw="${esc(k)}">+ Add ${esc(k)}</button>`)
        .join("");
      document.getElementById("tailorBanner").classList.add("visible");
      saveCvDraft();
      renderPreviewAndScore();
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

      document.getElementById("cvPreview").innerHTML = `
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
        document.getElementById("atsChecks").innerHTML = (data.checks || []).map(c => `<div>${c.ok ? "✅" : "⚠️"} ${esc(c.label)}</div>`).join("");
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
      } catch (_) {
        alert("Could not generate PDF. Please check your entries and try again.");
      } finally {
        btn.disabled = false;
        btn.textContent = origText;
      }
    }
    document.getElementById("downloadPdfBtn").addEventListener("click", downloadPdf);

    // Send PDF directly to Telegram Bot chat when opened inside Telegram Mini App
    const sendToBotBtn = document.getElementById("sendToBotBtn");
    if (tg && tg.initData && tg.initDataUnsafe && tg.initDataUnsafe.user) {
      sendToBotBtn.style.display = "inline-flex";
      sendToBotBtn.addEventListener("click", async () => {
        const orig = sendToBotBtn.textContent;
        sendToBotBtn.disabled = true;
        sendToBotBtn.textContent = "Sending...";
        try {
          const res = await fetch("/api/cv/send-bot", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              init_data: tg.initData,
              cv: cvState,
              target_keywords: targetJobKeywords,
            }),
          });
          if (!res.ok) throw new Error("Send failed");
          sendToBotBtn.textContent = "✅ Sent to Bot!";
          setTimeout(() => { sendToBotBtn.textContent = orig; }, 2500);
        } catch (_) {
          alert("Could not send to bot chat. Try Download PDF instead.");
          sendToBotBtn.textContent = orig;
        } finally {
          sendToBotBtn.disabled = false;
        }
      });
    }

    async function bootCvPage() {
      const res = await fetch("/api/sources").catch(() => null);
      if (res && res.ok) {
        const data = await res.json();
        if (data.bot_username) {
          document.getElementById("botCvLink").href = "https://t.me/" + encodeURIComponent(data.bot_username) + "?start=cv";
        }
      }
      const params = new URLSearchParams(window.location.search);
      const jobId = params.get("job_id");
      if (jobId) {
        const jRes = await fetch("/api/jobs/" + encodeURIComponent(jobId)).catch(() => null);
        if (jRes && jRes.ok) {
          const job = await jRes.json();
          if (job && job.title) applyTailorJob(job);
        }
      }
    }

    syncTemplateUI();
    renderExperiences();
    renderEducation();
    renderProjects();
    renderPreviewAndScore();
    bootCvPage();
  </script>
</body>
</html>
"""
    return head + _render_header("cv") + body


def render_sources_page() -> str:
    head = SHARED_HEAD.replace("__PAGE_TITLE__", "JobPulse — Sources & FAQ").replace("__BODY_CLASS__", "light-body")
    body = r"""
  <main class="bound page-pad">
    <div class="page-head">
      <div>
        <span class="label">ACTIVE SOURCES &amp; ARCHITECTURE</span>
        <h1 class="page-title" style="margin-top: 6px;">Monitored <span>Feeds &amp; FAQ</span></h1>
      </div>
      <a class="pill dark" href="/app" style="height:2.45em; font-size:0.84rem;">← Back to Jobs</a>
    </div>

    <div class="faq-grid">
      <div>
        <p style="color: var(--ink-muted-light); line-height: 1.6;">
          Noisy Telegram remote spam channels are removed. Remote roles now pull directly from structured
          boards (We Work Remotely, Djinni, Remotive, Jobicy, Arbeitnow, Remote OK) with per-source caps
          and real apply-link resolution.
        </p>
        <div class="sources-pills" id="sourcesList"></div>
      </div>

      <div class="faq">
        <details open>
          <summary>How are real job links discovered from posts?</summary>
          <p>
            When scraping Telegram posts or remote job boards, the link resolver inspects inline anchors
            and buttons, unwraps URL shorteners, and follows aggregator "Apply" buttons up to the destination
            company or ATS URL (Greenhouse, Lever, Ashby, Workable).
          </p>
        </details>
        <details>
          <summary>Why were Telegram remote channels replaced?</summary>
          <p>
            High-volume Telegram remote channels repost hundreds of duplicate or promo items daily.
            Scraping official RSS and JSON feeds with a strict per-cycle cap keeps remote jobs clean and high-signal.
          </p>
        </details>
        <details>
          <summary>Can I build my ATS CV both visually and in the bot?</summary>
          <p>
            Yes! Use the <a href="/cv" style="text-decoration:underline; font-weight:700;">Visual CV Studio</a> page
            for live preview and one-click PDF download (or send straight to your Telegram chat), or run
            <code>/cv</code> inside the Telegram bot for a guided chat wizard that sends the PDF directly to you.
          </p>
        </details>
      </div>
    </div>
  </main>
""" + NAV_SCRIPT + r"""
  <script>
    function esc(str) {
      return String(str || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
    }
    fetch("/api/sources").then(r => r.json()).then(data => {
      const el = document.getElementById("sourcesList");
      const pills = [];
      (data.remote_sources || []).forEach(s => {
        pills.push('<span class="source-chip">🌍 ' + esc(s.label) + ' (' + esc(s.max_posts) + '/cycle)</span>');
      });
      (data.channels || []).forEach(c => {
        pills.push('<span class="source-chip">📢 @' + esc(c.username) + '</span>');
      });
      el.innerHTML = pills.join("");
    }).catch(() => {});
  </script>
</body>
</html>
"""
    return head + _render_header("sources") + body
