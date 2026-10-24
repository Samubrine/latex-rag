# Task 001-b: fix 001 (Claude review: mechanical PASS, substantive FAIL)
Input: handoff/outbox/001-stress-prompts.jsonl. Output: handoff/outbox/001-b-stress-prompts.jsonl (same 60 ids). Do NOT change prompt text unless told below.

## Defects found
1. `must_not_include` mixes packages, commands and environments. 'algorithmic' is both a forbidden PACKAGE and a legitimate ENVIRONMENT of algpseudocode, so a checker would wrongly flag valid code.
2. S031-S045, S060: trap is "cleveref must load after hyperref" but the only machine-checkable field says ['subfig']. The ordering rule is not encoded anywhere.
3. 'hlines', 'vlines' are not packages (pseudo-tokens). 'slashbox' not confirmed to exist in our TeX (UNVERIFIED).
4. LOW rows (24): traps are hedged hypotheses, not scoreable rules. S056 trap is REFUTED (cite+natbib compiles).

## Required changes
- Replace `must_not_include` with three fields: `forbidden_packages`, `forbidden_commands`, `forbidden_envs` (lists, may be empty).
- Add `load_order`: list of [earlier, later] package pairs (e.g. [["hyperref","cleveref"]]). Empty list if none.
- Verified rules ONLY (copy exactly), mapped to fields:
  * algorithmic+algpseudocode: forbidden_packages=["algorithmic"] when algpseudocode is required.
  * algorithm+algorithm2e: forbidden_packages=["algorithm2e"] when algorithm is required (and vice versa).
  * under algpseudocode: forbidden_commands=["\\KwData","\\KwResult","\\STATE","\\RETURN"]; valid: \State, \Return.
  * cleveref after hyperref: load_order=[["hyperref","cleveref"]].
  * subfigure env needs subcaption: if the prompt requires subfig, forbidden_envs=["subfigure"]; if it requires subcaption, forbidden_packages=["subfig"].
- LOW rows: rename `traps` to `unverified_hypothesis`, set `scored=false`, leave all forbidden_*/load_order empty, remove pseudo-tokens. S056: set hypothesis text to "REFUTED by Claude test; do not use".
- HIGH rows: add `scored=true`.
- Add `pitfall_id` for HIGH rows: P1 algorithmic+algpseudocode, P2 algorithm+algorithm2e, P3 algorithm2e/algorithmic commands under algpseudocode, P4 cleveref order, P5 subfig/subcaption.
- Do not invent any new pitfall. Print in STATUS.md the count of scored rows per pitfall_id.

## Acceptance (Claude)
valid JSONL, 60 ids unchanged, no field named must_not_include, only whitelisted pitfall_ids, scored=false for every LOW row, no row both requires and forbids the same package.
