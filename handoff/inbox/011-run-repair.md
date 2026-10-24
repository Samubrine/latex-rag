# Task 011 — run the repair arm (8 prompts) on this PC (Codex). Tier A. Authorised by the user: "hand things like this off to Codex".

Why: strongest rival to the card = show the model its compiler error once. These 8 prompts are the plain-arm (B1) failures from pilot 2, each with its code and the pdflatex error.

## Do
1. Verify sha256 of runs\pilot2\repair_prompts.jsonl = 48f1953f07c0928ed9ff9c58dba85d7cb7a489d5ce107724b009875a135dda8b. If different, STOP and log.
2. Run EXACTLY:
   `python src\pilot\run_pilot.py --prompts runs\pilot2\repair_prompts.jsonl --out runs\pilot2\repair_raw.jsonl --env-file ..\deepseek.env --model deepseek-flash --max-tokens 16000 --threads 4`
   Expected first line: `8 total, 0 done`. If different, STOP and log. Rerun if interrupted; if any finish==length, rerun once with --max-tokens 32000.
3. Write counts to `handoff\outbox\011-summary.json`; append one line to STATUS.md.

## Do NOT
- Print, echo, copy or open `..\deepseek.env` or the key. Edit prompts or src\pilot\*.py. Score or interpret.
