# Task 010 — run pilot 2 (hard subset, 165 prompts) on this PC (Codex). Tier A. Authorised by the user: "hand things like this off to Codex".

Why: pilot 1 was at a compile ceiling. Pilot 2 uses 55 tasks that older models mostly failed to compile (<=4 of 9 compiled; rule fixed from published data, not from DeepSeek). 3 arms each (B1, RULES, CARD) = 165 prompts.

## Do
1. From the project root: `mkdir runs\pilot2` is already done; files `runs\pilot2\prompts.jsonl`, `build_hard.py`, `hard_ids.json` were placed by Claude. Verify sha256 of prompts.jsonl = 850714077a88f8021f8b48cc824f22ba71c9ba210e7fc8dfcda290f743b33ff4. If it differs, STOP and note it in STATUS.md.
2. Run EXACTLY:
   `python src\pilot\run_pilot.py --prompts runs\pilot2\prompts.jsonl --out runs\pilot2\raw.jsonl --env-file ..\deepseek.env --model deepseek-flash --max-tokens 16000 --threads 4`
   Expected first line: `165 total, 0 done, running 165 ...`. If different, STOP and log.
3. Resumable: if interrupted, rerun the same command. Expect 20-40 min.
4. Afterwards: count rows, keys, keys still finish=="length", FAIL lines -> `handoff\outbox\010-summary.json`. If some remain length, rerun once with `--max-tokens 32000`.
5. Append one line to STATUS.md.

## Do NOT
- Print, echo, log, copy or open `..\deepseek.env` or the key.
- Edit prompts.jsonl or src\pilot\*.py, or rewrite earlier rows of raw.jsonl.
- Score or interpret results. Claude scores them.
