@echo off
REM Re-run the 6 Pilot 3 R2 prompts that changed under graph v4 (qwen2.5:14b via Senopati), then score them.
REM The key is read from ..\senopati.env (one folder above the repo); it is never printed.
cd /d "%~dp0"
if not exist "..\senopati.env" (
  echo senopati.env not found in the folder above the repo. See the template in the chat.
  pause
  exit /b 1
)
python src\pilot3\run_senopati.py --prompts runs\pilot3_v4\prompts.jsonl --out runs\pilot3_v4\raw_qwen25_14b.jsonl --env-file ..\senopati.env --threads 2
if errorlevel 1 (
  echo Run failed.
  pause
  exit /b 1
)
python src\pilot3\score_p3.py runs\pilot3_v4\raw_qwen25_14b.jsonl
pause
