# Autonomy policy: what Codex/Gemini may do unattended (Claude-owned)

Principle: hand off a task only if its correctness is decided by an oracle OTHER than the model's own statement
(compiler exit code, unit test, schema validator, hash, deterministic script). Model assertions are never evidence.

## Tier A: autonomous, gated by an oracle
- Parse .cwl -> candidate edges (REQUIRES_DEP from `#include:`, SCOPED_TO from `#/env`). Oracle: unit tests + Claude samples 30 edges.
- Retrieval pipeline code (seed grounding, conflict pruning, topological sort). Oracle: unit tests on tiny fixtures.
- Evaluation harness (generate -> compile -> parse log -> AST check -> CSV). Oracle: fixtures with known pass/fail.
- Stress prompts (001). Oracle: JSONL schema + whitelisted-pitfall rule.

## Tier B: Codex proposes, compiler/Claude confirms
- Any statement about LaTeX behaviour (conflicts, load order, forbidden commands). Becomes an edge only with
  `evidence` = `cwl:<file>:<line>` | `compile:<test-id>` (pdflatex log saved) | `claude-verified`. No evidence => rejected.
- Publisher-class rules (IEEEtran/acmart/llncs): need real class files + compile test.

## Tier C: never autonomous (Claude + Consensus only)
- Citations, bibliography, related-work text, novelty/gap claims, interpretation of results, abstract/paper prose.
- Codex may not edit ledger/, notes/lit-review.md, or any .bib.

## Hard gates
G1 Every reported number comes from a logged run: command, git hash, model id, seed, raw outputs saved. No hand-typed results.
G2 Freeze the eval set (SHA-256 in STATUS.md) before the first model-under-test run. No prompt edits after freeze.
G3 Gemini is the model under test AND the builder: it must not author ground truth, AST checkers or the judge for its own evaluation. Claude reviews all of those.
G4 Stop on first FAIL. Codex halts and writes the failure to STATUS.md; it does not self-fix past a failed gate.
G5 Budget: max 3 retries per task, outputs < 1 MB, no downloads beyond the sparse TeXstudio `completion/` folder.
G6 Contamination: TeXpert-derived prompts are labelled; held-out prompts (stress suite) reported separately.
G7 Each gate PASS is recorded by Claude in STATUS.md before the next numbered task is started.
