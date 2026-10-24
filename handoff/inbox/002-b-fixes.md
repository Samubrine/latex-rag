# Task 002-b: fix 002 (Claude review: mechanical PASS, semantic FAIL)
Inputs: src/cwl_parse.py, data/cwl/, data/graph_candidates.jsonl. Outputs: updated src/cwl_parse.py, data/graph_candidates_v2.jsonl (keep v1 untouched), tests, handoff/outbox/002-b-summary.json.

## Defects (found by Claude, with evidence)
1. 74/164 REQUIRES_DEP edges are inside `#ifOption:` blocks but emitted as unconditional (hyperref.cwl lines 25-47, subcaption.cwl lines 88-123).
2. 3,162 of 7,866 node rows are duplicates of (type,id).
3. 4,192 CMD/ENV/ARG edges are inside `#ifOption:` blocks and carry no condition.
4. \State is NOT in algpseudocode.cwl; it arrives through `#include:algorithmicx`, which is not in data/cwl. Include closure is missing.

## Required changes
- Add a `condition` field to EVERY edge and node: the full text after `#ifOption:` of the innermost enclosing block, else null. Handle nested blocks with a stack. Unconditional deps are those with condition null.
- Deduplicate nodes by (node_type,id): one record with `evidence` = first occurrence and `evidence_all` = list of all {file,line}. Report before/after counts.
- Include closure: for every `#include:X` seen with condition null (depth <= 2), fetch X.cwl from the sparse TeXstudio completion folder if it exists (same method as 002, clone outside workspace, delete after) and copy into data/cwl_inc/. Parse it too, tagging each record `via_include`: "<parent package>". Do NOT add these packages to data/packages.txt.
- Do not guess marker semantics. Read TeXstudio's "Description of the cwl format" (in the TeXstudio repo, find it under utilities/manual or the docs source) and write `notes/cwl-format.md` listing each marker you handle (`#include:`, `#ifOption:`, `#endif`, `#keyvals`, `#/env`, `#*`, `#c`, etc.) with a quote of at most 15 words and the file path + line of the doc. If a marker is not documented, record it as UNDOCUMENTED and do not interpret it.
- Still NO CONFLICTS_WITH / LOAD_BEFORE. Still every record needs evidence.

## Oracle tests (from Claude's pdflatex runs; add to tests/ and run)
- (\State, algorithmic) resolves to package algpseudocode via include closure (via_include = algorithmicx) OR is reported as UNRESOLVED with a note; do not fake it.
- \STATE, \RETURN, \KwData, \KwResult have NO REQUIRES_PKG edge to algpseudocode.
- \KwData and \KwResult have REQUIRES_PKG to algorithm2e.
- (hyperref -> backref) has condition "backref" ; (hyperref -> url) has condition null.
- No duplicate (node_type,id) rows.
Save test output to handoff/outbox/002-b-test-output.txt and counts to 002-b-summary.json.

## Acceptance (Claude)
tests pass on my re-run; zero unconditional edges inside #ifOption blocks (I recompute); node duplicates = 0; 30 random edges checked incl. via_include ones; notes/cwl-format.md quotes verified against the source.
