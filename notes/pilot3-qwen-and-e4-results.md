# Pilot 3 & E4 Results — `qwen2.5:14b` (Senopati)

Recorded: `2026-12-01`
Oracles: Local TeX Live 2023 (`D:\texlive\2023\bin\windows\pdflatex.exe`, awaiting Claude Cloud TL2023 primary cross-check per Rule 3) and TeX Live 2026 (`D:\texlive\2026\bin\windows\pdflatex.exe`, robustness check).

## 1. Pilot 3 (`n = 200`, `600` prompts)
Raw completions: `runs/pilot3/raw_qwen25_14b.jsonl` (`600/600` unique `ok`, `0` fail, `0` length).
Scored logs: `runs/pilot3/score_qwen25_14b_tl2023_local.txt` (`scored_qwen25_14b_tl2023_local.json`) and `runs/pilot3/score_qwen25_14b_tl2026.txt` (`scored_qwen25_14b_tl2026.json`). Both oracles give identical counts:

| Stratum | `R0_PLAIN` | `R1_ERR` | `R2_ERR_GRAPH` | `R1` vs `R2` Discordant | Exact McNemar `p` | Median Pres. (`R2`) | Gutted (`<0.5`) |
|---|---:|---:|---:|---|---:|---:|---:|
| Graph-informative (`n = 89`, primary) | 31 / 89 | 36 / 89 | **49 / 89** | 3 : 16 (`R2` > `R1`) | **0.0044** | 1.0 | 1 |
| Other (`n = 111`) | 77 / 111 | 89 / 111 | 88 / 111 | 2 : 1 (`R1` > `R2`) | 1.0 | 1.0 | 5 |
| All (`n = 200`) | 108 / 200 | 125 / 200 | **137 / 200** | 5 : 17 (`R2` > `R1`) | **0.0169** | 1.0 | 6 |

- Compiler feedback alone (`R0 -> R1`) helps significantly on `other` (`77/111 -> 89/111`, `p = 0.0018`), whereas on missing-symbol failures (`graph-informative`, `n = 89`) it yields `31/89 -> 36/89` (`p = 0.2668`). Adding TeXGraph constraint facts (`R2_ERR_GRAPH`) cuts `Undefined control sequence.` errors across all `200` items from `42` (`R0`) and `37` (`R1`) to `13` (`R2`), driving the `+14.6 pp` lift on `graph-informative` (`p = 0.0044`).

## 2. E4 Graph Structure Ablation (`n = 89`, `qwen2.5:14b`)
- Frozen metadata: `runs/e4/prompts_meta.jsonl` (`801` condition rows, SHA-256 `bf323f13...`).
- Frozen changed prompts: `runs/e4/prompts_changed.jsonl` (`167` changed prompts, SHA-256 `0baaa565...`).
- Raw completions: `runs/e4/raw_qwen25_14b_changed.jsonl` (`167/167` unique `ok`, `finish != 'length'`; `634` prompt-identical rows reuse `R2_ERR_GRAPH` at `temperature = 0`).
- Scored outputs: `runs/e4/score_e4_tl2023.json` and `runs/e4/score_e4_tl2026.json` (`189` unique programs compiled; TL2023 == TL2026 identical on all metrics).

| Dropout | Seeds (`101, 202, 303`) Compiled `/ 89` | Pooled `/ 267` | Mean Rate | Pooled 95% CI | Pooled vs `0%` (`0%` only : drop only) | Exact McNemar `p` |
|---|---|---|---|---|---:|---:|
| `0%` (`R2_ERR_GRAPH`) | `49` | `49 / 89` | `55.1%` | [0.4414, 0.6562] | — | — |
| `10%` | `49, 49, 49` | `147 / 267` | `55.1%` | [0.4887, 0.6112] | `0 : 0` | `1.0000` |
| `20%` | `41, 41, 47` | `129 / 267` | `48.3%` | [0.4218, 0.5449] | `19 : 1` | **`4.0e-5`** |
| `30%` | `40, 39, 47` | `126 / 267` | `47.2%` | [0.4108, 0.5337] | `22 : 1` | **`6.0e-6`** |

- Spearman rank correlation across the 10 conditions (`0%` + 9 ablated runs): **`rho = -0.8627, p = 0.001311`** (across the 4 fraction means: `rho = -0.9487, p = 0.051317`).
- By `30%` dropout, `S101` (`40/89`, vs `R1_ERR` `p = 0.3438`) and `S202` (`39/89`, vs `R1_ERR` `p = 0.5078`) drop statistically indistinguishable from error-only `R1_ERR` (`36/89`), confirming that accurate graph edges cause the Pilot 3 `R2_ERR_GRAPH` gain.
