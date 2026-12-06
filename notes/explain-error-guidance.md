# Plain-Language Explanation: Error-Keyed Graph Guidance (`error_guidance.jsonl` & `src/e1/error_guidance.py`)

This note explains how the E1 error-keyed graph repair module works so Ibra and Adi can describe it without reading the code.

## What It Does
When `pdflatex` fails to compile a LaTeX file, it prints an error message (like `! Undefined control sequence.`) and a short log excerpt. By itself, that compiler message often does not tell the LLM **which package, package option, load order, or document class** solves the problem.

The error-keyed guidance module bridges the compiler error and TeXGraph:
1. It reads `data/error_guidance.jsonl`, a lookup table of `pdflatex` error patterns mapped to the 18-category **TeXFix-Bench** fault taxonomy (`arXiv:2608.07617`).
2. Based on the matched category, it runs targeted lookups against TeXGraph (`data/graph_candidates_v3.jsonl`, with the verified v3 fixes applied) and our compile-mined rules (`CONFLICTS_WITH`, `LOAD_BEFORE`, and `xcolor[table]` → `colortbl`).
3. It outputs a short diagnostic block to append to the repair prompt: the fault category, one-sentence repair guidance, and only the verified graph facts relevant to that failure.

## Inputs and Outputs
- **Input:** `(code, err, log)` — the broken `.tex` source, the `! ...` error line from `pdflatex`, and the compiler log excerpt around the failure.
- **Output:** A dictionary containing `pattern_id`, `texfix_category`, `guidance`, and `facts` (a deduplicated list of verified graph constraints), formatted into plain text by `format_prompt_guidance()`.

## Worked Example
- **Broken code:** Uses `\usepackage{xcolor}` (without `[table]`) and `\rowcolor{gray} A & B \\` inside a `tabular`.
- **Compiler error:** `! Undefined control sequence.` at `l.4 \rowcolor`.
- **Step 1 (Pattern match):** `data/error_guidance.jsonl` matches `E_UNDEF_CMD` → category `UndefinedControlSequence` → queries `["cmd_pkg", "cmd_cls", "option_dep", "load_order", "static_all"]`.
- **Step 2 (Graph lookup):** Finds `\rowcolor` in `colortbl` (`REQUIRES_PKG`) and detects `xcolor` is loaded without `[table]`.
- **Output fact:** `` `\rowcolor` requires `colortbl`, which `xcolor` loads only with option `[table]` (use `\usepackage[table]{xcolor}` or `\usepackage{colortbl}`) ``.

## Known Limits
- Covers the 61 core packages in `data/packages.txt` plus `base_cmds.json`/`base_envs.json`; packages outside TeXGraph receive only general category guidance (`no matching graph constraint`).
- Does not parse complex TeX macro expansion or conditional `\if...` branches; relies on regex-cleaned LaTeX source (`clean()` strips comments and verbatim/minted/lstlisting blocks).
- Only load-time conflicts (`algorithm`/`algorithm2e`, `algorithmic`/`algpseudocode`) and load-order rules (`amsmath`/`hyperref` before `cleveref`) verified in `data/conflict_mining_003.jsonl` are enforced.
