"""Build a self-contained offline HTML explorer for the TeXpert & TeXGraph-RAG datasets.

Reads real data from:
- data/texpert/extracted/texpert_tasks_{simple,average,hard}.jsonl
- data/texpert/extracted/texpert_results_{simple,average,hard}_part*.jsonl
- data/texpert/compiled_texpert.jsonl
- data/texpert/task_features.jsonl
- data/texpert/coverage.json
- data/modified/tasks_handwritten_v1.jsonl

Outputs human-side/texpert_explorer.html (strictly under 1 MB).
"""

import base64
import glob
import gzip
import json
import os

OUT_HTML = os.path.join("human-side", "texpert_explorer.html")
MAX_BYTES = 1_000_000


def load_dataset_payload():
    """Assemble the compact verified payload from local repo datasets."""
    tf = {}
    with open(os.path.join("data", "texpert", "task_features.jsonl"), encoding="utf-8") as f:
        for line in f:
            rec = json.loads(line)
            tf[rec["id"]] = rec

    with open(os.path.join("data", "texpert", "coverage.json"), encoding="utf-8") as f:
        cov = json.load(f)
    pkg61 = set(cov["packages_61_usage_counts"].keys())

    comp = {}
    with open(os.path.join("data", "texpert", "compiled_texpert.jsonl"), encoding="utf-8") as f:
        for line in f:
            rec = json.loads(line)
            comp[rec["key"]] = rec

    tasks = []
    for split in ("simple", "average", "hard"):
        path = os.path.join("data", "texpert", "extracted", f"texpert_tasks_{split}.jsonl")
        with open(path, encoding="utf-8") as f:
            for line in f:
                r = json.loads(line)
                feat = tf.get(r["id"])
                c = comp.get(f"reference|REF|{r['class']}|{r['id']}", {})
                pkgs = feat["packages"] if feat else []
                tasks.append(
                    {
                        "id": r["id"],
                        "cls": r["class"],
                        "instr": r["instruction"],
                        "code": r["verified_latex_code"],
                        "src": r["verified_latex_source_llm"],
                        "ok": c.get("status") == "ok",
                        "err": (c.get("error") or "")[:300],
                        "pkgs": pkgs,
                        "in61": bool(feat) and all(p in pkg61 for p in pkgs),
                        "envs": feat["envs"] if feat else [],
                        "cmds": feat["cmds"] if feat else [],
                        "doc": feat["documentclass"] if feat else None,
                    }
                )

    with open(os.path.join("data", "modified", "tasks_handwritten_v1.jsonl"), encoding="utf-8") as f:
        hw = [json.loads(line) for line in f if line.strip()]

    res = {}
    pattern = os.path.join("data", "texpert", "extracted", "texpert_results_*.jsonl")
    for path in sorted(glob.glob(pattern)):
        with open(path, encoding="utf-8") as f:
            for line in f:
                r = json.loads(line)
                res.setdefault(r["id"], []).append(
                    {
                        "m": r["model"],
                        "ok": r["result"] == "Success",
                        "et": r["error_type"],
                        "ed": r["error_description"],
                    }
                )

    return {
        "tasks": tasks,
        "hw": hw,
        "res": res,
        "pkg61": sorted(pkg61),
    }


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>TeXGraph-RAG Dataset Explorer (TeXpert &amp; Case 2)</title>
<style>
  :root {
    --bg: #FAF8F4;
    --surface: #FFFFFF;
    --surface-alt: #F3EFE7;
    --ink: #1C1917;
    --muted: #57534E;
    --border: #D6D0C4;
    --border-strong: #8A8275;
    --accent: #9F1239;
    --accent-ink: #FFFFFF;
    --accent-soft: #FDF2F4;
    --pass-ink: #166534;
    --pass-bg: #ECFDF5;
    --fail-ink: #991B1B;
    --fail-bg: #FEF2F2;
    --warn-ink: #92400E;
    --warn-bg: #FFFBEB;
    --font-serif: Georgia, "Times New Roman", Times, serif;
    --font-sans: "Segoe UI", system-ui, -apple-system, sans-serif;
    --font-mono: "Cascadia Code", Consolas, "Courier New", monospace;
    --radius-sm: 4px;
    --radius-md: 8px;
    --shadow-card: 0 1px 3px rgba(28, 25, 23, 0.08);
  }

  html[data-theme="dark"] {
    --bg: #141311;
    --surface: #1E1C19;
    --surface-alt: #272420;
    --ink: #F5F2EB;
    --muted: #B8B2A6;
    --border: #3D3932;
    --border-strong: #78716C;
    --accent: #FB7185;
    --accent-ink: #141311;
    --accent-soft: #2E1A1F;
    --pass-ink: #86EFAC;
    --pass-bg: #1E1C19;
    --fail-ink: #FCA5A5;
    --fail-bg: #1E1C19;
    --warn-ink: #FDE68A;
    --warn-bg: #1E1C19;
    --shadow-card: 0 2px 6px rgba(0, 0, 0, 0.35);
  }

  *, *::before, *::after { box-sizing: border-box; }
  [hidden] { display: none !important; }

  html, body {
    margin: 0;
    padding: 0;
    background: var(--bg);
    color: var(--ink);
    font-family: var(--font-sans);
    font-size: 16px;
    line-height: 1.55;
    overflow-x: hidden;
  }

  a[href], button, summary, select, input[type="file"], label[for] {
    cursor: pointer;
  }

  button:disabled, select:disabled {
    cursor: not-allowed;
    opacity: 0.6;
  }

  :focus-visible {
    outline: 3px solid var(--accent);
    outline-offset: 2px;
  }

  .skip-link {
    position: absolute;
    left: -9999px;
    top: 8px;
    background: var(--accent);
    color: var(--accent-ink);
    padding: 10px 14px;
    border-radius: var(--radius-sm);
    font-weight: 600;
    z-index: 100;
    text-decoration: none;
  }
  .skip-link:focus { left: 12px; }

  .sr-only {
    position: absolute;
    width: 1px;
    height: 1px;
    padding: 0;
    margin: -1px;
    overflow: hidden;
    clip: rect(0, 0, 0, 0);
    border: 0;
  }

  .page-shell {
    max-width: 1360px;
    margin: 0 auto;
    padding: 20px 20px 36px;
  }

  /* Header */
  .site-header {
    display: flex;
    flex-wrap: wrap;
    align-items: flex-start;
    justify-content: space-between;
    gap: 16px;
    padding-bottom: 18px;
    border-bottom: 2px solid var(--ink);
  }

  .header-copy { max-width: 820px; }

  h1 {
    margin: 0 0 6px;
    font-family: var(--font-serif);
    font-size: clamp(1.5rem, 2.5vw, 2.05rem);
    font-weight: 700;
    line-height: 1.2;
    letter-spacing: -0.01em;
  }

  .subtitle {
    margin: 0;
    color: var(--muted);
    font-size: 0.96rem;
  }

  .header-actions {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    align-items: center;
  }

  .btn {
    min-height: 44px;
    padding: 8px 14px;
    border-radius: var(--radius-sm);
    border: 1px solid var(--border-strong);
    background: var(--surface);
    color: var(--ink);
    font-family: var(--font-sans);
    font-size: 0.9rem;
    font-weight: 600;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    transition: background-color 140ms ease, border-color 140ms ease;
  }

  .btn:hover { background: var(--surface-alt); border-color: var(--ink); }
  .btn:active { transform: translateY(1px); }

  .btn-primary {
    background: var(--accent);
    color: var(--accent-ink);
    border-color: var(--accent);
  }
  .btn-primary:hover { opacity: 0.92; background: var(--accent); }

  .file-label {
    min-height: 44px;
    padding: 8px 14px;
    border-radius: var(--radius-sm);
    border: 1px solid var(--border-strong);
    background: var(--surface);
    color: var(--ink);
    font-size: 0.9rem;
    font-weight: 600;
    display: inline-flex;
    align-items: center;
  }
  .file-label:hover { background: var(--surface-alt); }
  #jsonl-upload:focus-visible + .file-label {
    outline: 3px solid var(--accent);
    outline-offset: 2px;
  }

  /* Funnel strip */
  .funnel-section {
    margin: 18px 0 22px;
  }

  .funnel-heading {
    margin: 0 0 10px;
    font-size: 0.85rem;
    font-weight: 700;
    color: var(--muted);
    text-transform: uppercase;
    letter-spacing: 0.04em;
  }

  .funnel-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 10px;
  }

  .funnel-btn {
    text-align: left;
    min-height: 76px;
    padding: 12px 14px;
    background: var(--surface);
    border: 1px solid var(--border-strong);
    border-radius: var(--radius-md);
    color: var(--ink);
    font-family: var(--font-sans);
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 4px;
    transition: border-color 140ms ease, background-color 140ms ease;
  }

  .funnel-btn:hover { background: var(--surface-alt); }

  .funnel-btn[aria-pressed="true"] {
    border: 2px solid var(--accent);
    background: var(--accent-soft);
  }

  .funnel-num {
    font-family: var(--font-serif);
    font-size: 1.55rem;
    font-weight: 700;
    font-variant-numeric: tabular-nums;
    line-height: 1.1;
  }

  .funnel-label {
    font-size: 0.88rem;
    font-weight: 700;
  }

  .funnel-sub {
    font-size: 0.8rem;
    color: var(--muted);
  }

  /* State banners */
  .status-banner {
    padding: 16px 18px;
    border: 1px solid var(--border-strong);
    border-radius: var(--radius-md);
    background: var(--surface);
    margin: 16px 0;
  }
  .status-banner.error {
    border-color: var(--fail-ink);
    background: var(--fail-bg);
    color: var(--fail-ink);
  }

  /* Workbench layout */
  .workbench {
    display: grid;
    grid-template-columns: 360px minmax(0, 1fr);
    gap: 20px;
    align-items: start;
  }

  .sidebar {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius-md);
    box-shadow: var(--shadow-card);
    padding: 14px;
    display: flex;
    flex-direction: column;
    gap: 12px;
  }

  .field-group {
    display: flex;
    flex-direction: column;
    gap: 4px;
  }

  .field-group label {
    font-size: 0.84rem;
    font-weight: 700;
    color: var(--ink);
  }

  .field-input, .field-select {
    width: 100%;
    min-height: 44px;
    padding: 8px 10px;
    border: 1px solid var(--border-strong);
    border-radius: var(--radius-sm);
    background: var(--bg);
    color: var(--ink);
    font-family: var(--font-sans);
    font-size: 0.92rem;
  }

  .filter-row {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 8px;
  }

  .list-meta {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    font-size: 0.84rem;
    color: var(--muted);
    padding-top: 4px;
    border-top: 1px solid var(--border);
  }

  .link-btn {
    min-height: 36px;
    padding: 4px 8px;
    border: 1px solid var(--border-strong);
    border-radius: var(--radius-sm);
    background: transparent;
    color: var(--ink);
    font-size: 0.82rem;
    font-weight: 600;
  }
  .link-btn:hover { background: var(--surface-alt); }

  .task-list {
    list-style: none;
    margin: 0;
    padding: 0;
    max-height: 640px;
    overflow-y: auto;
    display: flex;
    flex-direction: column;
    gap: 6px;
  }

  .task-item-btn {
    width: 100%;
    text-align: left;
    min-height: 44px;
    padding: 10px 12px;
    border-radius: var(--radius-sm);
    border: 1px solid var(--border);
    background: var(--bg);
    color: var(--ink);
    font-family: var(--font-sans);
    display: flex;
    flex-direction: column;
    gap: 4px;
  }

  .task-item-btn:hover {
    background: var(--surface-alt);
    border-color: var(--border-strong);
  }

  .task-item-btn[aria-current="true"] {
    border: 2px solid var(--accent);
    background: var(--accent-soft);
  }

  .task-item-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    font-size: 0.82rem;
  }

  .task-id {
    font-family: var(--font-mono);
    font-weight: 700;
  }

  .task-preview {
    font-size: 0.85rem;
    color: var(--muted);
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }

  /* Inspector */
  .inspector {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius-md);
    box-shadow: var(--shadow-card);
    padding: 22px;
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: 20px;
  }

  .inspector-head {
    display: flex;
    flex-wrap: wrap;
    align-items: flex-start;
    justify-content: space-between;
    gap: 12px;
    padding-bottom: 14px;
    border-bottom: 1px solid var(--border);
  }

  .inspector-head h2 {
    margin: 0 0 6px;
    font-family: var(--font-serif);
    font-size: 1.4rem;
    line-height: 1.25;
  }

  .badge-row {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
  }

  .badge {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    padding: 3px 9px;
    border-radius: var(--radius-sm);
    font-size: 0.8rem;
    font-weight: 700;
    border: 1px solid var(--border-strong);
    background: var(--surface-alt);
    color: var(--ink);
  }

  .badge-pass { color: var(--pass-ink); background: var(--pass-bg); border-color: var(--pass-ink); }
  .badge-fail { color: var(--fail-ink); background: var(--fail-bg); border-color: var(--fail-ink); }
  .badge-warn { color: var(--warn-ink); background: var(--warn-bg); border-color: var(--warn-ink); }

  .section-block {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }

  .section-bar {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
  }

  .section-block h3 {
    margin: 0;
    font-size: 1.02rem;
    font-weight: 700;
  }

  .prompt-box {
    margin: 0;
    padding: 14px 16px;
    background: var(--surface-alt);
    border: 1px solid var(--border);
    border-radius: var(--radius-sm);
    white-space: pre-wrap;
    word-break: break-word;
    font-size: 0.96rem;
  }

  .constraint-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    gap: 10px;
  }

  .constraint-card {
    padding: 12px;
    border: 1px solid var(--border);
    border-radius: var(--radius-sm);
    background: var(--bg);
  }

  .constraint-label {
    font-size: 0.78rem;
    font-weight: 700;
    color: var(--muted);
    text-transform: uppercase;
    letter-spacing: 0.03em;
    margin-bottom: 6px;
  }

  .chip-list {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }

  .mono-chip {
    font-family: var(--font-mono);
    font-size: 0.8rem;
    padding: 2px 7px;
    border-radius: var(--radius-sm);
    border: 1px solid var(--border-strong);
    background: var(--surface);
    color: var(--ink);
  }

  .code-wrap {
    margin: 0;
    padding: 14px;
    border-radius: var(--radius-sm);
    border: 1px solid var(--border);
    background: var(--bg);
    font-family: var(--font-mono);
    font-size: 0.84rem;
    line-height: 1.48;
    overflow-x: auto;
    max-height: 360px;
    overflow-y: auto;
    white-space: pre;
  }

  /* Model results */
  .model-filters {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }

  .pill-btn {
    min-height: 44px;
    padding: 6px 12px;
    border-radius: var(--radius-sm);
    border: 1px solid var(--border-strong);
    background: var(--bg);
    color: var(--ink);
    font-size: 0.84rem;
    font-weight: 600;
  }
  .pill-btn[aria-pressed="true"] {
    background: var(--accent);
    color: var(--accent-ink);
    border-color: var(--accent);
  }

  .model-list {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }

  .model-details {
    border: 1px solid var(--border);
    border-radius: var(--radius-sm);
    background: var(--bg);
  }

  .model-summary {
    list-style: none;
    min-height: 44px;
    padding: 10px 12px;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    font-size: 0.9rem;
  }

  .model-summary:hover { background: var(--surface-alt); }

  .model-body {
    padding: 10px 12px 14px;
    border-top: 1px solid var(--border);
    font-size: 0.9rem;
    display: flex;
    flex-direction: column;
    gap: 8px;
  }

  .empty-state {
    padding: 24px 16px;
    border: 1px dashed var(--border-strong);
    border-radius: var(--radius-sm);
    text-align: center;
    color: var(--muted);
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 10px;
  }

  .site-footer {
    margin-top: 26px;
    padding-top: 14px;
    border-top: 1px solid var(--border);
    color: var(--muted);
    font-size: 0.84rem;
  }

  @media (max-width: 960px) {
    .funnel-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .workbench { grid-template-columns: 1fr; }
    .task-list { max-height: 300px; }
  }

  @media (max-width: 540px) {
    .funnel-grid { grid-template-columns: 1fr; }
    .filter-row { grid-template-columns: 1fr; }
    .page-shell { padding: 14px 12px 28px; }
    .inspector { padding: 14px; }
  }

  @media (prefers-reduced-motion: reduce) {
    *, *::before, *::after { transition: none !important; animation: none !important; }
  }
</style>
</head>
<body>
<a class="skip-link" href="#main-inspector">Skip to task inspector</a>

<div class="page-shell">
  <header class="site-header">
    <div class="header-copy">
      <h1>TeXGraph-RAG Dataset Explorer</h1>
      <p class="subtitle">
        Human-readable browser for the TeXpert benchmark (440 tasks, 9 LLM evaluations) and our 20 hand-authored Case 2 tasks, showing how raw LaTeX prompts map to package constraints and compiler failures.
      </p>
    </div>
    <div class="header-actions">
      <input id="jsonl-upload" class="sr-only" type="file" accept=".jsonl" multiple>
      <label class="file-label" for="jsonl-upload" title="Optional: load any texpert_results_*.jsonl file to inspect full LLM-generated LaTeX code">
        Load LLM Code JSONL
      </label>
      <button id="theme-toggle" class="btn" type="button" aria-pressed="false">
        Switch to Dark Mode
      </button>
      <span id="upload-status" class="subtitle" role="status" aria-live="polite"></span>
    </div>
  </header>

  <section class="funnel-section" aria-label="Dataset pipeline stages">
    <p class="funnel-heading">Pipeline Data Funnel (Click a stage to filter)</p>
    <div class="funnel-grid">
      <button id="stage-all" class="funnel-btn" type="button" aria-pressed="true">
        <span class="funnel-num" id="stat-total">0</span>
        <span class="funnel-label">TeXpert Benchmark Tasks</span>
        <span class="funnel-sub" id="stat-splits">Loading split counts...</span>
      </button>
      <button id="stage-compile" class="funnel-btn" type="button" aria-pressed="false">
        <span class="funnel-num" id="stat-compile">0</span>
        <span class="funnel-label">Reference Compiles (TeX Live 2023)</span>
        <span class="funnel-sub">Eligible references under pdflatex</span>
      </button>
      <button id="stage-graph" class="funnel-btn" type="button" aria-pressed="false">
        <span class="funnel-num" id="stat-graph">0</span>
        <span class="funnel-label">Covered by 61-Pkg Graph</span>
        <span class="funnel-sub" id="stat-graph-pct">All packages inside graph</span>
      </button>
      <button id="stage-hw" class="funnel-btn" type="button" aria-pressed="false">
        <span class="funnel-num" id="stat-hw">0</span>
        <span class="funnel-label">Case 2 Hand-Authored Tasks</span>
        <span class="funnel-sub">Modified prompts with explicit checks</span>
      </button>
    </div>
  </section>

  <div id="loading-banner" class="status-banner" role="status">
    Loading embedded dataset (decompressing TeXpert tasks, package features, and 3,960 model results)...
  </div>

  <div id="error-banner" class="status-banner error" role="alert" hidden>
    <strong>Could not unpack embedded dataset.</strong>
    <span id="error-detail">Your browser may not support native gzip DecompressionStream.</span>
  </div>

  <div id="workbench" class="workbench" hidden>
    <nav class="sidebar" aria-label="Task filter and browser">
      <div class="field-group">
        <label for="search-input">Search ID, prompt, package, or command</label>
        <input id="search-input" class="field-input" type="search" placeholder="e.g. fancyhdr, 499898CD, tabular">
      </div>

      <div class="filter-row">
        <div class="field-group">
          <label for="split-select">Difficulty split</label>
          <select id="split-select" class="field-select">
            <option value="ALL">All splits</option>
            <option value="Simple">Simple</option>
            <option value="Average">Average</option>
            <option value="Hard">Hard</option>
          </select>
        </div>

        <div class="field-group">
          <label for="outcome-select">Outcome filter</label>
          <select id="outcome-select" class="field-select">
            <option value="ALL">Any outcome</option>
            <option value="FAIL_ANY">At least 1 LLM fails</option>
            <option value="FAIL_ALL">All 9 LLMs fail</option>
            <option value="FAIL_PKG">Has Package Error</option>
            <option value="REF_FAIL">Reference fails compile</option>
          </select>
        </div>
      </div>

      <div class="list-meta">
        <span id="list-count">0 tasks</span>
        <button id="reset-filters-btn" class="link-btn" type="button">Reset filters</button>
      </div>

      <div id="list-empty" class="empty-state" hidden>
        <p style="margin:0;">No tasks match the current search and filters.</p>
        <button id="empty-reset-btn" class="btn" type="button">Reset all filters</button>
      </div>

      <ul id="task-list" class="task-list" aria-label="Filtered task list"></ul>
    </nav>

    <main id="main-inspector" class="inspector" tabindex="-1">
      <div id="inspector-empty" class="empty-state" hidden>
        <p style="margin:0;">Select a task from the list to inspect its prompt, graph constraints, and model evaluations.</p>
      </div>

      <div id="inspector-content">
        <div class="inspector-head">
          <div>
            <h2 id="detail-title">Task ID</h2>
            <div id="detail-badges" class="badge-row"></div>
          </div>
          <div id="detail-actions" class="header-actions"></div>
        </div>

        <section class="section-block" aria-labelledby="heading-prompt">
          <h3 id="heading-prompt">1. Natural Language Prompt</h3>
          <p id="detail-prompt" class="prompt-box"></p>
        </section>

        <section class="section-block" aria-labelledby="heading-constraints">
          <div class="section-bar">
            <h3 id="heading-constraints">2. Extracted Constraints &amp; Graph Coverage</h3>
            <button id="toggle-cmds-btn" class="link-btn" type="button" hidden>Show all commands</button>
          </div>
          <div id="detail-constraints"></div>
        </section>

        <section class="section-block" aria-labelledby="heading-code">
          <div class="section-bar">
            <h3 id="heading-code">3. Reference LaTeX Code</h3>
            <button id="copy-code-btn" class="btn" type="button">Copy LaTeX</button>
          </div>
          <pre class="code-wrap"><code id="detail-code"></code></pre>
        </section>

        <section id="models-section" class="section-block" aria-labelledby="heading-models">
          <div class="section-bar">
            <h3 id="heading-models">4. TeXpert 9-Model Evaluation Results</h3>
            <div class="model-filters" role="group" aria-label="Filter model results">
              <button class="pill-btn" type="button" data-mfilter="ALL" aria-pressed="true">All (9)</button>
              <button class="pill-btn" type="button" data-mfilter="FAIL" aria-pressed="false">Failed only</button>
              <button class="pill-btn" type="button" data-mfilter="PASS" aria-pressed="false">Passed only</button>
            </div>
          </div>
          <p id="models-summary" class="subtitle"></p>
          <div id="models-list" class="model-list"></div>
        </section>
      </div>
    </main>
  </div>

  <footer class="site-footer">
    <p style="margin:0;">
      Generated strictly from workspace files: TeXpert_Dataset.xlsx (440 tasks), compiled_texpert.jsonl (TeX Live 2023), task_features.jsonl (245 eligible tasks), coverage.json (61 packages), tasks_handwritten_v1.jsonl (20 Case 2 tasks), and 27 model evaluation files from knowledge-verse-ai/TeXpert.
    </p>
  </footer>
</div>

<script>
(function () {
  const PAYLOAD_B64 = "__PAYLOAD_B64__";

  const state = {
    data: null,
    scope: "all",       // "all" | "compile" | "graph" | "hw"
    split: "ALL",
    outcome: "ALL",
    query: "",
    selectedId: null,
    modelFilter: "ALL",
    showAllCmds: false,
    extraLlmCode: {}    // optional user-loaded full LLM code keyed by `${id}|${model}`
  };

  const els = {
    html: document.documentElement,
    themeToggle: document.getElementById("theme-toggle"),
    jsonlUpload: document.getElementById("jsonl-upload"),
    uploadStatus: document.getElementById("upload-status"),
    loading: document.getElementById("loading-banner"),
    error: document.getElementById("error-banner"),
    errorDetail: document.getElementById("error-detail"),
    workbench: document.getElementById("workbench"),
    stageAll: document.getElementById("stage-all"),
    stageCompile: document.getElementById("stage-compile"),
    stageGraph: document.getElementById("stage-graph"),
    stageHw: document.getElementById("stage-hw"),
    statTotal: document.getElementById("stat-total"),
    statSplits: document.getElementById("stat-splits"),
    statCompile: document.getElementById("stat-compile"),
    statGraph: document.getElementById("stat-graph"),
    statGraphPct: document.getElementById("stat-graph-pct"),
    statHw: document.getElementById("stat-hw"),
    searchInput: document.getElementById("search-input"),
    splitSelect: document.getElementById("split-select"),
    outcomeSelect: document.getElementById("outcome-select"),
    listCount: document.getElementById("list-count"),
    resetBtn: document.getElementById("reset-filters-btn"),
    emptyResetBtn: document.getElementById("empty-reset-btn"),
    listEmpty: document.getElementById("list-empty"),
    taskList: document.getElementById("task-list"),
    inspectorEmpty: document.getElementById("inspector-empty"),
    inspectorContent: document.getElementById("inspector-content"),
    detailTitle: document.getElementById("detail-title"),
    detailBadges: document.getElementById("detail-badges"),
    detailActions: document.getElementById("detail-actions"),
    detailPrompt: document.getElementById("detail-prompt"),
    detailConstraints: document.getElementById("detail-constraints"),
    toggleCmdsBtn: document.getElementById("toggle-cmds-btn"),
    detailCode: document.getElementById("detail-code"),
    copyCodeBtn: document.getElementById("copy-code-btn"),
    modelsSection: document.getElementById("models-section"),
    modelsSummary: document.getElementById("models-summary"),
    modelsList: document.getElementById("models-list"),
    modelFilterBtns: Array.from(document.querySelectorAll("[data-mfilter]"))
  };

  function el(tag, attrs, text) {
    const node = document.createElement(tag);
    if (attrs) {
      for (const [k, v] of Object.entries(attrs)) {
        if (k === "className") node.className = v;
        else if (v !== null && v !== undefined) node.setAttribute(k, v);
      }
    }
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  async function unpackPayload(b64) {
    if (typeof DecompressionStream === "undefined") {
      throw new Error("DecompressionStream API is unavailable in this browser.");
    }
    const bin = atob(b64);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
    const text = await new Response(stream).text();
    return JSON.parse(text);
  }

  function toggleTheme() {
    const next = els.html.getAttribute("data-theme") === "dark" ? "light" : "dark";
    els.html.setAttribute("data-theme", next);
    const isDark = next === "dark";
    els.themeToggle.setAttribute("aria-pressed", String(isDark));
    els.themeToggle.textContent = isDark ? "Switch to Light Mode" : "Switch to Dark Mode";
  }

  function setScope(scope) {
    state.scope = scope;
    els.stageAll.setAttribute("aria-pressed", String(scope === "all"));
    els.stageCompile.setAttribute("aria-pressed", String(scope === "compile"));
    els.stageGraph.setAttribute("aria-pressed", String(scope === "graph"));
    els.stageHw.setAttribute("aria-pressed", String(scope === "hw"));
    const isHw = scope === "hw";
    els.splitSelect.disabled = isHw;
    els.outcomeSelect.disabled = isHw;
    renderList();
  }

  function resetAllFilters() {
    state.query = "";
    state.split = "ALL";
    state.outcome = "ALL";
    els.searchInput.value = "";
    els.splitSelect.value = "ALL";
    els.outcomeSelect.value = "ALL";
    setScope("all");
  }

  function getFilteredItems() {
    const q = state.query.trim().toLowerCase();
    if (state.scope === "hw") {
      return state.data.hw
        .map((h) => ({ kind: "hw", item: h }))
        .filter(({ item }) => {
          if (!q) return true;
          const hay = [item.id, item.orig_id, item.instruction, item.notes, item.transform].join(" ").toLowerCase();
          return hay.includes(q);
        });
    }

    return state.data.tasks
      .filter((t) => {
        if (state.scope === "compile" && !t.ok) return false;
        if (state.scope === "graph" && !(t.ok && t.in61)) return false;
        if (state.split !== "ALL" && t.cls !== state.split) return false;

        const mres = state.data.res[t.id] || [];
        if (state.outcome === "FAIL_ANY" && !mres.some((r) => !r.ok)) return false;
        if (state.outcome === "FAIL_ALL" && !(mres.length > 0 && mres.every((r) => !r.ok))) return false;
        if (state.outcome === "FAIL_PKG" && !mres.some((r) => !r.ok && (r.et || "").toLowerCase().includes("package"))) return false;
        if (state.outcome === "REF_FAIL" && t.ok) return false;

        if (q) {
          const hay = [
            t.id, t.cls, t.instr, t.src, t.doc || "",
            ...(t.pkgs || []), ...(t.envs || []), ...(t.cmds || [])
          ].join(" ").toLowerCase();
          if (!hay.includes(q)) return false;
        }
        return true;
      })
      .map((t) => ({ kind: "texpert", item: t }));
  }

  function renderStats() {
    const tasks = state.data.tasks;
    const hw = state.data.hw;
    const sCount = tasks.filter((t) => t.cls === "Simple").length;
    const aCount = tasks.filter((t) => t.cls === "Average").length;
    const hCount = tasks.filter((t) => t.cls === "Hard").length;
    const cCount = tasks.filter((t) => t.ok).length;
    const gCount = tasks.filter((t) => t.ok && t.in61).length;
    const pct = cCount ? ((gCount / cCount) * 100).toFixed(1) : "0.0";

    els.statTotal.textContent = String(tasks.length);
    els.statSplits.textContent = `${sCount} Simple, ${aCount} Average, ${hCount} Hard`;
    els.statCompile.textContent = String(cCount);
    els.statGraph.textContent = String(gCount);
    els.statGraphPct.textContent = `${pct}% of ${cCount} compiled tasks`;
    els.statHw.textContent = String(hw.length);
  }

  function renderList() {
    const items = getFilteredItems();
    els.listCount.textContent = `${items.length} task${items.length === 1 ? "" : "s"}`;
    els.taskList.textContent = "";

    if (items.length === 0) {
      els.listEmpty.hidden = false;
      els.inspectorEmpty.hidden = false;
      els.inspectorContent.hidden = true;
      return;
    }

    els.listEmpty.hidden = true;
    els.inspectorEmpty.hidden = true;
    els.inspectorContent.hidden = false;

    const exists = items.some((x) => x.item.id === state.selectedId);
    if (!exists) {
      state.selectedId = items[0].item.id;
      state.showAllCmds = false;
    }

    const frag = document.createDocumentFragment();
    for (const entry of items) {
      const { kind, item } = entry;
      const li = document.createElement("li");
      const btn = el("button", {
        type: "button",
        className: "task-item-btn",
        "aria-current": String(item.id === state.selectedId)
      });

      const top = el("div", { className: "task-item-top" });
      top.appendChild(el("span", { className: "task-id" }, item.id));

      if (kind === "hw") {
        top.appendChild(el("span", { className: "badge" }, item.transform || "Case 2"));
      } else {
        const mres = state.data.res[item.id] || [];
        const passN = mres.filter((r) => r.ok).length;
        const metaTxt = `${item.cls} · ${passN}/${mres.length} LLMs`;
        top.appendChild(el("span", { className: "badge" }, metaTxt));
      }

      const preview = el("div", { className: "task-preview" }, item.instruction || item.instr);
      btn.appendChild(top);
      btn.appendChild(preview);

      btn.addEventListener("click", () => {
        state.selectedId = item.id;
        state.showAllCmds = false;
        renderList();
        renderDetail(entry);
      });

      li.appendChild(btn);
      frag.appendChild(li);
    }
    els.taskList.appendChild(frag);

    const active = items.find((x) => x.item.id === state.selectedId) || items[0];
    renderDetail(active);
  }

  function renderDetail(entry) {
    const { kind, item } = entry;
    els.detailBadges.textContent = "";
    els.detailActions.textContent = "";
    els.detailConstraints.textContent = "";
    els.toggleCmdsBtn.hidden = true;

    if (kind === "hw") {
      els.detailTitle.textContent = `${item.id} (Case 2 Hand-Authored)`;
      els.detailBadges.appendChild(el("span", { className: "badge badge-pass" }, "Compile-Verified (TeX Live 2023)"));
      els.detailBadges.appendChild(el("span", { className: "badge" }, `Transform: ${item.transform}`));
      if (item.orig_id) {
        const jumpBtn = el("button", { type: "button", className: "btn" }, `Open Original (${item.orig_id})`);
        jumpBtn.addEventListener("click", () => {
          state.selectedId = item.orig_id;
          setScope("all");
        });
        els.detailActions.appendChild(jumpBtn);
      }

      els.detailPrompt.textContent = item.instruction;
      els.detailCode.textContent = item.reference_code;

      const grid = el("div", { className: "constraint-grid" });
      const c1 = el("div", { className: "constraint-card" });
      c1.appendChild(el("div", { className: "constraint-label" }, "Modification Notes"));
      c1.appendChild(el("p", { style: "margin:0;font-size:0.9rem;" }, item.notes || "None"));
      grid.appendChild(c1);

      const c2 = el("div", { className: "constraint-card" });
      c2.appendChild(el("div", { className: "constraint-label" }, `Deterministic Checks (${(item.checks || []).length})`));
      const chips = el("div", { className: "chip-list" });
      for (const chk of item.checks || []) {
        const val = chk.name || chk.text || JSON.stringify(chk);
        chips.appendChild(el("span", { className: "mono-chip" }, `${chk.type}: ${val}`));
      }
      c2.appendChild(chips);
      grid.appendChild(c2);
      els.detailConstraints.appendChild(grid);

      els.modelsSection.hidden = true;
      return;
    }

    // TeXpert benchmark task
    els.detailTitle.textContent = `${item.id} (TeXpert ${item.cls})`;
    els.detailBadges.appendChild(el("span", { className: "badge" }, `Split: ${item.cls}`));
    els.detailBadges.appendChild(el("span", { className: "badge" }, `Reference Source: ${item.src || "Unknown"}`));
    els.detailBadges.appendChild(
      el(
        "span",
        { className: `badge ${item.ok ? "badge-pass" : "badge-fail"}` },
        item.ok ? "Compiles (pdflatex OK)" : "Reference Compile Failed"
      )
    );
    if (item.ok) {
      els.detailBadges.appendChild(
        el(
          "span",
          { className: `badge ${item.in61 ? "badge-pass" : "badge-warn"}` },
          item.in61 ? "Covered by 61-Pkg Graph" : "Uses External Package(s)"
        )
      );
    }

    els.detailPrompt.textContent = item.instr;
    els.detailCode.textContent = item.code;

    if (!item.ok) {
      const warnBox = el("div", { className: "constraint-card" });
      warnBox.appendChild(el("div", { className: "constraint-label" }, "TeX Live 2023 Compile Failure Reason"));
      warnBox.appendChild(
        el(
          "p",
          { style: "margin:0;font-family:var(--font-mono);font-size:0.84rem;" },
          item.err || "Not eligible / compile failed in compiled_texpert.jsonl"
        )
      );
      els.detailConstraints.appendChild(warnBox);
    } else {
      const pkg61Set = new Set(state.data.pkg61);
      const grid = el("div", { className: "constraint-grid" });

      const cardDoc = el("div", { className: "constraint-card" });
      cardDoc.appendChild(el("div", { className: "constraint-label" }, "Document Class & Environments"));
      const envChips = el("div", { className: "chip-list" });
      envChips.appendChild(el("span", { className: "mono-chip" }, `\\documentclass{${item.doc || "unknown"}}`));
      for (const e of item.envs || []) {
        envChips.appendChild(el("span", { className: "mono-chip" }, e));
      }
      cardDoc.appendChild(envChips);
      grid.appendChild(cardDoc);

      const cardPkg = el("div", { className: "constraint-card" });
      cardPkg.appendChild(el("div", { className: "constraint-label" }, `Packages Used (${(item.pkgs || []).length})`));
      const pkgChips = el("div", { className: "chip-list" });
      if (!item.pkgs || item.pkgs.length === 0) {
        pkgChips.appendChild(el("span", { className: "subtitle" }, "None (core LaTeX only)"));
      } else {
        for (const p of item.pkgs) {
          const inside = pkg61Set.has(p);
          pkgChips.appendChild(
            el(
              "span",
              { className: `badge ${inside ? "badge-pass" : "badge-warn"}` },
              `${p} (${inside ? "in-61" : "external"})`
            )
          );
        }
      }
      cardPkg.appendChild(pkgChips);
      grid.appendChild(cardPkg);

      const cardCmd = el("div", { className: "constraint-card" });
      const cmds = item.cmds || [];
      cardCmd.appendChild(el("div", { className: "constraint-label" }, `Atomic Commands (${cmds.length})`));
      const cmdChips = el("div", { className: "chip-list" });
      const limit = state.showAllCmds ? cmds.length : 18;
      for (const c of cmds.slice(0, limit)) {
        cmdChips.appendChild(el("span", { className: "mono-chip" }, c));
      }
      cardCmd.appendChild(cmdChips);
      grid.appendChild(cardCmd);

      if (cmds.length > 18) {
        els.toggleCmdsBtn.hidden = false;
        els.toggleCmdsBtn.textContent = state.showAllCmds ? "Show fewer commands" : `Show all ${cmds.length} commands`;
      }

      els.detailConstraints.appendChild(grid);
    }

    els.modelsSection.hidden = false;
    renderModelResults(item);
  }

  function renderModelResults(task) {
    const allRes = state.data.res[task.id] || [];
    const passCount = allRes.filter((r) => r.ok).length;
    const failCount = allRes.length - passCount;
    els.modelsSummary.textContent = `${passCount} passed, ${failCount} failed out of ${allRes.length} evaluated LLMs.`;

    const filtered = allRes.filter((r) => {
      if (state.modelFilter === "PASS") return r.ok;
      if (state.modelFilter === "FAIL") return !r.ok;
      return true;
    });

    els.modelsList.textContent = "";
    if (filtered.length === 0) {
      const empty = el("div", { className: "empty-state" });
      empty.appendChild(el("p", { style: "margin:0;" }, "No model evaluations match the selected filter for this task."));
      els.modelsList.appendChild(empty);
      return;
    }

    const frag = document.createDocumentFragment();
    for (const r of filtered) {
      const det = el("details", { className: "model-details" });
      if (!r.ok && filtered.length <= 4) det.setAttribute("open", "");

      const sum = el("summary", { className: "model-summary" });
      sum.appendChild(el("strong", null, r.m));

      const right = el("span", { className: "badge-row" });
      if (!r.ok && r.et) {
        right.appendChild(el("span", { className: "badge badge-warn" }, r.et));
      }
      right.appendChild(
        el(
          "span",
          { className: `badge ${r.ok ? "badge-pass" : "badge-fail"}` },
          r.ok ? "PASS: Success" : "FAIL"
        )
      );
      sum.appendChild(right);
      det.appendChild(sum);

      const body = el("div", { className: "model-body" });
      if (r.ok) {
        body.appendChild(el("p", { style: "margin:0;" }, "Judge verdict: Success (no errors reported)."));
      } else {
        body.appendChild(
          el("p", { style: "margin:0;" }, r.ed || "No detailed error description recorded for this failure.")
        );
      }

      const fullCode = state.extraLlmCode[`${task.id}|${r.m}`];
      if (fullCode) {
        body.appendChild(el("div", { className: "constraint-label" }, "Loaded LLM LaTeX Output"));
        const pre = el("pre", { className: "code-wrap" });
        pre.appendChild(el("code", null, fullCode));
        body.appendChild(pre);
      }
      det.appendChild(body);
      frag.appendChild(det);
    }
    els.modelsList.appendChild(frag);
  }

  function wireEvents() {
    els.themeToggle.addEventListener("click", toggleTheme);
    els.stageAll.addEventListener("click", () => setScope("all"));
    els.stageCompile.addEventListener("click", () => setScope("compile"));
    els.stageGraph.addEventListener("click", () => setScope("graph"));
    els.stageHw.addEventListener("click", () => setScope("hw"));

    els.searchInput.addEventListener("input", (e) => {
      state.query = e.target.value;
      renderList();
    });
    els.splitSelect.addEventListener("change", (e) => {
      state.split = e.target.value;
      renderList();
    });
    els.outcomeSelect.addEventListener("change", (e) => {
      state.outcome = e.target.value;
      renderList();
    });

    els.resetBtn.addEventListener("click", resetAllFilters);
    els.emptyResetBtn.addEventListener("click", resetAllFilters);

    els.toggleCmdsBtn.addEventListener("click", () => {
      state.showAllCmds = !state.showAllCmds;
      const current = getFilteredItems().find((x) => x.item.id === state.selectedId);
      if (current) renderDetail(current);
    });

    els.copyCodeBtn.addEventListener("click", async () => {
      const code = els.detailCode.textContent || "";
      try {
        if (navigator.clipboard && navigator.clipboard.writeText) {
          await navigator.clipboard.writeText(code);
        } else {
          const ta = document.createElement("textarea");
          ta.value = code;
          document.body.appendChild(ta);
          ta.select();
          document.execCommand("copy");
          document.body.removeChild(ta);
        }
        els.copyCodeBtn.textContent = "Copied";
        setTimeout(() => { els.copyCodeBtn.textContent = "Copy LaTeX"; }, 1600);
      } catch (err) {
        els.copyCodeBtn.textContent = "Copy failed";
        setTimeout(() => { els.copyCodeBtn.textContent = "Copy LaTeX"; }, 1600);
      }
    });

    for (const btn of els.modelFilterBtns) {
      btn.addEventListener("click", () => {
        state.modelFilter = btn.getAttribute("data-mfilter");
        for (const b of els.modelFilterBtns) {
          b.setAttribute("aria-pressed", String(b === btn));
        }
        const current = getFilteredItems().find((x) => x.item.id === state.selectedId);
        if (current && current.kind === "texpert") renderModelResults(current.item);
      });
    }

    els.jsonlUpload.addEventListener("change", async (e) => {
      const files = Array.from(e.target.files || []);
      if (!files.length) return;
      let loaded = 0;
      try {
        for (const file of files) {
          const text = await file.text();
          for (const line of text.split(/\r?\n/)) {
            if (!line.trim()) continue;
            const rec = JSON.parse(line);
            if (rec.id && rec.model && rec.llm_latex_code !== undefined) {
              state.extraLlmCode[`${rec.id}|${rec.model}`] = rec.llm_latex_code;
              loaded++;
            }
          }
        }
        const current = getFilteredItems().find((x) => x.item.id === state.selectedId);
        if (current && current.kind === "texpert") renderModelResults(current.item);
        els.uploadStatus.textContent = `Loaded LLM code for ${loaded} rows.`;
      } catch (err) {
        els.uploadStatus.textContent = `Failed to parse JSONL: ${err && err.message ? err.message : String(err)}`;
      }
    });
  }

  async function init() {
    wireEvents();
    try {
      state.data = await unpackPayload(PAYLOAD_B64);
      els.loading.hidden = true;
      els.workbench.hidden = false;
      renderStats();
      renderList();
    } catch (err) {
      els.loading.hidden = true;
      els.error.hidden = false;
      els.errorDetail.textContent = err && err.message ? err.message : String(err);
    }
  }

  init();
})();
</script>
</body>
</html>
"""


def main():
    payload = load_dataset_payload()
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    b64 = base64.b64encode(gzip.compress(raw, compresslevel=9)).decode("ascii")
    html = HTML_TEMPLATE.replace("__PAYLOAD_B64__", b64)

    os.makedirs(os.path.dirname(OUT_HTML), exist_ok=True)
    with open(OUT_HTML, "w", encoding="utf-8", newline="\n") as f:
        f.write(html)

    size = os.path.getsize(OUT_HTML)
    assert size < MAX_BYTES, f"{OUT_HTML} exceeded 1 MB limit: {size} bytes"
    print(f"Wrote {OUT_HTML}: {size} bytes ({len(payload['tasks'])} tasks, {len(payload['hw'])} hw)")


if __name__ == "__main__":
    main()
