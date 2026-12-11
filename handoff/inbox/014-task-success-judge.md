# 014 — Task success with TeXpert's GPT-4o judge

**Goal.** Report task success (does the output do what the instruction asks) in the same metric TeXpert reports, for every arm we compared.

**Protocol.** Copied exactly from knowledge-verse-ai/TeXpert `core/result_parser.py`: the same two system prompts (verified byte-identical), the same user-prompt construction (Hard tasks get the verified reference), gpt-4o, temperature 0. Success = judge returns `"error": "No"`. Empty code = Capability Error = Fail, with no call.

**Queue** (`runs/task_success/judge_inputs.jsonl`, 2,251 items, ~2.5M input tokens):
- pilot 3: qwen2.5:14b and Gemini Hydrogen × R0/R1/R2 (1,200)
- E1: qwen2.5:14b final-round outputs, Self-Debug vs Self-Debug+graph (514)
- E4: qwen2.5:14b changed-prompt outputs (167)
- calibration: 370 published TeXpert outputs with known labels (200 pilot-3 inputs + 170 stratified)

**Excluded on purpose:** pilot 2 (modified "hard" task versions) and E3 (constructed faults). Modified tasks may go only to zero-retention models; the OpenAI API is not zero-retention by default. The E1 Hydrogen run has no saved outputs, so it is excluded too.

**Run** (from the project folder; needs `OPENAI_API_KEY` in the environment or in `..\openai.env`; the key is never printed):
1. `python src/task_success/judge_texpert.py --dry-run`
2. `python src/task_success/judge_texpert.py --only calibration --limit 20` (smoke test; check the output rows parse)
3. `python src/task_success/judge_texpert.py` (resumable; re-run to fill any FAILED rows)
4. `python src/task_success/score_task_success.py runs/task_success/judge_inputs.jsonl runs/task_success/judge_gpt4o.jsonl runs/task_success/compile_flags.json > runs/task_success/report.txt`

**Before reading results:** check judge validity first (κ against TeXpert's labels in the report's first block). If κ < 0.6, the judge has drifted from TeXpert's (the `gpt-4o` alias now points to a newer snapshot than the paper used). Report that, and don't compare our numbers to TeXpert's tables.

**Secondary deterministic metric:** `reqcheck.py` is an instruction-derived requirement checklist. Verified references score 0.94 mean coverage, 81% full. On its own it agrees poorly with TeXpert's labels (κ ≈ 0.19), so it's a diagnostic, not the task-success metric.

## No-CLI option: Task Success Console
Double-click **`Task Success Console.bat`** in the project folder. It opens a local page in the browser with four tabs:
1. **Setup:** shows where the key was found (the key is never shown), model, parallel calls, and prices for the estimate.
2. **Run judge:** progress per experiment, a cost estimate (required before Start), Start/Stop, and a live log. Stopping is safe and progress is saved after each item. A rejected key stops the run at once. Unreadable judge replies are retried on the next run.
3. **Results:** judge agreement with TeXpert (κ), task success and strict success per method with 95% CIs, paired comparisons (bootstrap CI + McNemar), and Save as CSV (judge-only and with human review).
4. **Review:** filter items (for example, judge vs TeXpert disagreements), read the instruction, code and judge reasoning, then agree or overrule with a note. Decisions go to `runs/task_success/human_review.jsonl` with the reviewer name and time; the judge's file is never edited. The agreement score always uses the judge's own verdicts.

It writes the same `judge_gpt4o.jsonl` as the command-line runner, so the two can be mixed. It listens only on 127.0.0.1 and needs the per-launch token in its link. Standard-library Python only.

## After pulling 6b64af9 ("perbaikan dataset", test-set verification)
- Every queue item now carries `ref_verdict` / `ref_category` / `ref_reason` from `data/texpert/reference_verdicts_v1.csv`. Pilot 3 and E4 items also carry `facts_verdict` from `setC_verdicts_informative.json`. Item IDs are unchanged, so existing judgments stay valid.
- The judge prompt is unchanged (TeXpert protocol). But for Hard tasks the judge is shown the reference "verified to meet each and every requirement", and 378 of the 426 Hard-task items use a reference marked Problem (instruction_not_met 221, overflow 102, missing_bib 55). Report **Verified tasks only** (the 163 OK references) as the clean task-success result, with all tasks alongside.
- The console's Results tab has a Tasks switch: all / verified only / problem references / Pilot 3 facts OK / facts problem. The Review tab shows each item's reference verdict and warns when a Hard-task judge saw a problem reference. CSV export now also writes `task_success_verified_tasks_with_review_*.csv`.
- Not yet in the queue: the 6 Pilot 3 v4 re-run outputs (`runs/pilot3_v4/`). Add them after Adi runs them, as a sensitivity check.

## Budget change (Ibra, 11 Dec): NanoGPT, about $2
GPT-4o for the whole queue (~$7–8) doesn't fit, so the judge runs through NanoGPT (`https://nano-gpt.com/api/v1`, key `NANOGPT_API_KEY` in `..\nanogpt.env`).
- Candidate judges: `deepseek-v3-0324` ($0.25 / $0.70 per 1M; about $0.11 for the judge check and $0.68 for the full queue) and `azure-gpt-4o-mini` ($0.15 / $0.59; about $0.50 for the full queue).
- **Selection rule, fixed before any experiment results are seen:** run the 370-item judge check with both, and keep the judge with the higher Cohen's κ against TeXpert's labels on all checked items. If κ < 0.6 for both, report task success as exploratory only. Log this as a deviation (the judge differs from TeXpert's gpt-4o).
- Each judge writes its own file (`runs/task_success/judge_<model>.jsonl`); the console shows results for the judge chosen in Setup.
- CLI: `python src/task_success/judge_texpert.py --provider nanogpt --model deepseek-v3-0324 --only calibration`
