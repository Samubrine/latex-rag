# Pilot 3 Results — Gemini 4 Hydrogen (`runs/pilot3/raw_hydrogen.jsonl`)

Status: **600 / 600 prompts completed** (`runs/pilot3/raw_hydrogen.jsonl`, `1,027` total rows including earlier `HTTP 429` retries; `600/600` unique `ok` keys).
- **Deviation (G4, logged in `STATUS.md`):** Executed with Gemini 4 Hydrogen (`model="inherit"` via `run_workflow`, minimal reasoning prompt) instead of `deepseek-flash` after `..\deepseek.env` hit `HTTP 402 Insufficient Balance`.
- **Oracle Status (Rule 3):** Scored locally with `D:\texlive\2023\bin\windows\pdflatex.exe` (`runs/pilot3/score_hydrogen_tl2023_local.txt`) and `D:\texlive\2026\bin\windows\pdflatex.exe` (`runs/pilot3/score_hydrogen_tl2026.txt`). Because local TL2023 failed Pilot 2 calibration on `biblatex.sty` (`48/55` vs `47/55`), `runs/pilot3/raw_hydrogen.jsonl` remains flagged for Claude's Cloud TL2023 primary cross-check (though Pilot 3 already excluded `biblatex` items). TL2023 local and TL2026 produced **identical** compile counts on all 600 outputs.

## Summary Counts (TL2023 Local & TL2026 Identical)
| Stratum | `R0_PLAIN` | `R1_ERR` | `R2_ERR_GRAPH` | `R1` vs `R2` Discordant (`R1`-only : `R2`-only) | Exact McNemar `p` |
|---|---:|---:|---:|---|---:|
| **Graph-informative (`n = 89`, primary)** | 84 / 89 (94.4%) | 81 / 89 (91.0%) | 76 / 89 (85.4%) | 5 : 0 | 0.0625 |
| Other (`n = 111`) | 106 / 111 (95.5%) | 106 / 111 (95.5%) | 105 / 111 (94.6%) | 1 : 0 | 1.0000 |
| All (`n = 200`) | 190 / 200 (95.0%) | 187 / 200 (93.5%) | 181 / 200 (90.5%) | 6 : 0 | 0.0312 |

- **Preservation (`all`, `n = 200`):** Median body preservation `0.992` (`R0_PLAIN`), `1.000` (`R1_ERR`), `1.000` (`R2_ERR_GRAPH`); gutted (`< 0.5`): `12`, `11`, `12` (`4`–`5` in `graph-informative`).

## Root Cause of the `6 : 0` Regression (`R1_ERR` vs `R2_ERR_GRAPH`)
All 6 items where `R1_ERR` compiled and `R2_ERR_GRAPH` failed (`P3_Codestral_Average_B81C7A6E`, `P3_GPT-4o-mini_Simple_3091D7CA`, `P3_GPT-4o_Simple_05DF6863`, `P3_GPT-4o_Simple_3091D7CA`, `P3_Gemini-1.5-Flash_Average_47FF305F`, `P3_Gemini-1.5-Flash_Simple_B93995DB`) invoke `\includegraphics{example.jpg|figure1|image.jpg|example-figure.png}` without loading `graphicx`:
- `R0_PLAIN` and `R1_ERR` added **`\usepackage[demo]{graphicx}`**, allowing `pdflatex` to substitute a placeholder box and compile without external image files.
- `R2_ERR_GRAPH` received the literal graph fact `` `\includegraphics` is provided by package(s): graphics, graphicx (none of these is loaded) `` (5 of 6 items) and emitted bare **`\usepackage{graphicx}`** without `[demo]`, causing `pdflatex` to fail on `File '...' not found`.
- **Interpretation (per pre-registered rule):** On the primary stratum (`n = 89`, `p = 0.0625`), graph facts provided **no measurable benefit** over compiler feedback (and both `R1` and `R2` are near the 90% ceiling, with bare `graphicx` hints hurting by suppressing `[demo]`).
