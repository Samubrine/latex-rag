# Experiment E2 — Weak / Small-Model Error-Keyed Graph Repair (PRE-REGISTERED)

Status: **COMPLETE (2026-11-30, LOGGED MODEL DEVIATION AUTHORIZED IN CHAT & `STATUS.md`).**

## Verified Model Selection & Logged Deviation
Originally inspected OpenCode Zen (`opencode/hy4-flash-free`, zero-retention) via `https://opencode.ai/docs/zen/`. Following user instruction on `2026-11-30 03:35` (`STATUS.md` lines 60-61) to abandon `opencode`/`ocx` due to `30k`-token overhead and CLI hangs, the weak/compact open-weight model executed for E2 (and Pilot 3 / E4) is **`qwen2.5:14b`** via the Senopati LLM Gateway (`https://senopati.lab-alpro.com/llm-gateway/v1`, key in external `..\senopati.env`).

## Items & Arms
- **Items:** E3 multi-hop fault set (`data/e3_multihop_faults.jsonl`, `n = 40`, SHA-256 `9698e9ce10b66e84dcc756f242c8f183fac65b7e8ded31e6fbd954a3449bc90f`) AND/OR E1 held-out pool (`runs/e1/items.json`, `n = 257`, SHA-256 `da892748e2739d1efe327e8c36408bedd9841a38834d33ad8622b2283e1bbc1b`).
- **Arms (matched budget, max 3 rounds each):**
  - `SELF_DEBUG`: task + broken code + `pdflatex` error message + log excerpt (up to 3 rounds).
  - `SELF_DEBUG_GRAPH`: same + `data/error_guidance.jsonl` TeXFix-Bench category & verified TeXGraph facts per round (up to 3 rounds).

## Primary Metric, Statistical Test & Decision Rule
- **Primary outcome:** Compile success within 3 rounds (`pdflatex` TeX Live 2023, `-interaction=nonstopmode -halt-on-error -no-shell-escape`).
- **Primary test:** Exact two-sided McNemar test (binomial on discordant pairs) comparing `SELF_DEBUG_GRAPH` vs `SELF_DEBUG`, `alpha = 0.05`, with Clopper–Pearson 95% intervals.
- **Secondary:** Rounds to first compile, completion/total tokens to first compile (Olausson budget check), and body preservation (`difflib` ratio on `\begin{document}...\end{document}`, reporting median and `< 0.5` gutted share).
- **Decision rule:** Claim weak-model graph benefit only if `p < 0.05` in favor of `SELF_DEBUG_GRAPH`, preservation is not worse, and baseline `SELF_DEBUG` is `< 90%` (no ceiling).
