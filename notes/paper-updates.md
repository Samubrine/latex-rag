# Draft Paper Updates — Results & Discussion (`notes/paper-updates.md`)

Prepared by Antigravity (2026-12-01) for Claude to review and merge into the manuscript (`013-antigravity-pipeline.md` Phase 4). Every number below is directly observed in logged runs under TeX Live 2023 (local + Cloud where marked) and TeX Live 2026 (robustness, reported separately). Pilot 3 and E4 outputs are cross-checked on TL2023 local and TL2026 (awaiting Claude Cloud TL2023 primary verification per Rule 3).

---

## Results

### X.1 Pilot 3 — Single-Turn Graph-Guided vs. Compiler-Error Repair

#### A. Frontier Model (`Gemini 4 Hydrogen`, `n = 200`, `600` prompts)
Executed as a logged `G4` route deviation (`runs/pilot3/raw_hydrogen.jsonl`, `600/600` unique `ok` prompts) after `deepseek-flash` hit `HTTP 402 Insufficient Balance`. Local TL2023 (`runs/pilot3/score_hydrogen_tl2023_local.txt`, awaiting Claude Cloud TL2023 primary cross-check per Rule 3) and TL2026 (`runs/pilot3/score_hydrogen_tl2026.txt`) yield identical compile counts:

| Stratum | `R0_PLAIN` | `R1_ERR` | `R2_ERR_GRAPH` | `R1` vs `R2` Discordant | Exact McNemar `p` |
|---|---:|---:|---:|---|---:|
| Graph-informative (`n = 89`, primary) | 84 / 89 (94.4%) | 81 / 89 (91.0%) | 76 / 89 (85.4%) | 5 : 0 (`R1` > `R2`) | 0.0625 |
| Other (`n = 111`) | 106 / 111 (95.5%) | 106 / 111 (95.5%) | 105 / 111 (94.6%) | 1 : 0 (`R1` > `R2`) | 1.0000 |
| All (`n = 200`) | 190 / 200 (95.0%) | 187 / 200 (93.5%) | 181 / 200 (90.5%) | 6 : 0 (`R1` > `R2`) | 0.0312 |

- **Null + Regression Diagnosis:** On the primary stratum (`n = 89`, `p = 0.0625`), TeXGraph hints yield no benefit over compiler feedback (with `R1` already above `90%`). Across all 6 discordant items (`R1` passed, `R2` failed), the source invoked `\includegraphics` on missing placeholder files (`example.jpg`, `figure1`, `image.jpg`, `example-figure.png`): `R0`/`R1` inserted `\usepackage[demo]{graphicx}`, whereas `R2` followed the literal graph hint (`graphics, graphicx`) without `[demo]`, failing with `File '...' not found`.

#### B. Compact Open-Weight Model (`qwen2.5:14b`, Senopati, `n = 200`, `600` prompts)
Executed via Senopati LLM Gateway (`runs/pilot3/raw_qwen25_14b.jsonl`, `600/600` unique `ok`, `0` fail, `0` length). Local TL2023 (`runs/pilot3/score_qwen25_14b_tl2023_local.txt`, awaiting Claude Cloud TL2023 cross-check per Rule 3) and TL2026 (`runs/pilot3/score_qwen25_14b_tl2026.txt`) yield identical compile counts:

| Stratum | `R0_PLAIN` | `R1_ERR` | `R2_ERR_GRAPH` | `R1` vs `R2` Discordant | Exact McNemar `p` |
|---|---:|---:|---:|---|---:|
| Graph-informative (`n = 89`, primary) | 31 / 89 (34.8%) | 36 / 89 (40.4%) | **49 / 89 (55.1%)** | 3 : 16 (`R2` > `R1`) | **0.0044** |
| Other (`n = 111`) | 77 / 111 (69.4%) | 89 / 111 (80.2%) | 88 / 111 (79.3%) | 2 : 1 (`R1` > `R2`) | 1.0000 |
| All (`n = 200`) | 108 / 200 (54.0%) | 125 / 200 (62.5%) | **137 / 200 (68.5%)** | 5 : 17 (`R2` > `R1`) | **0.0169** |

- **Double Dissociation:** When TeXGraph constraint facts apply (`n = 89`), `R2_ERR_GRAPH` lifts single-turn compile rate by **`+14.6 pp`** over `R1_ERR` (`49/89` vs `36/89`, `p = 0.0044`) while keeping median body preservation at **`1.000`** (`1` gutted `< 0.5`) and reducing `Undefined control sequence.` failures across the `200` items from `42` (`R0`) and `37` (`R1`) down to **`13`** (`R2`). On the `n = 111` stratum with no matching graph facts, `R2_ERR_GRAPH` (`88/111`) matches `R1_ERR` (`89/111`, `p = 1.0`).
- **Baseline Sensitivity Check (`R0` -> `R1`):** Note compiler feedback alone helps on `other` (`89/111` vs `77/111`, `p = 0.0018`) where layout/tabular compiler diagnostics suffice, but does not significantly solve missing-symbol faults on `graph-informative` (`36/89` vs `31/89`, `p = 0.2668`) without graph facts.

### X.2 Multi-Hop Constraint Faults (E3: Frontier vs. Compact Open Model)
To isolate faults where `pdflatex` error messages omit the underlying package-option, conflict, load-order, or class constraint—motivated by GraphRAG-Bench ([arXiv:2506.05690](https://arxiv.org/abs/2506.05690)) and TeXFix-Bench's hard-track gating ([arXiv:2608.07617](https://arxiv.org/abs/2608.07617))—we constructed `40` compile-verified multi-hop faults (`10` each across `option_dep`, `conflicts_with`, `load_before`, `class_only`; `40/40` broken documents fail and `40/40` golden fixes compile under both TL2023 and TL2026).

| Model | Arm (max 3 rounds) | Compiled (TL2023) | 95% Clopper–Pearson CI | Mean Rounds | Median Preservation | Exact McNemar `p` |
|---|---|---:|---|---:|---:|---:|
| Gemini 4 Hydrogen (`inherit`) | `SELF_DEBUG` | 40 / 40 (100.0%) | [0.912, 1.000] | 1.000 | 1.000 | — |
| Gemini 4 Hydrogen (`inherit`) | `SELF_DEBUG_GRAPH` | 40 / 40 (100.0%) | [0.912, 1.000] | 1.000 | 1.000 | 1.000 |
| `qwen2.5:14b` (Senopati) | `SELF_DEBUG` | 37 / 40 (92.5%) | [0.796, 0.984] | 1.054 | 1.000 | — |
| `qwen2.5:14b` (Senopati) | `SELF_DEBUG_GRAPH` | 39 / 40 (97.5%) | [0.868, 0.999] | 1.051 | 1.000 | 0.625 |

- **TL2026 robustness:** Identical counts (`40/40` vs `40/40` for Gemini 4 Hydrogen; `37/40` vs `39/40`, `p = 0.625` for `qwen2.5:14b`).
- **Ceiling / Directional Result:** On Gemini 4 Hydrogen, both arms saturate at `40/40` on Round 1 (`p = 1.0`). On `qwen2.5:14b`, `SELF_DEBUG_GRAPH` solves `option_dep` (`10/10` vs `8/10`) and `conflicts_with` (`10/10` vs `9/10`, Round 1: `9/10` vs `7/10`) faster, but the overall 3-round difference (`39/40` vs `37/40`, `1` vs `3` discordant) is not statistically significant (`p = 0.625`) because `SELF_DEBUG` already exceeds `90%`.

### X.3 Held-Out Repair Loop with Error-Keyed Taxonomy Guidance (E1 on `qwen2.5:14b`)
We evaluated the matched-budget 3-round loop (`SELF_DEBUG` vs `SELF_DEBUG_GRAPH` backed by `data/error_guidance.jsonl`, mapping `pdflatex` logs to TeXFix-Bench's 18-category taxonomy and RTLFixer-style diagnostic rules) on the `n = 257` held-out eligible TeXpert older-model failures (`457` eligible minus `200` Pilot 3 items; `257/257` verified failing under TL2023).

| Model | Arm (max 3 rounds) | Round 1 | Round 2 | Round 3 (Primary) | 95% CI (R3) | Total Tokens | Median Pres. | Gutted (`< 0.5`) |
|---|---|---:|---:|---:|---|---:|---:|---:|
| `qwen2.5:14b` | `SELF_DEBUG` | 170 / 257 (66.1%) | 214 / 257 (83.3%) | **222 / 257 (86.4%)** | [0.816, 0.903] | 275,646 | 0.9973 | 5 |
| `qwen2.5:14b` | `SELF_DEBUG_GRAPH` | 197 / 257 (76.7%) | 227 / 257 (88.3%) | **234 / 257 (91.1%)** | [0.869, 0.942] | 280,504 | 0.9966 | 9 |

- **Primary statistical test (TL2023):** `SELF_DEBUG_GRAPH` beats `SELF_DEBUG` (`a_only = 3` vs `b_only = 15`, exact two-sided McNemar **`p = 0.0075`**) while improving Round-1 compile rate by **`+10.5 pp`** (`76.7%` vs `66.1%`) and reducing mean rounds when compiled (`1.188` vs `1.270`) at nearly identical token cost (`280.5k` vs `275.6k`, `+1.8%`) and unchanged median body preservation (`0.9966` vs `0.9973`).
- **TL2026 robustness:** `SELF_DEBUG` `223/257 (86.8%)` vs `SELF_DEBUG_GRAPH` `234/257 (91.1%)`, discordant `3` vs `14`, exact McNemar **`p = 0.0127`**.
- **Attribution (honest mechanism):** Because Pilot 3 already consumed all `89` items with `REQUIRES_PKG` / `REQUIRES_CLS` graph hits, `0` items in `E1` fired package-command graph edges. Inspecting the `15` vs `3` discordant pairs shows the gain came directly from `data/error_guidance.jsonl`'s TeXFix-Bench error-keyed diagnostics—specifically `FontEngineFault` (`+5`, advising `pdflatex` font packages instead of `fontspec`) and `PreambleMisuse`/`UndefinedEnvironment` (`+7`, diagnosing missing `\documentclass`).

### X.4 Graph Structure Ablation (E4: `qwen2.5:14b` on Pilot 3 Graph-Informative Items, `n = 89`)
To verify whether the `+14.6 pp` Pilot 3 gain (`49/89` vs `36/89`, `p = 0.0044`) depends on accurate graph edges rather than extra prompt text, we ablated `graph_candidates_v3.jsonl` (`drop_edge_fraction` in `{0.1, 0.2, 0.3}` across seeds `{101, 202, 303}`; `167` changed prompts evaluated live in `runs/e4/raw_qwen25_14b_changed.jsonl`, `634` prompt-identical rows reusing `R2_ERR_GRAPH` at `temperature = 0`). Both local TL2023 (`runs/e4/score_e4_tl2023.json`) and TL2026 (`runs/e4/score_e4_tl2026.json`) yield identical results:

| Dropout | Per-Seed Compiled (`/ 89`) | Mean / Pooled (`/ 267`) | Mean Rate (Pooled 95% CI) | Pooled vs `0%` (`0%`-only : drop-only) | Exact McNemar `p` |
|---|---|---|---|---|---:|
| `0%` (Full Graph) | `49` | `49 / 89` | `55.1%` ([0.441, 0.656]) | — (`R1_ERR` = `36 / 89`, `40.4%`) | `0.0044` (vs `R1`) |
| `10%` | `49, 49, 49` | `147 / 267` | `55.1%` ([0.489, 0.611]) | `0 : 0` | `1.0000` |
| `20%` | `41, 41, 47` | `129 / 267` | `48.3%` ([0.422, 0.545]) | `19 : 1` | **`4.0e-5`** |
| `30%` | `40, 39, 47` | `126 / 267` | `47.2%` ([0.411, 0.534]) | `22 : 1` | **`6.0e-6`** |

- **Monotonic degradation & causal confirmation:** Dropping `30%` of graph edges significantly degrades `R2_ERR_GRAPH` toward the `R1_ERR` baseline (`22` vs `1` discordant, `p = 6.0e-6`), with median body preservation unchanged at `1.000` and monotonic negative correlation across the 10 conditions (Spearman `rho = -0.8627, p = 0.0013`). At `10%` dropout only `4/4/12` prompts changed and compile rate held steady (`49/89`), whereas at `20%` and `30%` dropout lost edges eliminated critical `REQUIRES_PKG` hints, collapsing `S101`/`S202` down to `39–41/89` (no longer distinguishable from `R1_ERR` `36/89`, `p >= 0.34`).

---

## Discussion

1. **Where compiler feedback saturates vs. where external guidance helps (and can hurt).** Frontier models such as Gemini 4 Hydrogen already solve `40/40 (100%)` of controlled multi-hop faults on Round 1 and `81/89 (91.0%)` of graph-informative Pilot 3 failures from `pdflatex` error text alone. Moreover, incomplete graph hints can backfire on strong models: naming `graphicx` without `[demo]` nudged Gemini 4 Hydrogen away from `\usepackage[demo]{graphicx}` on 6 missing-image prompts (`p = 0.0312` across `n = 200`), echoing the incomplete-constrainer alignment risk discussed in our literature review (`notes/lit-review.md`). By contrast, on a compact open-weight 14B model (`qwen2.5:14b`) facing messy real-world failures (`n = 257`), Round-1 Self-Debug succeeds only `66.1%` of the time—consistent with Olausson et al. ([arXiv:2306.09896](https://arxiv.org/abs/2306.09896)), who find self-repair is bottlenecked by feedback quality—and adding deterministic error-keyed diagnostic guidance lifts Round-1 success to `76.7%` and 3-round success to `91.1%` (`p = 0.0075`).
2. **Separating graph edges from error-taxonomy guidance.** A critical lesson from E1 is attribution: error-keyed taxonomy rules (`FontEngineFault`, missing `\documentclass`) accounted for the E1 gain (`0` items hit `graph_candidates_v3.jsonl` package edges), whereas Pilot 3's 89-item stratum (`+14.6 pp`, `p = 0.0044`) and E4's monotonic degradation under random edge dropout (`49/89 -> 42.0/89`, `p = 6.0e-6`, Spearman `rho = -0.8627`) isolate the causal contribution of accurate `graph_candidates_v3.jsonl` edges.
3. **Compile safety vs. content preservation and future constrained decoding.** Even when `qwen2.5:14b` achieves `91.1%` compile success, `9` outputs in `SELF_DEBUG_GRAPH` (and `5` in `SELF_DEBUG`) exhibit body preservation `< 0.5`, echoing TeXFix-Bench's finding ([arXiv:2608.07617](https://arxiv.org/abs/2608.07617)) that compile success alone can hide destructive edits and IaC Graph RAG's "Correctness-Congruence Gap" ([arXiv:2512.14792](https://arxiv.org/abs/2512.14792)). Eliminating the remaining structural/symbol failures without destructive rewrites motivates decoding-time constraints (SynCode [arXiv:2403.01632](https://arxiv.org/abs/2403.01632); type-constrained decoding [arXiv:2504.09246](https://arxiv.org/abs/2504.09246)) on open-weight models where token logits are exposed.
