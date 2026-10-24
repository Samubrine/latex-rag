# Pilot 1 results (descriptive, NOT a test of the method) — Claude, 2026-10-19

Setup: model `deepseek-flash` (API id from the key's model list; exact version and training cutoff UNVERIFIED), temperature 0, one sample per prompt. 40 tasks = 20 hand-authored modified tasks (HW001-HW020, written by Claude) + their 20 original TeXpert tasks. 3 arms, 120 prompts, frozen before the run (prompts.jsonl sha256 a944d7b4...). Oracle: pdflatex, TeX Live 2023, nonstopmode, halt-on-error, no-shell-escape (lmodern installed in the oracle on 2026-10-19).
- B1 zero-shot; RULES = generic compile-safety rules only (length/instruction control); CARD = RULES + graph-derived constraint card (package commands + argument schemas from graph v3, class-only facts, mined load-order failures; seeds taken from the instruction text only).

## Deviation (G4, logged)
First run used max_tokens=4000; 17 of 120 outputs were cut off (finish=length; reasoning tokens consumed the budget) and counted as failures. Rerun of exactly those 17 with max_tokens=16000 (appended rows; first run kept). Scoring uses the last ok row per (task, arm). Compile numbers before the fix (B1 29/40, RULES 34/40, CARD 34/40) were a harness artefact and must not be cited.

## Results (after fix)
| arm | original: compiles | modified: compiles | modified: all checks hold + compiles | mean check satisfaction |
|---|---|---|---|---|
| B1 | 20/20 | 20/20 | 9/20 | 0.858 |
| RULES | 20/20 | 20/20 | 7/20 | 0.850 |
| CARD | 19/20 | 20/20 | 11/20 | 0.857 |
Exact 95% intervals for 20/20: 0.83-1.00. Paired exact sign tests: all p >= 0.125 (CARD vs RULES on pass_both: 4 vs 0 discordant, p=0.125). No significance claim is possible.

## What this does and does not show
1. COMPILE CEILING: this model compiles every output (59-60 of 60 per arm) once the token budget is adequate. No arm can improve compile pass here. This matches the no-model baseline: raw compilability is not where the headroom is.
2. NO ERA GAP: original and modified compile equally (60/60 vs 59/60). With a ceiling this says nothing about memorisation.
3. CHECK VALIDITY IS WEAK: the machine checks were derived from Claude's own reference implementation, so many failures are alternative valid implementations (\geometry vs \usepackage[...]{geometry}; \lhead/\cfoot vs \fancyhead; \setcounter vs \pagenumbering; equation vs \[ ]; key names like {c3}). 13 of 20 modified tasks have at least one such check failing in at least one arm. The pass_both column therefore measures "matches Claude's reference style", not correctness. Its differences between arms are directional only.
4. Likely mechanism for CARD's gain (unverified): the card names package-specific commands (e.g. \captionsetup, \lipsum), which steers outputs toward the reference's API choices. That can raise reference-style checks without improving correctness.
5. Cost: total tokens B1 83k, RULES 91k, CARD 93k.
6. Single model, single sample, temperature 0, n=20 per cell, tasks written by the same agent that wrote the checks.

## Needed before any claim
Replace brittle checks with behavioural/semantic ones (inspect compiled PDF text/structure, or accept alternatives per check); more tasks; >=2 models incl. one pre-2025-01-05; repeated samples; human review of discordant pairs.
