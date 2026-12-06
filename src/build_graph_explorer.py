"""Build a self-contained offline HTML graph explorer for TeXGraph-RAG.

Reads real data from:
- data/graph_candidates_v3.jsonl (7,842 nodes, 18,286 edges)
- data/conflict_mining_003.jsonl (3,721 compile tests -> 8 load-time errors)
- data/packages.txt (61 core target packages)

Outputs human-side/graph_explorer.html (strictly under 1 MB).
"""

import base64
import gzip
import json
import os

OUT_HTML = os.path.join("human-side", "graph_explorer.html")
MAX_BYTES = 1_000_000


def load_graph_payload():
    """Load graph_candidates_v3.jsonl, conflict_mining_003.jsonl, and packages.txt."""
    with open(os.path.join("data", "packages.txt"), encoding="utf-8") as f:
        pkgs61 = sorted(line.strip() for line in f if line.strip())

    file_list = []
    file_idx = {}

    def fidx(ev):
        if not ev:
            return None
        fn = ev.get("file")
        if fn not in file_idx:
            file_idx[fn] = len(file_list)
            file_list.append(fn)
        return [file_idx[fn], ev.get("line")]

    node_idx = {}
    nodes = []
    raw_edges = []

    with open(os.path.join("data", "graph_candidates_v3.jsonl"), encoding="utf-8") as f:
        for line in f:
            rec = json.loads(line)
            if rec.get("type") == "NODE":
                nid = rec["id"]
                if nid not in node_idx:
                    node_idx[nid] = len(nodes)
                    nodes.append([nid, rec["node_type"], fidx(rec.get("evidence"))])
            else:
                raw_edges.append(rec)

    edges = []
    for rec in raw_edges:
        src = rec.get("src")
        dst = rec.get("dst")
        et = rec.get("edge_type")
        if src is not None and src not in node_idx:
            node_idx[src] = len(nodes)
            nodes.append([src, "EXT_PKG", None])
        if dst is not None and dst not in node_idx:
            node_idx[dst] = len(nodes)
            nodes.append([dst, "EXT_PKG", None])

        s_i = node_idx[src] if src is not None else None
        d_i = node_idx[dst] if dst is not None else None
        edges.append([s_i, d_i, et, rec.get("condition"), fidx(rec.get("evidence")), rec.get("args")])

    cm_total = 0
    cm_ok = 0
    cm_errors = []
    with open(os.path.join("data", "conflict_mining_003.jsonl"), encoding="utf-8") as f:
        for line in f:
            rec = json.loads(line)
            cm_total += 1
            if rec.get("status") == "ok":
                cm_ok += 1
            else:
                cm_errors.append(
                    {
                        "id": rec.get("id"),
                        "order": rec.get("order", []),
                        "error": rec.get("error", ""),
                    }
                )

    # Derive explicit compile-mined conflict/order rules documented in STATUS.md / notes/003-conflict-mining.md
    compile_rules = [
        {
            "src": "algorithm",
            "dst": "algorithm2e",
            "type": "CONFLICTS_WITH",
            "reason": "Both define \\algorithm and \\listofalgorithms (T_algorithm+algorithm2e, T_algorithm2e+algorithm).",
        },
        {
            "src": "algorithmic",
            "dst": "algpseudocode",
            "type": "CONFLICTS_WITH",
            "reason": "Both define \\algorithmic / \\algorithmicindent (T_algorithmic+algpseudocode, T_algpseudocode+algorithmic).",
        },
        {
            "src": "amsmath",
            "dst": "cleveref",
            "type": "LOAD_BEFORE",
            "reason": "Package cleveref Error: cleveref must be loaded after amsmath! (also triggered via mathtools and glossaries).",
        },
        {
            "src": "hyperref",
            "dst": "cleveref",
            "type": "LOAD_BEFORE",
            "reason": "Package cleveref Error: cleveref must be loaded after hyperref! (T_cleveref+hyperref).",
        },
    ]

    return {
        "files": file_list,
        "nodes": nodes,
        "edges": edges,
        "pkgs61": pkgs61,
        "cm": {"total": cm_total, "ok": cm_ok, "errors": cm_errors},
        "rules": compile_rules,
    }


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>TeXGraph-RAG Constraint Graph Explorer</title>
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
    --pkg-fill: #FDF2F4;
    --pkg-stroke: #9F1239;
    --cmd-fill: #F3EFE7;
    --cmd-stroke: #57534E;
    --cls-fill: #FFFBEB;
    --cls-stroke: #92400E;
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
    --pkg-fill: #2E1A1F;
    --pkg-stroke: #FB7185;
    --cmd-fill: #272420;
    --cmd-stroke: #B8B2A6;
    --cls-fill: #2A2416;
    --cls-stroke: #FDE68A;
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

  a[href], button, summary, select, [role="button"] { cursor: pointer; }
  button:disabled, select:disabled { cursor: not-allowed; opacity: 0.6; }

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

  .page-shell {
    max-width: 1380px;
    margin: 0 auto;
    padding: 20px 20px 36px;
  }

  .site-header {
    display: flex;
    flex-wrap: wrap;
    align-items: flex-start;
    justify-content: space-between;
    gap: 16px;
    padding-bottom: 18px;
    border-bottom: 2px solid var(--ink);
  }

  .header-copy { max-width: 840px; }

  h1 {
    margin: 0 0 6px;
    font-family: var(--font-serif);
    font-size: clamp(1.5rem, 2.5vw, 2.05rem);
    font-weight: 700;
    line-height: 1.2;
  }

  .subtitle {
    margin: 0;
    color: var(--muted);
    font-size: 0.95rem;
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
  .btn[aria-pressed="true"] {
    background: var(--accent);
    color: var(--accent-ink);
    border-color: var(--accent);
  }

  /* Summary strip */
  .summary-strip {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 10px;
    margin: 18px 0 18px;
  }

  .summary-item {
    padding: 12px 14px;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius-md);
  }

  .summary-num {
    display: block;
    font-family: var(--font-serif);
    font-size: 1.45rem;
    font-weight: 700;
    font-variant-numeric: tabular-nums;
    line-height: 1.15;
  }

  .summary-label {
    display: block;
    font-size: 0.86rem;
    font-weight: 700;
    margin-top: 2px;
  }

  .summary-sub {
    display: block;
    font-size: 0.8rem;
    color: var(--muted);
  }

  /* Mode Switch */
  .mode-bar {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    margin-bottom: 16px;
  }

  .mode-tabs {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }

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

  /* Workbench */
  .workbench {
    display: grid;
    grid-template-columns: 340px minmax(0, 1fr);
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

  .quick-chips {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }

  .chip-btn {
    min-height: 36px;
    padding: 4px 9px;
    border-radius: var(--radius-sm);
    border: 1px solid var(--border-strong);
    background: var(--bg);
    color: var(--ink);
    font-family: var(--font-mono);
    font-size: 0.8rem;
  }
  .chip-btn:hover { background: var(--surface-alt); }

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

  .node-list {
    list-style: none;
    margin: 0;
    padding: 0;
    max-height: 540px;
    overflow-y: auto;
    display: flex;
    flex-direction: column;
    gap: 6px;
  }

  .node-btn {
    width: 100%;
    text-align: left;
    min-height: 44px;
    padding: 8px 10px;
    border-radius: var(--radius-sm);
    border: 1px solid var(--border);
    background: var(--bg);
    color: var(--ink);
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
  }
  .node-btn:hover { background: var(--surface-alt); border-color: var(--border-strong); }
  .node-btn[aria-current="true"] {
    border: 2px solid var(--accent);
    background: var(--accent-soft);
  }

  .node-name {
    font-family: var(--font-mono);
    font-size: 0.86rem;
    font-weight: 700;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .badge {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    padding: 2px 8px;
    border-radius: var(--radius-sm);
    font-size: 0.78rem;
    font-weight: 700;
    border: 1px solid var(--border-strong);
    background: var(--surface-alt);
    color: var(--ink);
    flex-shrink: 0;
  }
  .badge-pass { color: var(--pass-ink); background: var(--pass-bg); border-color: var(--pass-ink); }
  .badge-fail { color: var(--fail-ink); background: var(--fail-bg); border-color: var(--fail-ink); }
  .badge-warn { color: var(--warn-ink); background: var(--warn-bg); border-color: var(--warn-ink); }

  /* Main Inspector */
  .main-panel {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius-md);
    box-shadow: var(--shadow-card);
    padding: 20px;
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: 18px;
  }

  .panel-head {
    display: flex;
    flex-wrap: wrap;
    align-items: flex-start;
    justify-content: space-between;
    gap: 12px;
    padding-bottom: 12px;
    border-bottom: 1px solid var(--border);
  }

  .panel-head h2 {
    margin: 0 0 6px;
    font-family: var(--font-serif);
    font-size: 1.38rem;
    line-height: 1.25;
  }

  .svg-frame {
    border: 1px solid var(--border);
    border-radius: var(--radius-sm);
    background: var(--bg);
    overflow-x: auto;
    padding: 8px;
  }

  svg.graph-svg {
    display: block;
    width: 100%;
    height: auto;
    min-width: 620px;
    max-height: 440px;
  }

  .svg-node { cursor: pointer; }
  .svg-node:hover rect { stroke-width: 2.5; }

  .legend-row {
    display: flex;
    flex-wrap: wrap;
    gap: 12px;
    font-size: 0.82rem;
    color: var(--muted);
  }

  .table-wrap {
    overflow-x: auto;
    border: 1px solid var(--border);
    border-radius: var(--radius-sm);
  }

  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.88rem;
  }

  th, td {
    text-align: left;
    padding: 9px 11px;
    border-bottom: 1px solid var(--border);
    vertical-align: top;
  }

  th {
    background: var(--surface-alt);
    font-weight: 700;
    font-size: 0.8rem;
    text-transform: uppercase;
    letter-spacing: 0.03em;
  }

  tr:last-child td { border-bottom: 0; }

  .mono { font-family: var(--font-mono); font-size: 0.84rem; }

  .jump-link-btn {
    min-height: 36px;
    padding: 4px 8px;
    border-radius: var(--radius-sm);
    border: 1px solid var(--border-strong);
    background: var(--bg);
    color: var(--ink);
    font-family: var(--font-mono);
    font-size: 0.82rem;
    font-weight: 700;
  }
  .jump-link-btn:hover { background: var(--surface-alt); border-color: var(--accent); }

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

  .note-box {
    padding: 12px 14px;
    border: 1px solid var(--border);
    border-radius: var(--radius-sm);
    background: var(--surface-alt);
    font-size: 0.88rem;
  }

  .site-footer {
    margin-top: 24px;
    padding-top: 14px;
    border-top: 1px solid var(--border);
    color: var(--muted);
    font-size: 0.84rem;
  }

  @media (max-width: 960px) {
    .summary-strip { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .workbench { grid-template-columns: 1fr; }
    .node-list { max-height: 280px; }
  }

  @media (max-width: 540px) {
    .summary-strip { grid-template-columns: 1fr; }
    .page-shell { padding: 14px 12px 28px; }
    .main-panel { padding: 14px; }
  }

  @media (prefers-reduced-motion: reduce) {
    *, *::before, *::after { transition: none !important; animation: none !important; }
  }
</style>
</head>
<body>
<a class="skip-link" href="#main-panel">Skip to graph view</a>

<div class="page-shell">
  <header class="site-header">
    <div class="header-copy">
      <h1>TeXGraph-RAG Constraint Graph Explorer</h1>
      <p class="subtitle">
        Interactive inspector for the LaTeX constraint graph built from TeXstudio .cwl files and pdflatex compile-time conflict mining. Click any package, command, or environment to trace its dependencies, load order, and conflicts.
      </p>
    </div>
    <div class="header-actions">
      <button id="theme-toggle" class="btn" type="button" aria-pressed="false">
        Switch to Dark Mode
      </button>
    </div>
  </header>

  <section class="summary-strip" aria-label="Graph inventory summary">
    <div class="summary-item">
      <span class="summary-num" id="sum-nodes">0</span>
      <span class="summary-label">Graph Nodes (v3)</span>
      <span class="summary-sub" id="sum-nodes-sub">Loading node types...</span>
    </div>
    <div class="summary-item">
      <span class="summary-num" id="sum-edges">0</span>
      <span class="summary-label">CWL Constraint Edges</span>
      <span class="summary-sub" id="sum-edges-sub">Loading edge types...</span>
    </div>
    <div class="summary-item">
      <span class="summary-num" id="sum-cm">0</span>
      <span class="summary-label">Compile Load Tests</span>
      <span class="summary-sub" id="sum-cm-sub">pdflatex TeX Live 2023</span>
    </div>
    <div class="summary-item">
      <span class="summary-num" id="sum-rules">0</span>
      <span class="summary-label">Mined Conflict &amp; Order Rules</span>
      <span class="summary-sub">CONFLICTS_WITH &amp; LOAD_BEFORE</span>
    </div>
  </section>

  <div id="loading-banner" class="status-banner" role="status">
    Loading embedded constraint graph (7,842 nodes, 18,286 edges, and compile-mined rules)...
  </div>

  <div id="error-banner" class="status-banner error" role="alert" hidden>
    <strong>Could not unpack embedded graph data.</strong>
    <span id="error-detail">DecompressionStream failed in this browser.</span>
  </div>

  <div id="app-body" hidden>
    <div class="mode-bar">
      <div class="mode-tabs" role="group" aria-label="Graph view mode">
        <button id="mode-backbone" class="btn" type="button" aria-pressed="true">
          1. Package Conflict &amp; Order Backbone
        </button>
        <button id="mode-ego" class="btn" type="button" aria-pressed="false">
          2. Command / Node Ego-Graph Inspector
        </button>
      </div>
      <div id="backbone-controls" class="mode-tabs" role="group" aria-label="Backbone scope">
        <button id="bb-rules" class="btn" type="button" aria-pressed="true">Conflict &amp; Order Subgraph</button>
        <button id="bb-deps" class="btn" type="button" aria-pressed="false">All Package REQUIRES_DEP Chains</button>
      </div>
    </div>

    <div class="workbench">
      <nav class="sidebar" aria-label="Node browser and search">
        <div class="field-group">
          <label for="node-search">Search command, package, environment, or class</label>
          <input id="node-search" class="field-input" type="search" placeholder="e.g. \cref, cleveref, \toprule, tikz">
        </div>

        <div class="field-group">
          <label for="type-filter">Node type</label>
          <select id="type-filter" class="field-select">
            <option value="ALL">All node types</option>
            <option value="PKG">PKG (Packages)</option>
            <option value="CMD">CMD (Commands)</option>
            <option value="ENV">ENV (Environments)</option>
            <option value="CLS">CLS (Document classes)</option>
            <option value="CORE">CORE (LaTeX core)</option>
            <option value="EXT_PKG">EXT_PKG (External refs)</option>
          </select>
        </div>

        <div class="field-group">
          <span style="font-size:0.82rem;font-weight:700;">Quick examples</span>
          <div class="quick-chips">
            <button class="chip-btn" type="button" data-jump="\cref">\cref</button>
            <button class="chip-btn" type="button" data-jump="cleveref">cleveref</button>
            <button class="chip-btn" type="button" data-jump="algorithm2e">algorithm2e</button>
            <button class="chip-btn" type="button" data-jump="\toprule">\toprule</button>
            <button class="chip-btn" type="button" data-jump="\includegraphics">\includegraphics</button>
            <button class="chip-btn" type="button" data-jump="\chapter">\chapter</button>
          </div>
        </div>

        <div class="list-meta">
          <span id="node-count">0 nodes</span>
          <button id="reset-btn" class="chip-btn" type="button">Reset</button>
        </div>

        <div id="node-empty" class="empty-state" hidden>
          <p style="margin:0;">No graph nodes match your search and type filter.</p>
          <button id="empty-reset-btn" class="btn" type="button">Reset filters</button>
        </div>

        <ul id="node-list" class="node-list" aria-label="Matching graph nodes"></ul>
      </nav>

      <main id="main-panel" class="main-panel" tabindex="-1">
        <section id="view-backbone" aria-labelledby="bb-heading">
          <div class="panel-head">
            <div>
              <h2 id="bb-heading">Package Conflict &amp; Load-Order Backbone</h2>
              <p id="bb-desc" class="subtitle">
                Shows packages involved in compile-verified conflicts, load-order constraints, and multi-hop REQUIRES_DEP chains. Click any node box to inspect its full CWL neighborhood.
              </p>
            </div>
          </div>

          <div class="svg-frame" style="margin-top:14px;">
            <svg id="bb-svg" class="graph-svg" viewBox="0 0 860 360" role="img" aria-label="Package dependency and conflict diagram"></svg>
          </div>

          <div class="legend-row" style="margin-top:10px;">
            <span><strong>Solid arrow (--&gt;):</strong> REQUIRES_DEP (.cwl)</span>
            <span><strong>Dashed red (&lt;-x-&gt;):</strong> CONFLICTS_WITH (compile-verified)</span>
            <span><strong>Accent arrow (==&gt;):</strong> LOAD_BEFORE (compile-verified)</span>
          </div>

          <div style="margin-top:16px;">
            <h3 style="margin:0 0 8px;font-size:1rem;">Compile-Mined Load Failures (8 / 3,721 pdflatex runs)</h3>
            <div class="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Test ID</th>
                    <th>Load Order</th>
                    <th>pdflatex Error</th>
                  </tr>
                </thead>
                <tbody id="cm-table-body"></tbody>
              </table>
            </div>
          </div>
        </section>

        <section id="view-ego" hidden aria-labelledby="ego-heading">
          <div class="panel-head">
            <div>
              <h2 id="ego-heading">Node Ego-Graph</h2>
              <div id="ego-badges" class="legend-row" style="margin-top:6px;"></div>
            </div>
            <button id="back-bb-btn" class="btn" type="button">Back to Backbone</button>
          </div>

          <div class="svg-frame" style="margin-top:14px;">
            <svg id="ego-svg" class="graph-svg" viewBox="0 0 860 340" role="img" aria-label="Selected node neighborhood graph"></svg>
          </div>

          <div id="ego-args-section" style="margin-top:16px;" hidden>
            <h3 style="margin:0 0 8px;font-size:1rem;">Argument Schemas (ARG_SCHEMA)</h3>
            <div id="ego-args-list" class="quick-chips"></div>
          </div>

          <div style="margin-top:16px;">
            <h3 id="ego-edges-title" style="margin:0 0 8px;font-size:1rem;">Connected Edges &amp; CWL Evidence</h3>
            <div class="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Direction</th>
                    <th>Edge Type</th>
                    <th>Connected Node</th>
                    <th>Condition</th>
                    <th>Evidence</th>
                  </tr>
                </thead>
                <tbody id="ego-edges-body"></tbody>
              </table>
            </div>
          </div>

          <div id="ego-rules-section" style="margin-top:16px;" hidden>
            <h3 style="margin:0 0 8px;font-size:1rem;">Compile-Mined Rules Involving This Package</h3>
            <div id="ego-rules-list"></div>
          </div>
        </section>

        <div class="note-box">
          <strong>Implementation honesty note:</strong> Most active retrieval uses <code>REQUIRES_PKG</code> edges (10,752 edges; 89.0% precision checked in STATUS.md). Multi-hop traversal, load-order sorting, and conflict pruning are modeled here and audited: known v3 edge caveats include <code>\chapter</code> having 3 <code>REQUIRES_CLS</code> edges to <code>LATEX_CORE</code> (not valid in <code>article</code>) and <code>\theHchapter</code> needing <code>hyperref</code>.
        </div>
      </main>
    </div>
  </div>

  <footer class="site-footer">
    <p style="margin:0;">
      Built strictly from workspace files: graph_candidates_v3.jsonl (7,842 nodes, 18,286 edges), conflict_mining_003.jsonl (3,721 load tests), and packages.txt (61 packages).
    </p>
  </footer>
</div>

<script>
(function () {
  const PAYLOAD_B64 = "__PAYLOAD_B64__";

  const state = {
    data: null,
    mode: "backbone",        // "backbone" | "ego"
    bbScope: "rules",        // "rules" | "deps"
    selectedIdx: null,
    query: "",
    nodeType: "ALL",
    outEdges: [],
    inEdges: [],
    nameToIdx: new Map()
  };

  const els = {
    html: document.documentElement,
    themeToggle: document.getElementById("theme-toggle"),
    loading: document.getElementById("loading-banner"),
    error: document.getElementById("error-banner"),
    errorDetail: document.getElementById("error-detail"),
    appBody: document.getElementById("app-body"),
    sumNodes: document.getElementById("sum-nodes"),
    sumNodesSub: document.getElementById("sum-nodes-sub"),
    sumEdges: document.getElementById("sum-edges"),
    sumEdgesSub: document.getElementById("sum-edges-sub"),
    sumCm: document.getElementById("sum-cm"),
    sumCmSub: document.getElementById("sum-cm-sub"),
    sumRules: document.getElementById("sum-rules"),
    modeBackbone: document.getElementById("mode-backbone"),
    modeEgo: document.getElementById("mode-ego"),
    bbControls: document.getElementById("backbone-controls"),
    bbRules: document.getElementById("bb-rules"),
    bbDeps: document.getElementById("bb-deps"),
    nodeSearch: document.getElementById("node-search"),
    typeFilter: document.getElementById("type-filter"),
    nodeCount: document.getElementById("node-count"),
    resetBtn: document.getElementById("reset-btn"),
    emptyResetBtn: document.getElementById("empty-reset-btn"),
    nodeEmpty: document.getElementById("node-empty"),
    nodeList: document.getElementById("node-list"),
    viewBackbone: document.getElementById("view-backbone"),
    viewEgo: document.getElementById("view-ego"),
    bbHeading: document.getElementById("bb-heading"),
    bbDesc: document.getElementById("bb-desc"),
    bbSvg: document.getElementById("bb-svg"),
    cmTableBody: document.getElementById("cm-table-body"),
    egoHeading: document.getElementById("ego-heading"),
    egoBadges: document.getElementById("ego-badges"),
    backBbBtn: document.getElementById("back-bb-btn"),
    egoSvg: document.getElementById("ego-svg"),
    egoArgsSection: document.getElementById("ego-args-section"),
    egoArgsList: document.getElementById("ego-args-list"),
    egoEdgesTitle: document.getElementById("ego-edges-title"),
    egoEdgesBody: document.getElementById("ego-edges-body"),
    egoRulesSection: document.getElementById("ego-rules-section"),
    egoRulesList: document.getElementById("ego-rules-list")
  };

  function el(tag, attrs, text) {
    const n = document.createElement(tag);
    if (attrs) {
      for (const [k, v] of Object.entries(attrs)) {
        if (k === "className") n.className = v;
        else if (v !== null && v !== undefined) n.setAttribute(k, v);
      }
    }
    if (text !== undefined && text !== null) n.textContent = String(text);
    return n;
  }

  function svgEl(tag, attrs, text) {
    const n = document.createElementNS("http://www.w3.org/2000/svg", tag);
    if (attrs) {
      for (const [k, v] of Object.entries(attrs)) {
        if (v !== null && v !== undefined) n.setAttribute(k, String(v));
      }
    }
    if (text !== undefined && text !== null) n.textContent = String(text);
    return n;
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

  function buildIndexes() {
    const { nodes, edges } = state.data;
    state.outEdges = Array.from({ length: nodes.length }, () => []);
    state.inEdges = Array.from({ length: nodes.length }, () => []);
    state.nameToIdx = new Map();

    nodes.forEach((n, idx) => {
      state.nameToIdx.set(n[0], idx);
    });
    edges.forEach((e, idx) => {
      const s = e[0];
      const d = e[1];
      if (s !== null) state.outEdges[s].push(idx);
      if (d !== null) state.inEdges[d].push(idx);
    });
  }

  function toggleTheme() {
    const next = els.html.getAttribute("data-theme") === "dark" ? "light" : "dark";
    els.html.setAttribute("data-theme", next);
    const isDark = next === "dark";
    els.themeToggle.setAttribute("aria-pressed", String(isDark));
    els.themeToggle.textContent = isDark ? "Switch to Light Mode" : "Switch to Dark Mode";
  }

  function formatEv(ev) {
    if (!ev) return "None";
    return `${state.data.files[ev[0]]}:${ev[1]}`;
  }

  function setMode(mode) {
    state.mode = mode;
    els.modeBackbone.setAttribute("aria-pressed", String(mode === "backbone"));
    els.modeEgo.setAttribute("aria-pressed", String(mode === "ego"));
    els.bbControls.hidden = mode !== "backbone";
    els.viewBackbone.hidden = mode !== "backbone";
    els.viewEgo.hidden = mode !== "ego";
    if (mode === "backbone") {
      renderBackbone();
    } else {
      if (state.selectedIdx === null) {
        state.selectedIdx = state.nameToIdx.get("cleveref") ?? 0;
      }
      renderEgo(state.selectedIdx);
    }
  }

  function selectNodeByName(name) {
    const idx = state.nameToIdx.get(name);
    if (idx !== undefined) {
      state.selectedIdx = idx;
      setMode("ego");
      renderNodeList();
    }
  }

  function selectNodeByIndex(idx) {
    state.selectedIdx = idx;
    setMode("ego");
    renderNodeList();
  }

  function renderSummary() {
    const { nodes, edges, cm, rules } = state.data;
    const nCounts = {};
    for (const n of nodes) nCounts[n[1]] = (nCounts[n[1]] || 0) + 1;
    const eCounts = {};
    for (const e of edges) eCounts[e[2]] = (eCounts[e[2]] || 0) + 1;

    els.sumNodes.textContent = String(nodes.length);
    els.sumNodesSub.textContent = `${nCounts.PKG || 0} PKG, ${nCounts.CMD || 0} CMD, ${nCounts.ENV || 0} ENV, ${nCounts.CLS || 0} CLS`;
    els.sumEdges.textContent = String(edges.length);
    els.sumEdgesSub.textContent = `${eCounts.REQUIRES_PKG || 0} REQUIRES_PKG, ${eCounts.ARG_SCHEMA || 0} ARG_SCHEMA, ${eCounts.REQUIRES_DEP || 0} DEP`;
    els.sumCm.textContent = String(cm.total);
    els.sumCmSub.textContent = `${cm.ok} passed, ${cm.errors.length} failed`;
    els.sumRules.textContent = String(rules.length);

    els.cmTableBody.textContent = "";
    for (const err of cm.errors) {
      const tr = document.createElement("tr");
      tr.appendChild(el("td", { className: "mono" }, err.id));
      const tdOrd = document.createElement("td");
      (err.order || []).forEach((pkgName, i) => {
        if (i > 0) tdOrd.appendChild(document.createTextNode(" -> "));
        const b = el("button", { type: "button", className: "jump-link-btn" }, pkgName);
        b.addEventListener("click", () => selectNodeByName(pkgName));
        tdOrd.appendChild(b);
      });
      tr.appendChild(tdOrd);
      tr.appendChild(el("td", { className: "mono" }, err.error));
      els.cmTableBody.appendChild(tr);
    }
  }

  function renderNodeList() {
    const q = state.query.trim().toLowerCase();
    const t = state.nodeType;
    const matches = [];

    state.data.nodes.forEach((n, idx) => {
      if (t !== "ALL" && n[1] !== t) return;
      if (q && !n[0].toLowerCase().includes(q)) return;
      matches.push(idx);
    });

    // Put PKG and exact/prefix matches first when browsing
    matches.sort((a, b) => {
      const na = state.data.nodes[a][0];
      const nb = state.data.nodes[b][0];
      if (q) {
        const qa = na.toLowerCase() === q ? 0 : (na.toLowerCase().startsWith(q) ? 1 : 2);
        const qb = nb.toLowerCase() === q ? 0 : (nb.toLowerCase().startsWith(q) ? 1 : 2);
        if (qa !== qb) return qa - qb;
      }
      const degA = state.outEdges[a].length + state.inEdges[a].length;
      const degB = state.outEdges[b].length + state.inEdges[b].length;
      return degB - degA;
    });

    els.nodeCount.textContent = `${matches.length} node${matches.length === 1 ? "" : "s"}`;
    els.nodeList.textContent = "";

    if (matches.length === 0) {
      els.nodeEmpty.hidden = false;
      return;
    }
    els.nodeEmpty.hidden = true;

    const shown = matches.slice(0, 150);
    const frag = document.createDocumentFragment();
    for (const idx of shown) {
      const n = state.data.nodes[idx];
      const li = document.createElement("li");
      const btn = el("button", {
        type: "button",
        className: "node-btn",
        "aria-current": String(idx === state.selectedIdx && state.mode === "ego")
      });
      btn.appendChild(el("span", { className: "node-name" }, n[0]));
      btn.appendChild(el("span", { className: "badge" }, n[1]));
      btn.addEventListener("click", () => selectNodeByIndex(idx));
      li.appendChild(btn);
      frag.appendChild(li);
    }
    if (matches.length > 150) {
      const note = el("li", { className: "subtitle", style: "padding:6px 4px;font-size:0.8rem;" },
        `Showing top 150 of ${matches.length} matches. Refine search to narrow down.`);
      frag.appendChild(note);
    }
    els.nodeList.appendChild(frag);
  }

  function addSvgDefs(svg) {
    const defs = svgEl("defs");
    const markers = [
      ["arrow-dep", "var(--muted)"],
      ["arrow-order", "var(--accent)"],
      ["arrow-conflict", "var(--fail-ink)"]
    ];
    for (const [id, color] of markers) {
      const m = svgEl("marker", {
        id, viewBox: "0 0 10 10", refX: 9, refY: 5,
        markerWidth: 7, markerHeight: 7, orient: "auto-start-reverse"
      });
      m.appendChild(svgEl("path", { d: "M 0 1 L 10 5 L 0 9 z", fill: color }));
      defs.appendChild(m);
    }
    svg.appendChild(defs);
  }

  function drawNodeBox(svg, x, y, w, h, label, sublabel, kind, onClick) {
    const g = svgEl("g", {
      class: "svg-node",
      role: "button",
      tabindex: "0",
      "aria-label": `Inspect ${label} (${kind})`
    });
    const isPkg = kind === "PKG" || kind === "EXT_PKG";
    const fill = isPkg ? "var(--pkg-fill)" : (kind === "CLS" || kind === "CORE" ? "var(--cls-fill)" : "var(--cmd-fill)");
    const stroke = isPkg ? "var(--pkg-stroke)" : (kind === "CLS" || kind === "CORE" ? "var(--cls-stroke)" : "var(--cmd-stroke)");

    g.appendChild(svgEl("rect", {
      x, y, width: w, height: h, rx: 6, ry: 6,
      fill, stroke, "stroke-width": 1.6
    }));
    g.appendChild(svgEl("text", {
      x: x + w / 2, y: y + (sublabel ? h / 2 - 4 : h / 2 + 4),
      "text-anchor": "middle", fill: "var(--ink)",
      "font-family": "var(--font-mono)", "font-size": 12.5, "font-weight": 700
    }, label.length > 22 ? label.slice(0, 20) + ".." : label));

    if (sublabel) {
      g.appendChild(svgEl("text", {
        x: x + w / 2, y: y + h / 2 + 13,
        "text-anchor": "middle", fill: "var(--muted)",
        "font-family": "var(--font-sans)", "font-size": 10.5
      }, sublabel));
    }

    g.addEventListener("click", onClick);
    g.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        onClick();
      }
    });
    svg.appendChild(g);
  }

  function renderBackbone() {
    const svg = els.bbSvg;
    svg.textContent = "";
    addSvgDefs(svg);

    if (state.bbScope === "rules") {
      els.bbHeading.textContent = "Package Conflict & Load-Order Backbone";
      els.bbDesc.textContent = "Compile-mined conflicts and load-order edges overlaid with CWL REQUIRES_DEP chains. Click any node to open its full ego-graph.";
      svg.setAttribute("viewBox", "0 0 860 350");

      // Curated clear layout for the conflict + load-order subgraph
      const pos = {
        "glossaries":    [40,  40,  135, 48, "PKG"],
        "mathtools":     [40,  130, 135, 48, "PKG"],
        "amsmath":       [245, 85,  135, 48, "PKG"],
        "hyperref":      [245, 205, 135, 48, "PKG"],
        "cleveref":      [460, 145, 135, 48, "PKG"],
        "amstext":       [460, 40,  135, 48, "PKG"],
        "algorithm":     [665, 45,  150, 48, "PKG"],
        "algorithm2e":   [665, 135, 150, 48, "PKG"],
        "algorithmic":   [665, 215, 150, 48, "PKG"],
        "algpseudocode": [665, 290, 150, 48, "PKG"]
      };

      const links = [
        ["glossaries", "amsmath", "REQUIRES_DEP", false],
        ["mathtools", "amsmath", "REQUIRES_DEP", false],
        ["amsmath", "amstext", "REQUIRES_DEP", false],
        ["amsmath", "cleveref", "LOAD_BEFORE", false],
        ["hyperref", "cleveref", "LOAD_BEFORE", false],
        ["algorithm", "algorithm2e", "CONFLICTS_WITH", true],
        ["algorithmic", "algpseudocode", "CONFLICTS_WITH", true]
      ];

      for (const [s, d, et, bidir] of links) {
        const a = pos[s];
        const b = pos[d];
        const x1 = a[0] + (a[0] === b[0] ? a[2] / 2 : a[2]);
        const y1 = a[1] + (a[0] === b[0] ? a[3] : a[3] / 2);
        const x2 = b[0] + (a[0] === b[0] ? b[2] / 2 : 0);
        const y2 = b[1] + (a[0] === b[0] ? 0 : b[3] / 2);

        const stroke = et === "CONFLICTS_WITH" ? "var(--fail-ink)" : (et === "LOAD_BEFORE" ? "var(--accent)" : "var(--muted)");
        const marker = et === "CONFLICTS_WITH" ? "url(#arrow-conflict)" : (et === "LOAD_BEFORE" ? "url(#arrow-order)" : "url(#arrow-dep)");

        const line = svgEl("line", {
          x1, y1, x2, y2,
          stroke,
          "stroke-width": et === "REQUIRES_DEP" ? 1.8 : 2.5,
          "stroke-dasharray": et === "CONFLICTS_WITH" ? "5,4" : null,
          "marker-end": marker,
          "marker-start": bidir ? marker : null
        });
        svg.appendChild(line);

        const lx = (x1 + x2) / 2;
        const ly = (y1 + y2) / 2 - 6;
        svg.appendChild(svgEl("text", {
          x: a[0] === b[0] ? lx - 56 : lx,
          y: a[0] === b[0] ? (y1 + y2) / 2 + 4 : ly,
          "text-anchor": "middle",
          fill: stroke,
          "font-family": "var(--font-sans)",
          "font-size": 10.5,
          "font-weight": 700
        }, et));
      }

      for (const [name, p] of Object.entries(pos)) {
        drawNodeBox(svg, p[0], p[1], p[2], p[3], name, p[4], p[4], () => selectNodeByName(name));
      }
      return;
    }

    // All REQUIRES_DEP package backbone (242 edges)
    els.bbHeading.textContent = "All Package REQUIRES_DEP Chains (242 edges)";
    els.bbDesc.textContent = "Top source packages and their CWL dependency targets (filtered to packages with REQUIRES_DEP edges). Click any box to inspect.";

    const depEdges = state.data.edges.filter((e) => e[2] === "REQUIRES_DEP");
    const pkgSet = new Set();
    for (const e of depEdges) {
      if (e[0] !== null) pkgSet.add(e[0]);
      if (e[1] !== null) pkgSet.add(e[1]);
    }
    const pkgList = Array.from(pkgSet);
    // Group into columns by out-degree vs in-degree (sources on left, hubs center, leaf deps right)
    const left = [], mid = [], right = [];
    for (const idx of pkgList) {
      const outs = state.outEdges[idx].filter((ei) => state.data.edges[ei][2] === "REQUIRES_DEP").length;
      const ins = state.inEdges[idx].filter((ei) => state.data.edges[ei][2] === "REQUIRES_DEP").length;
      if (outs > 0 && ins === 0) left.push(idx);
      else if (outs > 0 && ins > 0) mid.push(idx);
      else right.push(idx);
    }
    const cols = [left.slice(0, 14), mid.slice(0, 14), right.slice(0, 14)];
    const maxRows = Math.max(...cols.map((c) => c.length), 1);
    const svgH = Math.max(360, maxRows * 46 + 40);
    svg.setAttribute("viewBox", `0 0 860 ${svgH}`);

    const coords = new Map();
    const colX = [40, 345, 650];
    cols.forEach((col, ci) => {
      col.forEach((idx, ri) => {
        coords.set(idx, [colX[ci], 24 + ri * 46, 165, 36]);
      });
    });

    for (const e of depEdges) {
      const a = coords.get(e[0]);
      const b = coords.get(e[1]);
      if (!a || !b) continue;
      svg.appendChild(svgEl("line", {
        x1: a[0] + a[2], y1: a[1] + a[3] / 2,
        x2: b[0], y2: b[1] + b[3] / 2,
        stroke: "var(--muted)", "stroke-width": 1.4, "stroke-opacity": 0.65,
        "marker-end": "url(#arrow-dep)"
      }));
    }

    for (const [idx, p] of coords.entries()) {
      const n = state.data.nodes[idx];
      drawNodeBox(svg, p[0], p[1], p[2], p[3], n[0], null, n[1], () => selectNodeByIndex(idx));
    }
  }

  function renderEgo(idx) {
    const node = state.data.nodes[idx];
    const [name, nType, ev] = node;
    const is61 = state.data.pkgs61.includes(name);

    els.egoHeading.textContent = `${name} (${nType})`;
    els.egoBadges.textContent = "";
    els.egoBadges.appendChild(el("span", { className: "badge" }, `Node type: ${nType}`));
    if (nType === "PKG") {
      els.egoBadges.appendChild(
        el("span", { className: `badge ${is61 ? "badge-pass" : "badge-warn"}` }, is61 ? "In 61-package core" : "Outside 61-package core")
      );
    }
    els.egoBadges.appendChild(el("span", { className: "badge" }, `Evidence: ${formatEv(ev)}`));

    const outIdxs = state.outEdges[idx];
    const inIdxs = state.inEdges[idx];

    const argsEdges = [];
    const relEdges = [];
    for (const ei of outIdxs) {
      const e = state.data.edges[ei];
      if (e[2] === "ARG_SCHEMA") argsEdges.push(e);
      else relEdges.push(["OUT", e]);
    }
    for (const ei of inIdxs) {
      relEdges.push(["IN", state.data.edges[ei]]);
    }

    // Argument schemas
    els.egoArgsList.textContent = "";
    if (argsEdges.length > 0) {
      els.egoArgsSection.hidden = false;
      for (const ae of argsEdges) {
        const sig = (ae[5] || []).map((a) => (a.type === "opt" ? `[${a.name}]` : `{${a.name}}`)).join("");
        els.egoArgsList.appendChild(el("span", { className: "badge" }, `${name}${sig} (${formatEv(ae[4])})`));
      }
    } else {
      els.egoArgsSection.hidden = true;
    }

    // Compile-mined rules involving this package
    const myRules = state.data.rules.filter((r) => r.src === name || r.dst === name);
    els.egoRulesList.textContent = "";
    if (myRules.length > 0) {
      els.egoRulesSection.hidden = false;
      for (const r of myRules) {
        const p = el("p", { className: "note-box", style: "margin:0 0 8px;" });
        p.appendChild(el("strong", null, `${r.src} ${r.type} ${r.dst}: `));
        p.appendChild(document.createTextNode(r.reason));
        els.egoRulesList.appendChild(p);
      }
    } else {
      els.egoRulesSection.hidden = true;
    }

    // Ego SVG (center node + up to 8 incoming left + up to 8 outgoing right + compile rules)
    const svg = els.egoSvg;
    svg.textContent = "";
    addSvgDefs(svg);

    const ins = relEdges.filter((x) => x[0] === "IN").slice(0, 8);
    const outs = relEdges.filter((x) => x[0] === "OUT").slice(0, 8);
    const rows = Math.max(ins.length, outs.length, 1);
    const svgH = Math.max(240, rows * 44 + 40);
    svg.setAttribute("viewBox", `0 0 860 ${svgH}`);

    const cx = 345, cy = svgH / 2 - 24, cw = 170, ch = 48;

    ins.forEach(([_, e], i) => {
      const other = state.data.nodes[e[0]];
      const y = 20 + i * 44;
      svg.appendChild(svgEl("line", {
        x1: 200, y1: y + 18, x2: cx, y2: cy + ch / 2,
        stroke: "var(--muted)", "stroke-width": 1.5, "marker-end": "url(#arrow-dep)"
      }));
      svg.appendChild(svgEl("text", {
        x: 272, y: (y + 18 + cy + ch / 2) / 2 - 4,
        "text-anchor": "middle", fill: "var(--muted)", "font-size": 10, "font-family": "var(--font-sans)"
      }, e[2]));
      drawNodeBox(svg, 25, y, 175, 36, other[0], null, other[1], () => selectNodeByIndex(e[0]));
    });

    outs.forEach(([_, e], i) => {
      const other = state.data.nodes[e[1]];
      const y = 20 + i * 44;
      svg.appendChild(svgEl("line", {
        x1: cx + cw, y1: cy + ch / 2, x2: 660, y2: y + 18,
        stroke: "var(--accent)", "stroke-width": 1.6, "marker-end": "url(#arrow-order)"
      }));
      svg.appendChild(svgEl("text", {
        x: 588, y: (y + 18 + cy + ch / 2) / 2 - 4,
        "text-anchor": "middle", fill: "var(--accent)", "font-size": 10, "font-family": "var(--font-sans)", "font-weight": 700
      }, e[2]));
      drawNodeBox(svg, 660, y, 175, 36, other[0], null, other[1], () => selectNodeByIndex(e[1]));
    });

    drawNodeBox(svg, cx, cy, cw, ch, name, nType, nType, () => {});

    // Edge table (capped at 200 rows in DOM with note)
    els.egoEdgesTitle.textContent = `Connected Edges & CWL Evidence (${relEdges.length} total)`;
    els.egoEdgesBody.textContent = "";
    if (relEdges.length === 0) {
      const tr = document.createElement("tr");
      const td = el("td", { colspan: "5" }, "No incoming or outgoing structural edges (only ARG_SCHEMA or standalone node).");
      tr.appendChild(td);
      els.egoEdgesBody.appendChild(tr);
      return;
    }

    for (const [dir, e] of relEdges.slice(0, 200)) {
      const targetIdx = dir === "OUT" ? e[1] : e[0];
      const targetNode = targetIdx !== null ? state.data.nodes[targetIdx] : ["(none)", "NONE"];
      const tr = document.createElement("tr");
      tr.appendChild(el("td", null, dir === "OUT" ? "Outgoing (->)" : "Incoming (<-)"));
      tr.appendChild(el("td", { className: "mono" }, e[2]));
      const tdNode = document.createElement("td");
      if (targetIdx !== null) {
        const b = el("button", { type: "button", className: "jump-link-btn" }, `${targetNode[0]} (${targetNode[1]})`);
        b.addEventListener("click", () => selectNodeByIndex(targetIdx));
        tdNode.appendChild(b);
      }
      tr.appendChild(tdNode);
      tr.appendChild(el("td", { className: "mono" }, e[3] || "unconditional"));
      tr.appendChild(el("td", { className: "mono" }, formatEv(e[4])));
      els.egoEdgesBody.appendChild(tr);
    }
  }

  function wireEvents() {
    els.themeToggle.addEventListener("click", toggleTheme);
    els.modeBackbone.addEventListener("click", () => setMode("backbone"));
    els.modeEgo.addEventListener("click", () => setMode("ego"));
    els.backBbBtn.addEventListener("click", () => setMode("backbone"));

    els.bbRules.addEventListener("click", () => {
      state.bbScope = "rules";
      els.bbRules.setAttribute("aria-pressed", "true");
      els.bbDeps.setAttribute("aria-pressed", "false");
      renderBackbone();
    });

    els.bbDeps.addEventListener("click", () => {
      state.bbScope = "deps";
      els.bbRules.setAttribute("aria-pressed", "false");
      els.bbDeps.setAttribute("aria-pressed", "true");
      renderBackbone();
    });

    els.nodeSearch.addEventListener("input", (e) => {
      state.query = e.target.value;
      renderNodeList();
    });

    els.typeFilter.addEventListener("change", (e) => {
      state.nodeType = e.target.value;
      renderNodeList();
    });

    function resetFilters() {
      state.query = "";
      state.nodeType = "ALL";
      els.nodeSearch.value = "";
      els.typeFilter.value = "ALL";
      renderNodeList();
    }

    els.resetBtn.addEventListener("click", resetFilters);
    els.emptyResetBtn.addEventListener("click", resetFilters);

    for (const btn of document.querySelectorAll("[data-jump]")) {
      btn.addEventListener("click", () => {
        const target = btn.getAttribute("data-jump");
        selectNodeByName(target);
      });
    }
  }

  async function init() {
    wireEvents();
    try {
      state.data = await unpackPayload(PAYLOAD_B64);
      buildIndexes();
      els.loading.hidden = true;
      els.appBody.hidden = false;
      renderSummary();
      renderNodeList();
      renderBackbone();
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
    payload = load_graph_payload()
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    b64 = base64.b64encode(gzip.compress(raw, compresslevel=9)).decode("ascii")
    html = HTML_TEMPLATE.replace("__PAYLOAD_B64__", b64)

    os.makedirs(os.path.dirname(OUT_HTML), exist_ok=True)
    with open(OUT_HTML, "w", encoding="utf-8", newline="\n") as f:
        f.write(html)

    size = os.path.getsize(OUT_HTML)
    assert size < MAX_BYTES, f"{OUT_HTML} exceeded 1 MB limit: {size} bytes"
    print(
        f"Wrote {OUT_HTML}: {size} bytes "
        f"({len(payload['nodes'])} nodes, {len(payload['edges'])} edges)"
    )


if __name__ == "__main__":
    main()
