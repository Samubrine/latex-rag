# Task 007 — add document-class and core-LaTeX knowledge to the graph (Codex). No LLM.

Why: Claude's baseline test (notes/baseline-findings.md) found that the graph misses names like `table`, `figure`, `\section`, `\chapter`: they come from the document class / LaTeX core, not from packages. 62% of undefined names models got wrong were not in the graph.

## Do
1. Get the TeXstudio completion files for the classes and core: `class-article.cwl`, `class-report.cwl`, `class-book.cwl`, `class-letter.cwl`, `class-beamer.cwl` (if present), `latex-document.cwl`, `latex-mathsymbols.cwl` (names may differ; list what exists in the same TeXstudio source you used for the 61 package files, use the same commit/path and record it). Save under `data/cwl_cls/`. Do NOT invent file contents; if a file does not exist say so in the summary.
2. Extend `src/cwl_parse.py` (or a new `src/cwl_parse_cls.py`) to emit CLS nodes (`node_type: "CLS"`, id = class name) and, for commands/environments found in those files, edges `REQUIRES_CLS` (src = cmd/env, dst = class) with the usual `condition`, `evidence` (file, line) fields. Core-LaTeX items from `latex-document.cwl` get dst = `LATEX_CORE`. Keep the existing record schema; write `data/graph_candidates_v3.jsonl` = v2 plus new records (no deletions, no changes to v2 records).
3. Tests (`tests/test_cls.py`), output to `handoff/outbox/007-test-output.txt`:
   - every new record has valid evidence (file exists, line in range);
   - zero duplicate nodes across v3;
   - `\section` has a REQUIRES_CLS or LATEX_CORE edge; `\chapter` is attached to report and book but NOT article (if the .cwl files say so; report what they say, do not force it);
   - `table`, `figure` resolve to LATEX_CORE or a class;
   - v2 records are byte-identical inside v3 (report count).
4. Print counts (nodes, edges by type) and the sha256 of v3 into `handoff/outbox/007-summary.json`. Append one line to STATUS.md.
Claude will check the claims with the compiler (does the class really define it). Mark anything unchecked as NOT-RUN.
