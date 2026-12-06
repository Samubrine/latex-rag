# Experiment E1 — Error-Keyed Graph Repair Loop (PRE-REGISTERED)

Status: **FROZEN & AWAITING IBRA'S WRITTEN `OK` IN `STATUS.md` BEFORE ANY MODEL CALL.**

- **Items file:** `runs/e1/items.json` (`n = 257`, SHA-256: `da892748e2739d1efe327e8c36408bedd9841a38834d33ad8622b2283e1bbc1b`)
- **Round-1 prompts file:** `runs/e1/round1_prompts.jsonl` (`514` prompts, SHA-256: `9e695f820962e7a83f0d8a9999bc0e6dd14cb4263755f046e7d151248519c7d7`)
- **Guidance table:** `data/error_guidance.jsonl` + `src/e1/error_guidance.py` (8/8 unit tests PASS in `tests/test_error_guidance.py`).

## Hypothesis
Using a multi-round repair loop (max 3 rounds, inspired by RTLFixer [arXiv:2311.16543](https://arxiv.org/abs/2311.16543)) keyed by `pdflatex` error patterns mapped to the TeXFix-Bench fault taxonomy ([arXiv:2608.07617](https://arxiv.org/abs/2608.07617)) and TeXGraph constraint facts improves compile rate within 3 rounds over plain compiler-feedback Self-Debug at equal round budget.

## Items (`n = 257`, honest scope note)
- Constructed strictly as `013-antigravity-pipeline.md` specifies: the 457 eligible non-empty, non-missing-file older-model failures from TeXpert minus the 200 items already used in Pilot 3 (`runs/pilot3/items.json`), verified `257/257` failing locally under TL2023 (`0` already compiling).
- **Important baseline observation (pre-run):** Because Pilot 3 already took all 89 items where `graph_candidates_v3.jsonl` returned package/class/conflict/order facts, the remaining 257 items have `0` package/class-edge hits (`DocumentBoundary` 84, `OtherFatalCompile` 50, `UndefinedEnvironment` 36, `PreambleMisuse` 24, `UndefinedControlSequence` 22, `MathModeFault` 18, `FontEngineFault` 11, `TableAlignmentFault` 7, `PackageOptionClash` 3, `AmsmathStructure` 1, `BraceGroupFault` 1). Thus E1 primarily tests **error-keyed TeXFix-Bench guidance + boundary/preamble diagnostics** on held-out failures, while E3 tests multi-hop graph facts directly.

## Arms (matched budget: max 3 repair rounds each)
- `SELF_DEBUG`: task + broken code + `pdflatex` error log excerpt; if round `r < 3` fails to compile, re-prompt with latest candidate + new `pdflatex` error log excerpt. Stop immediately upon first compile pass.
- `SELF_DEBUG_GRAPH`: identical loop, except each round appends the `data/error_guidance.jsonl` diagnosed TeXFix-Bench category, 1-sentence guidance, and any matching verified TeXGraph facts for the current candidate and compiler error.
- **Model:** `deepseek-flash` (`--env-file ..\deepseek.env`, temperature `0`, `max_tokens=16000`, rerun `finish==length` once at `32000`) — pending balance top-up and Ibra's `OK` in `STATUS.md`.

## Primary Metric, Statistical Test & Decision Rule
- **Primary outcome:** Compile success within `<= 3` rounds (`pdflatex` TeX Live 2023, `-interaction=nonstopmode -halt-on-error -no-shell-escape`; primary scoring on Cloud TL2023 if local calibration mismatch remains unresolved).
- **Primary test:** Exact two-sided McNemar test (binomial on discordant pairs) between `SELF_DEBUG_GRAPH` and `SELF_DEBUG` on all `n = 257` paired items, `alpha = 0.05`, with exact Clopper–Pearson 95% intervals.
- **Secondary:** (a) rounds to first compile (1, 2, 3, or fail); (b) total cumulative tokens across rounds to first compile (Olausson [arXiv:2306.09896](https://arxiv.org/abs/2306.09896) budget check); (c) body preservation (`difflib` ratio between original failed body and first compiling body, reporting median and `< 0.5` gutted share).
- **Decision rule:** Claim improvement only if `p < 0.05` in favor of `SELF_DEBUG_GRAPH` and body preservation is not worse. If both arms exceed `90%` within 3 rounds, report ceiling saturation; if `p >= 0.05`, report no measurable gain over Self-Debug.
