# Experiment E3 — Multi-Hop Fault Set (PRE-REGISTERED)

Status: **FROZEN & AWAITING IBRA'S WRITTEN `OK` IN `STATUS.md` BEFORE ANY MODEL CALL.**

- **Fault dataset:** `data/e3_multihop_faults.jsonl` (`n = 40`, SHA-256: `9698e9ce10b66e84dcc756f242c8f183fac65b7e8ded31e6fbd954a3449bc90f`)
- **Round-1 prompts:** `runs/e3/round1_prompts.jsonl` (`80` prompts, SHA-256: `fb963a16130d439ca9ba934cc2a852fc2758a0fdae2ce23668b83c9f91186d74`)
- **Verification:** `tests/test_e3_multihop.py` checks `40/40` broken documents fail and `40/40` golden fixes compile under **both** `pdflatex` TeX Live 2023 and TeX Live 2026, and `40/40` retrieve verified graph facts via `src/e1/error_guidance.py`.

## Hypothesis
Inspired by GraphRAG-Bench ([arXiv:2506.05690](https://arxiv.org/abs/2506.05690)) and TeXFix-Bench DocMut hard-track gating ([arXiv:2608.07617](https://arxiv.org/abs/2608.07617)), on multi-hop LaTeX faults where `pdflatex` error messages omit the underlying package-option, conflict, load-order, or class constraint, `SELF_DEBUG_GRAPH` achieves a higher compile rate within `<= 3` rounds than `SELF_DEBUG` alone.

## Items (`n = 40`, 10 per multi-hop chain)
1. `option_dep` (`10`): `xcolor[table] -> colortbl` (`\rowcolor`, `\rowcolors`, `\cellcolor`, `\columncolor`) and `xcolor[dvipsnames]`/`[svgnames]` (`RoyalBlue`, `ForestGreen`, `MidnightBlue`, `DarkSlateGray`, `FireBrick`).
2. `conflicts_with` (`10`): `algorithm` + `algorithm2e` (5); `algorithmic` + `algpseudocode` (5).
3. `load_before` (`10`): `cleveref` loaded before `amsmath` (5) or before `hyperref` (5).
4. `class_only` (`10`): `\chapter` in `article` (5, fix `report`); `\frontmatter`/`\mainmatter`/`\backmatter` in `article` (2, fix `book`); `\opening`/`\closing`/`\signature` in `article` (3, fix `letter`).

## Arms (matched budget: max 3 rounds each)
- `SELF_DEBUG`: task + broken code + `pdflatex` error log excerpt (up to 3 rounds).
- `SELF_DEBUG_GRAPH`: same + `data/error_guidance.jsonl` TeXFix-Bench category & verified TeXGraph multi-hop facts per round (up to 3 rounds).
- **Model:** Same model as E1 (`deepseek-flash` after balance top-up, or E2's chosen model if tested on the weak-model setting; exact model ID to be locked in `STATUS.md` with Ibra's `OK`).

## Primary Metric, Statistical Test & Decision Rule
- **Primary outcome:** Compile success within `<= 3` rounds (`pdflatex` TeX Live 2023 primary; TL2026 robustness reported separately).
- **Primary test:** Exact two-sided McNemar test on discordant pairs (`SELF_DEBUG_GRAPH` vs `SELF_DEBUG`, `n = 40`), `alpha = 0.05`, with exact Clopper–Pearson 95% intervals.
- **Secondary:** Per-family (`option_dep`, `conflicts_with`, `load_before`, `class_only`) descriptive compile counts, rounds and tokens to first compile, and body preservation (`difflib` ratio vs `golden_code` body).
- **Decision rule:** Claim multi-hop graph benefit only if `p < 0.05` in favor of `SELF_DEBUG_GRAPH` and body preservation is not worse. If both arms are `>= 90%`, report ceiling saturation on this model and test on E2's weaker model before concluding.
