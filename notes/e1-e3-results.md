# E1–E3 Experimental Results (Completed Runs — 2026-11-30)

All runs below are complete (`0` API failures on finished datasets), scored under both local **TeX Live 2023** (`D:\texlive\2023\bin\windows\pdflatex.exe`) and **TeX Live 2026** (`D:\texlive\2026\bin\windows\pdflatex.exe`, robustness check, reported separately per `013` Rule 3).

---

## 1. E3 — Multi-Hop Fault Set (`n = 40`, 10 per family, max 3 rounds)

Dataset: `data/e3_multihop_faults.jsonl` (`SHA-256: 9698e9ce10b66e84dcc756f242c8f183fac65b7e8ded31e6fbd954a3449bc90f`). Every item fails when injected (`40/40`) and compiles with its golden fix (`40/40`) on both TL2023 and TL2026.

### A. Gemini 4 Hydrogen (`inherit`, minimal reasoning via `run_workflow`)
- **TL2023** (`runs/e3/score_hydrogen.json`):
  - `SELF_DEBUG`: **40 / 40 (100.0%)**, 95% CI `[0.9119, 1.0000]`, mean rounds `1.000`, median body preservation `1.0000`, gutted (`< 0.5`): `0`.
  - `SELF_DEBUG_GRAPH`: **40 / 40 (100.0%)**, 95% CI `[0.9119, 1.0000]`, mean rounds `1.000`, median body preservation `1.0000`, gutted (`< 0.5`): `0`.
  - Paired McNemar: `0` vs `0`, `p = 1.0`.
- **TL2026 robustness** (`runs/e3/score_hydrogen_tl2026.json`): identical (`40/40` vs `40/40`, `p = 1.0`).
- **Interpretation:** Complete Round-1 compile ceiling on Gemini 4 Hydrogen; multi-hop `pdflatex` error messages suffice for a frontier model on 40-item self-contained faults.

### B. E2 Weak/Small Model — Senopati `qwen2.5:14b`
- **TL2023** (`runs/e2/score_qwen25_14b_e3.json`):
  - `SELF_DEBUG`: **37 / 40 (92.5%)**, 95% CI `[0.7961, 0.9843]`, mean rounds `1.054`, total tokens `18,856`, median preservation `1.0000`, gutted: `0`.
  - `SELF_DEBUG_GRAPH`: **39 / 40 (97.5%)**, 95% CI `[0.8684, 0.9994]`, mean rounds `1.051`, total tokens `20,478`, median preservation `1.0000`, gutted: `0`.
  - Paired McNemar: `a_only = 1` vs `b_only = 3`, exact two-sided `p = 0.625`.
  - **By round & category (TL2023):**
    - Round 1: `SELF_DEBUG 35/40 (87.5%)` vs `SELF_DEBUG_GRAPH 38/40 (95.0%)` (`option_dep`: `8/10` vs `10/10`; `conflicts_with`: `7/10` vs `9/10`; `load_before`: `10/10` vs `10/10`; `class_only`: `10/10` vs `9/10`).
    - By Round 3: `option_dep` remained `8/10` vs `10/10`; `conflicts_with` `9/10` vs `10/10`; `class_only` `10/10` vs `9/10`.
- **TL2026 robustness** (`runs/e2/score_qwen25_14b_e3_tl2026.json`): identical (`37/40` vs `39/40`, `p = 0.625`).
- **Interpretation:** Directionally favors `SELF_DEBUG_GRAPH` on `option_dep` (`10/10` vs `8/10`) and Round-1 speed, but not statistically significant (`p = 0.625`) because even 14B `qwen2.5` hits `92.5%` (`> 90%` ceiling) within 3 rounds on E3.

---

## 2. E1 — Held-Out Real Older-Model Failures (`n = 257`, max 3 rounds) on `qwen2.5:14b`

Items: `runs/e1/items.json` (`457` eligible minus `200` Pilot 3 items = `257`, `SHA-256: da892748e2739d1efe327e8c36408bedd9841a38834d33ad8622b2283e1bbc1b`).

- **TL2023** (`runs/e2/score_qwen25_14b_e1.json`, `734` API-ok rows, `0` fail, `0` truncated):
  - `SELF_DEBUG`: **222 / 257 (86.38%)**, 95% CI `[0.8157, 0.9033]`, mean rounds `1.270`, total tokens `275,646`, median preservation `0.9973`, gutted (`< 0.5`): `5`.
  - `SELF_DEBUG_GRAPH`: **234 / 257 (91.05%)**, 95% CI `[0.8687, 0.9424]`, mean rounds `1.188`, total tokens `280,504`, median preservation `0.9966`, gutted (`< 0.5`): `9`.
  - **Paired McNemar:** `a_only = 3` vs `b_only = 15`, exact two-sided **`p = 0.0075`** (`< 0.05`).
  - **Round-by-round compile progression:**
    - Round 1: `170/257 (66.1%)` vs `197/257 (76.7%)` (**+10.5 pp**)
    - Round 2: `214/257 (83.3%)` vs `227/257 (88.3%)`
    - Round 3: `222/257 (86.4%)` vs `234/257 (91.1%)`
  - **Where the gain came from (`b_only = 15` vs `a_only = 3`):**
    - `PreambleMisuse` (`+5`, missing `\documentclass` boundary diagnostic)
    - `FontEngineFault` (`+5`, `fontspec` under `pdflatex` guidance from `data/error_guidance.jsonl`)
    - `UndefinedEnvironment` (`+2` vs `-1`), `OtherFatalCompile` (`+1` vs `-2`), `UndefinedControlSequence` (`+1`), `PackageOptionClash` (`+1`).
- **TL2026 robustness** (`runs/e2/score_qwen25_14b_e1_tl2026.json`):
  - `SELF_DEBUG` **223 / 257 (86.77%)** vs `SELF_DEBUG_GRAPH` **234 / 257 (91.05%)**, discordant `3` vs `14`, exact McNemar **`p = 0.0127`**.
- **Honest Mechanistic Scope Note:** As pre-registered in `notes/e1-plan.md`, Pilot 3 already consumed all `89` graph-informative items (`REQUIRES_PKG`/`REQUIRES_CLS`), so `0` items in `E1` used `graph_candidates_v3.jsonl` package edges. Therefore, `qwen2.5:14b`'s significant gain on E1 (`+4.67 pp` at Round 3, `p = 0.0075`; `+10.5 pp` at Round 1) is driven by **error-keyed TeXFix-Bench diagnostic rules (`data/error_guidance.jsonl`) and preamble/boundary checks**, not by package-command graph edges.

---

## 3. Pending / In-Progress Runs
- **Pilot 3 (`qwen2.5:14b`):** running on Senopati (`runs/pilot3/raw_qwen25_14b.jsonl`) — tests the 89 graph-informative items where `graph_candidates_v3.jsonl` package edges fire.
- **Pilot 3 (`Gemini 4 Hydrogen`):** `473 / 600` completed (`127` remaining for next 3-hour Pro quota window); primary scoring on Cloud TL2023 per Rule 3.
- **E4 (Structure ablation):** Pending Pilot 3 `qwen2.5:14b` outcome to select the dataset where `graph_candidates_v3.jsonl` package edges actually drive a non-ceiling gain.
