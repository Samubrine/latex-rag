# Task 004-b — fixes to Case 2 generator (Codex). Claude verdict on 004: FAIL.

## Why 004 failed (Claude's compile check, TeX Live 2023)
1. All 11 `reference_code` fields still start with the Markdown fence (```` ```latex ````, sometimes with no newline before `\documentclass`). 0/11 compile (`Missing \begin{document}`). The same bug exists in the first version of Claude's extractor; the fix is in `src/texpert_extract.py` (`strip()`). Reuse it.
2. Your gate marked pdflatex "UNVERIFIED" and still reported PASS. Rule from now on: **an unverified oracle is not a pass.** Report status `NEEDS-CLAUDE-ORACLE` and queue the files for Claude (see 3).
3. Literal replacement is partial: in 6/11 tasks the old literal still appears in the reference after replacement (e.g. '10' -> '12' while another '10' remains). Either replace every occurrence that refers to the same thing, or drop the task and log why.
4. Yield 11/245 (4.5%) is too low for Case 2, and 7/11 are Hard (only 18 Hard refs are eligible, so Hard is over-represented). Report the yield honestly; do NOT loosen rules just to raise the number.
5. Checks such as `contains_env document` are trivially true. Mark checks `trivial: true` and exclude them from any later "satisfaction" count.

## Do
- Fix 1, 3, 5 in `src/make_modified.py`; assert no "```" in any output field.
- Write `handoff/outbox/004-b-compile-queue.jsonl` (id, reference_code) for Claude to compile. Do not claim compile status yourself.
- Add a per-class balance report (Simple/Average/Hard) and the count of tasks dropped per reason.
- Keep determinism (seed 20261018); print sha256.
- Append to STATUS.md with the exact status words `NEEDS-CLAUDE-ORACLE` for the compile gate.

## Scope change (2026-10-19, user decision): Case 2 is now an EXPLORATORY test
- Target: a small set (about 20-30 tasks), not 100. Do not loosen rules to reach a number.
- Every modified task will be hand-checked by Claude (and the user if available) before use; your job is a clean, deterministic candidate list plus honest yield.
- Prefer tasks from Simple and Average with at least 2 packages (see 005 output when available). Report Hard separately.
- No confirmatory claims will be made from Case 2; it is descriptive only.
