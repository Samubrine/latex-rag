# Task 002: .cwl -> candidate edges (Tier A; independent of 001-b, may run in parallel)
Goal: parse TeXstudio completion files for the packages in `data/packages.txt` into a candidate graph. NO claims about conflicts.

## Steps
1. Sparse-clone ONLY the completion folder: `git clone --depth 1 --filter=blob:none --sparse https://github.com/texstudio-org/texstudio.git` then `git sparse-checkout set completion`. Put the clone OUTSIDE this workspace folder (e.g. a temp dir); delete it when done. Copy only the needed .cwl files (those matching data/packages.txt) into `data/cwl/` (small).
2. Write `src/cwl_parse.py` (stdlib only) that emits `data/graph_candidates.jsonl`, one line per edge or node.
3. Node types: PKG, CMD, ENV. Edges: REQUIRES_DEP (PKG->PKG from `#include:`), REQUIRES_PKG (CMD/ENV->PKG: the .cwl file the command is defined in), SCOPED_TO (CMD->ENV when a `#/envname` suffix is present), ARG_SCHEMA (CMD arguments parsed from `{}` and `[]` in the signature).
4. EVERY record must include `evidence`: {"file":"<name>.cwl","line":<int>} and `source`:"cwl". No record without evidence.
5. NO CONFLICTS_WITH and NO LOAD_BEFORE edges. Do not infer them. Those come from compile mining (Claude).
6. Write `tests/test_cwl_parse.py` with at least 8 assertions from real lines in algpseudocode.cwl (e.g. \If{condition}#/algorithmic must yield SCOPED_TO to ENV algorithmic) and run it. Save the test output to `handoff/outbox/002-test-output.txt`.
7. Write `handoff/outbox/002-summary.json`: counts of nodes/edges per type, list of packages in data/packages.txt that have NO .cwl file, and the command used.

## Rules
Everything from AGENTS.md applies. If a .cwl line is ambiguous, skip it and list it in `002-skipped.txt` with the reason; never guess.
## Acceptance (Claude)
tests pass on my re-run; I sample 30 random edges and check each against its cited file+line; zero edges without evidence; zero CONFLICTS_WITH/LOAD_BEFORE.
