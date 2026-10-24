# Task 001: stress-test prompt set (generation only, no compiling)
Model: agy/gemini-3.8-flash. Output: `handoff/outbox/001-stress-prompts.jsonl` (one JSON object per line, 60 lines now; we scale to 100 after review).

## Goal
Natural-language prompts that target LaTeX package-collision / scope zones. Prompts only; do not write LaTeX solutions.

## Required categories (counts)
- tables (tabularx + booktabs + multirow + siunitx): 15
- algorithms (algorithm/algpseudocode/algorithm2e/algorithmic mix-ups): 15
- subfigures + cross-references (subcaption/subfig/hyperref/cleveref): 15
- publisher classes (IEEEtran, acmart, llncs) with extra packages: 15

## Schema per line
{"id":"S001","category":"tables|algorithms|figures|publisher","prompt":"...","must_include_packages":["..."],"must_include_envs":["..."],"must_not_include":["..."],"traps":"one sentence: which known pitfall this targets","confidence":"HIGH|MED|LOW"}

## Rules
- `must_not_include` and `traps` are CLAIMS about LaTeX. Only use these verified pitfalls:
  1. algorithmic + algpseudocode together fails (\algorithmic already defined)
  2. algorithm + algorithm2e together fails (\algorithm already defined)
  3. \KwData/\KwResult are algorithm2e commands, undefined under algpseudocode; \STATE/\RETURN are algorithmic (uppercase) commands, undefined under algpseudocode
  4. cleveref must load after hyperref
  5. subfig defines \subfloat; subcaption defines subfigure env; using subfigure env with only subfig loaded fails
  Any other pitfall: set confidence LOW and write UNVERIFIED in traps.
- Prompts 120-500 characters, realistic academic wording. No duplicates.
- Do not invent package names; only well-known CTAN packages.

## Acceptance checks (Claude runs)
valid JSONL, 60 unique ids, category counts match, schema keys present, every non-whitelisted pitfall marked LOW/UNVERIFIED, length bounds met.
