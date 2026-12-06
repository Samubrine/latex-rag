# Experiment E4 — Graph Structure Ablation (PRE-REGISTERED)

Status: **COMPLETE (`2026-12-01`) on `qwen2.5:14b` Pilot 3 `graph-informative` (`n = 89`), dual-oracle TL2023 + TL2026.**

## Hypothesis
If error-keyed TeXGraph guidance improves repair beyond error-only feedback, the gain is driven by **accurate graph edges** (`REQUIRES_PKG`, `REQUIRES_CLS`, `REQUIRES_DEP`) rather than extra prompt text or generic diagnostic wording. Randomly removing 10%, 20%, and 30% of graph edges will monotonically degrade the graph-guided arm's compile rate toward the `R1_ERR` baseline (mirroring the incompleteness sensitivity check in methodology amendment M4 / `notes/lit-review.md`).

## Design
- **Target dataset & model:** Pilot 3 `graph-informative` stratum (`n = 89`, `R2_ERR_GRAPH` vs `R1_ERR` on `qwen2.5:14b`, where `0%` dropout achieved `49/89` vs `36/89`, exact McNemar `p = 0.0044`, and every item carries live `graph_candidates_v3.jsonl` constraint facts — unlike E1 where `0/257` items hit package/command edges).
- **Prompt generation (`src/e4/build_e4.py`):** Verified `0%` edge dropout reproduces `89/89` `R2_ERR_GRAPH` prompts in `runs/pilot3/prompts.jsonl` byte-for-byte (`0` mismatches).
  - Frozen `runs/e4/prompts_meta.jsonl` (`801` condition rows = `89` items x `3` fractions x `3` seeds, storing facts, changed flag, and prompt SHA-256 without duplicating untouched prompts): SHA-256 `bf323f13a2b0ee4368fcf6d3c4d45c6b35428cda47f790445ff5c9fa10e073a1`.
  - Frozen `runs/e4/prompts_changed.jsonl` (`167` changed prompts; `634` prompt-identical items reuse exact `0%` `R2_ERR_GRAPH` completions at `temperature=0` to avoid API variance on untouched prompts): SHA-256 `0baaa5655d160ae9516fd35d24000f1f0cb1deb8423aeb1c37fadc4227a3a2ae`.
- **Ablation conditions (via `GraphKnowledge(drop_edge_fraction=f, seed=s)` in `src/e1/error_guidance.py`):**
  - `0%` dropped (full `graph_candidates_v3.jsonl`, `49/89` on TL2023/TL2026)
  - `10%` edges randomly dropped (3 seeds: `101, 202, 303`; `4, 4, 12` prompts changed)
  - `20%` edges randomly dropped (3 seeds: `101, 202, 303`; `22, 28, 18` prompts changed)
  - `30%` edges randomly dropped (3 seeds: `101, 202, 303`; `24, 34, 21` prompts changed)
  Notice `R1_ERR` error excerpt and instruction wording remain identical across conditions; only the retrieved TeXGraph facts block changes under edge dropout.

## Primary Metric, Statistical Test & Decision Rule
- **Primary outcome:** Compile success within 3 rounds (`pdflatex` TeX Live 2023).
- **Primary test:** Paired exact two-sided McNemar test comparing pooled `30%`-dropped vs `0%`-full on matched items (and Spearman/monotonicity check across `0% -> 10% -> 20% -> 30%` mean compile rates across the 3 seeds), `alpha = 0.05`, with Clopper–Pearson 95% intervals.
- **Decision rule:**
  - If `0%` beats `SELF_DEBUG` significantly AND `30%` edge dropout significantly reduces compile rate (`p < 0.05`) toward `SELF_DEBUG`, conclude the structured graph facts themselves drive the gain.
  - If `30%` edge dropout does not degrade performance relative to `0%`, report honestly that generic error-category guidance or model priors—rather than graph completeness—account for the observed effect.
