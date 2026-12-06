# Local TeX Live 2023 Calibration Log — 2026-11-29

Checked per `handoff/inbox/013-antigravity-pipeline.md` Rule 3:
> *"Before using the local TL2023 as primary, CALIBRATE: re-score pilot 2 locally (B1/RULES/CARD/REPAIR must give 47/51/52/53 of 55, matching Claude's cloud TL2023). If any count differs, log it and send raw files to Claude for primary scoring."*

## Command Run
```powershell
python src\pilot3\calibrate_pilot2.py . "D:\texlive\2023\bin\windows\pdflatex.exe"
```

## Observed vs Expected Counts
| Metric | Cloud TL2023 (expected) | Local TL2023 (`D:\texlive\2023`) | Match? |
|---|---:|---:|---|
| `B1` | 47 / 55 | **48 / 55** | **NO (+1)** |
| `RULES` | 51 / 55 | 51 / 55 | YES |
| `CARD` | 52 / 55 | 52 / 55 | YES |
| `REPAIR` | 6 / 8 | 6 / 8 | YES |
| `B1 + 1 repair` | 53 / 55 | 53 / 55 | YES |

## Root Cause of Mismatch
- Inspecting `runs/pilot2/scored_calibration.json` vs `runs/pilot2/repair_prompts.jsonl` shows that **`HARD_07163C33` (`B1`)** compiled locally (`True`) on `D:\texlive\2023\bin\windows\pdflatex.exe`, whereas on Claude's Cloud TL2023 it failed with:
  `! LaTeX Error: File 'biblatex.sty' not found.`
- Local TL2023 has `biblatex.sty` (and `csquotes.sty`) installed; Cloud TL2023 does not.

## Decision (Rule 3)
- Local TL2023 **cannot** be used as the primary oracle because `B1` differed (`48/55` vs `47/55`).
- Raw outputs (`runs/pilot3/raw.jsonl`, once Pilot 3 completes) must be sent to Claude for primary scoring on Cloud TL2023.
- Local TL2023 and Local TL2026 (`D:\texlive\2026\bin\windows\pdflatex.exe`) may be run for local sanity/robustness checks only, reported separately.
