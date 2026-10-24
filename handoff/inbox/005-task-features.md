# Task 005 — deterministic feature table for TeXpert reference solutions (Codex). No LLM.

Input: `data/external/TeXpert_Dataset.xlsx` (sha256 must equal 9f771cba6172edd5567de88e98b5ab0e07ff4014bbfc40e01d2fd86196c79681), `data/texpert/compiled_texpert.jsonl` (use only rows where status is ok; key format `reference|REF|<Class>|<ID>`). Strip Markdown fences with the function in `src/texpert_extract.py`.

Output `data/texpert/task_features.jsonl`, one row per eligible task:
`{"id","cls","packages":[...],"package_options":{pkg:[opts]},"envs":[...],"cmds":[...],"n_packages","documentclass","documentclass_options":[...]}`
Rules: regex over the reference only; `envs` from `\begin{name}`; `cmds` from `\name` tokens excluding a stoplist you document. No inference, no guessing intent.

Also write `data/texpert/coverage.json`: for the 61 packages in `data/packages.txt`, how many eligible tasks use each; list of packages used by tasks that are NOT in the 61 (with counts); share of tasks whose packages are all inside the 61.
Tests (`tests/test_features.py`): row count equals eligible count; every package listed appears verbatim in its reference; determinism. Print sha256 of the jsonl. Append to STATUS.md.
