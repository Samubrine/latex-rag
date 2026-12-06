# Task 012 — run pilot 3 repair prompts (600) on this PC. Tier A. Authorised by the user.

Why: graph-guided repair vs compiler-error repair (notes/pilot3-plan.md, frozen).

## Do
1. Verify sha256 of runs\pilot3\prompts.jsonl = ec9b703121f48ab4e9f0c02957a992063a3070c1c41727fe03223be07beb0848. If different, STOP and log.
2. Run EXACTLY:
   `python src\pilot\run_pilot.py --prompts runs\pilot3\prompts.jsonl --out runs\pilot3\raw.jsonl --env-file ..\deepseek.env --model deepseek-flash --max-tokens 16000 --threads 6`
   Expected first line: `600 total, 0 done`. If different, STOP and log. Rerun the same command if interrupted (it resumes). If any rows have finish==length, rerun once with --max-tokens 32000.
3. Write counts to `handoff\outbox\012-summary.json` (rows_total, keys_total, expected_keys=600, keys_still_length, fail_lines) and append one line to STATUS.md.

## Do NOT
- Print, echo, copy or open `..\deepseek.env` or the key. Edit prompts or src\pilot\*.py. Score or interpret.
