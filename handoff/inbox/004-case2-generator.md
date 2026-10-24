# Task 004 — Case 2 modified-task generator (for Codex). Tier A with oracle; do NOT call any LLM.

Read AGENTS.md first. Inputs: `data/texpert/texpert_tasks.jsonl` is NOT in this folder (licence/size); obtain `TeXpert_Dataset.xlsx` from the user's copy of github.com/knowledge-verse-ai/TeXpert (commit 32accdb) and place at `data/external/TeXpert_Dataset.xlsx`. Verify sha256 = 9f771cba6172edd5567de88e98b5ab0e07ff4014bbfc40e01d2fd86196c79681; if different, STOP and write that in STATUS.md.
Also use `data/texpert/compiled_texpert.jsonl` (keys `reference|REF|<Class>|<ID>`; field `status` = ok for 245 tasks). Only tasks with `status == ok` are eligible.

## Build
`src/make_modified.py` producing `data/modified/tasks_v1.jsonl`, one row per (original task, transform):
`{"id","orig_id","transform","instruction","reference_code","checks":[...],"notes"}`

Transforms (deterministic, seeded with 20261018, pure Python string/regex only):
- T1 rename: replace quoted strings / numbers / `\label` names / author-title-like literals in BOTH instruction and reference consistently. Only literals that appear verbatim in both.
- T2 reorder: reorder independent enumerated requirements in the instruction only when the instruction is a numbered or bulleted list; reference unchanged.
- T3 skip for now (package-family swap needs a verified checker; do not invent).

## Checks (the `checks` field)
Machine-checkable assertions generated from the reference, e.g. `{"type":"contains_env","name":"tabular"}`, `{"type":"contains_cmd","name":"\\section"}`, `{"type":"literal_present","text":"..."}`. Derive ONLY from tokens present in the reference. No semantic claims.

## Oracle tests (write `tests/test_modified.py`, output to `handoff/outbox/004-test-output.txt`)
1. Every `reference_code` compiles with pdflatex (`-interaction=nonstopmode -halt-on-error -no-shell-escape`) — report pass count; drop failures into `004-dropped.txt` with reason. (If pdflatex is unavailable on your machine say UNVERIFIED and skip; Claude will run it.)
2. Each check holds on its own reference.
3. Each modified instruction differs from the original; each literal replaced in the instruction also appears in the new reference.
4. Determinism: running twice gives byte-identical output; print sha256.
5. Report counts per transform and per original class. Do not tune the transforms to hit a target count.

## Do not
Invent difficulty claims. Do not describe modified tasks as "equivalent"; that is tested later with models. Do not touch `ledger/`.
Outputs: `data/modified/tasks_v1.jsonl`, `handoff/outbox/004-summary.json`, `004-test-output.txt`, `004-dropped.txt`; append one line to STATUS.md.
