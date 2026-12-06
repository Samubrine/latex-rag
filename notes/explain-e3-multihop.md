# Plain-Language Explanation: E3 Multi-Hop Fault Benchmark (`data/e3_multihop_faults.jsonl`)

This note explains the E3 multi-hop fault benchmark so Ibra and Adi can explain why it exists and how it is verified.

## What It Does
Most TeXpert failures are single-line fragments or missing single-package imports where the compiler error alone often tells a strong model what to do. Following "When to use Graphs in RAG" ([arXiv:2506.05690](https://arxiv.org/abs/2506.05690)) and TeXFix-Bench's hard-track mutation gate ([arXiv:2608.07617](https://arxiv.org/abs/2608.07617)), E3 isolates **40 compile-verified multi-hop constraint faults** (10 per family) where fixing the document requires reasoning over TeXGraph relationships:
1. **`option_dep` (10 items):** Option-dependent package loading (`\rowcolor`/`\rowcolors`/`\cellcolor`/`\columncolor` needing `colortbl` via `\usepackage[table]{xcolor}`; named colors like `RoyalBlue` or `DarkSlateGray` needing `[dvipsnames]` or `[svgnames]` on `xcolor`).
2. **`conflicts_with` (10 items):** Compile-mined conflicting package pairs loaded together (`algorithm` + `algorithm2e`; `algorithmic` + `algpseudocode`), where the repair must keep the package matching the document body's syntax.
3. **`load_before` (10 items):** Compile-mined preamble ordering constraints (`amsmath` before `cleveref`; `hyperref` before `cleveref`).
4. **`class_only` (10 items):** Document-class constraints (`\chapter` requiring `report`/`book`; `\frontmatter`/`\mainmatter`/`\backmatter` requiring `book`; `\opening`/`\closing`/`\signature` requiring `letter`).

## Inputs and Outputs
- **Builder (`src/e3/build_multihop.py`):** Generates each `(broken_code, golden_code)` pair, runs `pdflatex` on **both** TeX Live 2023 and TeX Live 2026 to verify that `broken_code` fails and `golden_code` compiles, and attaches the diagnosed TeXFix-Bench category and TeXGraph facts via `src/e1/error_guidance.py`.
- **Outputs:**
  - `data/e3_multihop_faults.jsonl` (40 verified items with compile logs and golden fixes)
  - `runs/e3/round1_prompts.jsonl` (80 paired Round-1 prompts for `SELF_DEBUG` vs `SELF_DEBUG_GRAPH`)

## Worked Example
- **Fault:** `E3_OPT_01` loads `\usepackage{xcolor}` (without `[table]`) and uses `\rowcolor{gray!25}` in a `tabular`.
- **Compiler error:** `pdflatex` only says `! Undefined control sequence. l.4 \rowcolor`. It does **not** mention `xcolor[table]` or `colortbl`.
- **Graph guidance:** `error_guidance.py` retrieves the chain `\rowcolor -> colortbl <- xcolor[table]`.
- **Golden fix:** Change `\usepackage{xcolor}` to `\usepackage[table]{xcolor}`.

## Known Limits
- Items are controlled multi-hop fault injections (`n = 40`, 10 per family) rather than wild scraped documents; they test targeted multi-hop graph reasoning, not overall natural error frequency.
- Only `pdflatex`-compatible multi-hop rules verified in our TeX Live 2023/2026 installs are included.
