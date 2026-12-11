# Dataset fix plan (test-set verification follow-up)

Prepared 2026-12-11 by Adi (with Claude) for Ibra to run. Source of every verdict: Google Sheet tab "Test Set Verification" (rows 7-482). Attached: `setB_problems.csv` (82 TeXpert references to fix or exclude, with category and reason) and `setB_ok_ids.json` (163 references verified OK).

## Rules for the whole job

1. Never overwrite v1 files. Write new versions next to them (`_v2`, `_v4`, `verified_v1`) so every earlier result stays reproducible.
2. Same oracle as the paper: pdflatex, TeX Live 2023, `-interaction=nonstopmode -halt-on-error -no-shell-escape`. For content checks of fixed references, compile twice, so citations and references resolve.
3. A fixed item counts as fixed only when it (a) compiles, (b) has no undefined citations or references, (c) has no overfull box above 5 pt, and (d) a second person (Adi) agrees, from the PDF, that it does what the instruction asks.
4. Log every change as a deviation (Deviations tab, next free D-number). Pilot 3 prompts were frozen and hashed, so any re-run of those prompts is a logged deviation, reported separately from the pre-registered result.
5. Order: free work first (re-scoring existing outputs, no model calls), then small Senopati runs.

## Step 1: Set A (pilot 1 hand-written tasks): new checks, two reference fixes

Output: `data/modified/tasks_handwritten_v2.jsonl`, plus a small change in `src/harness/score.py`.

**1a. Fix `contains_cmd` in `score.py`.** The regex makes the backslash optional, so `\geometry` matches the word "geometry" in `\usepackage{geometry}`. Require the backslash. Re-run the 101 checks on the 20 references after the change: all must still pass.

**1b. Add two check types** to `evaluate_checks`:
- `regex`: `{"type": "regex", "pattern": "..."}`, true if `re.search` matches the code.
- `any_of`: `{"type": "any_of", "checks": [ ... ]}`, true if any sub-check holds.

**1c. Replace the checks that reject valid answers:**

| Task | Current check | Replace with |
| --- | --- | --- |
| HW001 | `\textbf`; literal `{|c|c|c|}` | any_of `\textbf` / `\bfseries`; drop the column-spec literal |
| HW002 | `\captionsetup` | drop (the literal `labelfont=bf` already covers both `\captionsetup` and the package option) |
| HW004 | literal `0.6\textwidth` | regex `0\.6\s*\\(textwidth|linewidth)` |
| HW005 | too loose | add regex `\\documentclass(\[[^\]]*\])?\{report\}` and `\\usepackage(\[[^\]]*\])?\{natbib\}` |
| HW006 | literal `{|c|c|c|}` | drop |
| HW008 | literal `margin=2.5cm`; `\geometry` | regex `margin\s*=\s*(2\.5cm|25mm)`; regex `\{geometry\}|\\geometry\{` |
| HW009 | literal `{c3}` (citation key) | drop |
| HW010 | literals `[LO]`, `[CE]` | regex `\[(LO|OL)\]`, regex `\[(CE|EC)\]` |
| HW011 | `\tocless` (reference's own macro) | drop; judge this task from the PDF only |
| HW014 | literal `p.~45` | regex `(p\.\s*~?\s*45|page\s+45)` |
| HW015 | literal `\hyphenpenalty=5000` | regex `\\hyphenpenalty\s*=?\s*5000` |
| HW017 | `\lhead`, `\cfoot` | regex `\\lhead|\\fancyhead\[[^\]]*L`, regex `\\cfoot|\\fancyfoot\[[^\]]*C` |
| HW020 | literals `{|c|c|c|c|}`, `8pt` | drop the column spec; regex `\\tabcolsep\}?\s*\{?\s*8\s*pt` |

**1d. Fix two references:**
- HW012: chapter opening pages use the `plain` style, so the footer shows the page number instead of "Confidential". Add `\fancypagestyle{plain}{...}` with the same footer.
- HW019: the box is wider than the text. Use `\fcolorbox{...}{...}{\parbox{\dimexpr\linewidth-2\fboxsep-2\fboxrule\relax}{...}}`.

**1e. Re-score Pilot 1 with v2 checks (no model calls).** Run the scorer on the existing `runs/pilot1/raw.jsonl` outputs. Report v1 and v2 side by side. With fair checks only (5 tasks), the earlier CARD lead disappears (B1 4/5, RULES 3/5, CARD 3/5); v2 should give the full 20-task picture.

## Step 2: Set C (graph facts): graph v4 and re-run of six prompts

Output: `data/graph_candidates_v4.jsonl` and an updated fact generator.

**2a. Kernel/class commands are never "provided by a package".** `\appendix` is defined by article, report and book, but `appendix.cwl` lists it because the package redefines it. Rule: when building REQUIRES_PKG facts, skip any command that is also defined in the base LaTeX or class cwl files (`latex-document.cwl`, `cwl_cls/`). This removes the five `\appendix` facts and any similar ones. Count how many edges the rule removes and report it.

**2b. Keep the scope in the fact text.** The graph already has `\degree SCOPED_TO %unit` (siunitx), but the fact sent to the model drops the scope. The fact should say that `\degree` from siunitx works only inside `\unit`/`\qty`. Add `gensymb` as a provider of text/math `\degree` if `gensymb.cwl` is available (it is not in `data/cwl/` yet).

**2c. Re-run only the affected Pilot 3 items** (R2 arm, qwen2.5:14b via Senopati, temperature 0, same harness), as a logged deviation:

| Item | Current fact |
| --- | --- |
| Claude-3.5-Sonnet_Average_6BFC4E2F | `\appendix` from appendix |
| GPT-4o-mini_Average_6BFC4E2F | `\appendix` from appendix |
| Gemini-1.5-Flash_Average_6BFC4E2F | `\appendix` from appendix |
| Grok-2-1212_Average_6BFC4E2F | `\appendix` from appendix |
| Mistral-Large-24.11_Average_6BFC4E2F | `\appendix` from appendix |
| Gemini-1.5-Flash_Average_12EE36C2 | `\degree` from siunitx |

That is 6 calls. Report the result as a sensitivity check next to the frozen pre-registered result, not in place of it.

**2d. Subgroup analysis (no model calls; already computed).** Pilot 3 qwen2.5:14b on the 66 items whose facts are true and relevant: R1 29, R2 41, discordant 2:14, p = 0.004. On the 23 problem items: R1 7, R2 8, discordant 1:2, p = 1.0. Please re-run this from the sheet verdicts to confirm. The same split for E4 needs per-item E4 results; `score_e4_tl2023.json` only stores aggregates.

## Step 3: Set B (TeXpert references): verified subset, then fixes

Output: `data/texpert/reference_verdicts_v1.csv` (all 245 with verdict and reason), `data/texpert/references_fixed_v1.jsonl`, `data/texpert/excluded_v1.csv`.

**3a. Verified subset now (no fixes needed).** The 163 OK references (`setB_ok_ids.json`) form `verified_v1`. Re-score the baseline on it (no model calls): older models compile 75.3% on verified tasks vs 71.7% on all 245 and 64.6% on problem tasks. For Pilot 2 (55 hard tasks): on the 34 verified tasks B1 32, RULES 33, CARD 34; on the 21 problem tasks B1 16, RULES 18, CARD 18.

**3b. Fix by category** (counts from `setB_problems.csv`):

| Category | n | Fix | Effort |
| --- | --- | --- | --- |
| `missing_bib` | 27 | Replace `\bibliography{...}` with a `thebibliography` holding one `\bibitem` per cited key (or embed the .bib with `filecontents*` if bibtex is added to the oracle). Check that no citation is undefined after two runs. | Semi-automatic; script plus a spot check |
| `missing_aux_file` | 4 | 8C7BBF38: create `chapter1.tex` and `chapter3.tex` with `filecontents*`. 08CCEC51, 502EADF8 (index) and 65B7D0A2 (glossary) need makeindex or makeglossaries, which the oracle does not run: exclude them, with reason "needs external tool". | Small |
| `overflow` | 8 | Make the content fit: `tabularx` or `p{}` columns, `\resizebox{\linewidth}{!}{...}`, or a smaller font for the wide part. Acceptance: no overfull box above 5 pt. | Manual, about 5-10 minutes each |
| `instruction_not_met` | 43 (42 Problem + 1 Unsure) | Rewrite the reference so it does what the instruction says, guided by the reason in the CSV. Where the instruction cannot be met in LaTeX as written (for example 7F3521B7), exclude it with reason "instruction not achievable". | Manual, about 10-20 minutes each |

**3c. Re-verify every fixed reference** with the rules at the top (compile twice, no undefined citations, overfull at most 5 pt, Adi checks the PDF). Then `verified_v2` = 163 OK + fixed references, minus the excluded ones.

## What goes into tonight's draft (21:00)

- §4.5 Test-set verification, as written: findings and numbers.
- One sentence in §4.5 and in Future work: "We are correcting the checks, the graph facts and the defective references (plan in `notes/dataset-fix-plan.md`); results on the corrected sets will be reported in the next version."
- Numbers that need no new runs, so they can go in tonight if Step 1e and 3a are done: the verified-subset baseline (75.3%), the Pilot 2 split, the Pilot 3 subgroup split, and the Pilot 1 re-score with v2 checks.

## Suggested order and time

| Order | Step | Model calls | Rough time |
| --- | --- | --- | --- |
| 1 | 2d subgroup check, 3a verified subset and baseline re-score | none | 15 min |
| 2 | 1a-1e checks v2 and Pilot 1 re-score | none | 45 min |
| 3 | 2a-2b graph v4 | none | 30 min |
| 4 | 2c re-run of 6 prompts | 6 | 10 min |
| 5 | 3b `missing_bib` and `missing_aux_file` | none | 45 min |
| 6 | 3b `overflow` and `instruction_not_met` | none | several hours, after the draft |
