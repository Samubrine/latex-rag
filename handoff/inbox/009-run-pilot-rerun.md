# Task 009 — run the pilot rerun on this PC (Codex). Tier A. Authorised by the user (2026-10-19 03:20): "hand things like this off to Codex".

Why: the first run (runs/pilot1/raw.jsonl, 120 rows) had 17 rows cut off at max_tokens=4000 (finish == "length"; the model's reasoning ate the budget). `src/pilot/run_pilot.py` now has `--max-tokens` (default 16000) and treats finish=="length" rows as not done, so a rerun re-does only those 17.

## Do
1. `cd` to the project root (this folder). Run EXACTLY:
   `python src\pilot\run_pilot.py --env-file ..\deepseek.env --model deepseek-flash`
   Expected first line: `120 total, 103 done, running 17 with model deepseek-flash`. If it says something else, STOP and write what it said in STATUS.md.
2. Calls are slow (reasoning); allow up to ~15 minutes. If it is interrupted, run the same command again (resumable).
3. When it prints DONE, verify: every (task_id, arm) has an ok row whose LAST row has finish != "length". Print counts: rows total, keys, keys still finish=="length", FAIL lines. Write them to `handoff/outbox/009-summary.json`.
4. If some rows are still finish=="length" at 16000, rerun once with `--max-tokens 32000`. Do not go higher; report the rest.
5. Append one line to STATUS.md.

## Do NOT
- Do NOT print, echo, log, copy or open `..\deepseek.env` or the key. Do not put the key in any file inside this folder.
- Do NOT edit `runs/pilot1/prompts.jsonl`, `src/pilot/*.py`, or delete/rewrite earlier rows of `raw.jsonl` (append-only; the first run stays as the record).
- Do NOT change the model name, temperature or prompts.
- Do NOT score or interpret results. Claude scores them (the oracle is pdflatex on Claude's side).
