# Task 013 — Full research loop for TeXGraph-RAG (Antigravity agent). Issued by Claude, 2026-11-29, authorised by Ibra.

Read first, in this order: `AGENTS.md`, `STATUS.md`, `notes/benchmark-protocol.md`, `notes/baseline-findings.md`, `notes/pilot1-results.md`, `notes/static-checker-results.md`, `notes/pilot3-plan.md`, `notes/defense-prep.md`. The rules in AGENTS.md apply to you exactly as to Codex.

## Goal
Find out, honestly, whether and where TeXGraph-RAG beats the strongest simple baseline (Self-Debug-style compiler-feedback repair). Current state: it does not beat it on deepseek-flash (pilot 2: zero-shot 47/55, TeXGraph-RAG 52/55, Self-Debug 53/55; no difference significant).

## Hard rules (in addition to AGENTS.md)
1. **Never invent** a citation, author, venue, number, package behaviour or URL. Every paper you cite must be opened (arXiv/DOI/ACL page) and its link written next to the claim. If you cannot open it, write `UNVERIFIED`.
2. **Pre-register before every run.** For each experiment write `notes/<exp>-plan.md` (hypothesis, items, arms, n, primary metric, statistical test, decision rule), freeze the prompts file, record its sha256 in the plan and in STATUS.md. **Stop and wait for Ibra's written OK in STATUS.md** before calling any model. Never change a plan after seeing results; changes become a logged deviation with the reason.
3. **Oracle:** primary = pdflatex TeX Live 2023, now also installed locally (Ibra, 2026-11-29). Before using the local TL2023 as primary, CALIBRATE: re-score pilot 2 locally (B1/RULES/CARD/REPAIR must give 47/51/52/53 of 55, matching Claude's cloud TL2023). If any count differs, log it and send raw files to Claude for primary scoring. TeX Live 2026 = robustness check only, reported separately, never in the same table.
4. **Keys:** read only via `--env-file ..\deepseek.env`. Never print, copy, open or log a key. Private/modified tasks go only to zero-retention models (ledger C53).
5. **Files:** append-only STATUS.md (one line per step); no deletions; outputs < 1 MB each where possible; disk is tight (check free space before downloading any model or dataset; ask before anything > 2 GB).
6. **Accountability:** for every component you build, write a plain-language `notes/explain-<component>.md` (what it does, input, output, one worked example, known limits) so Ibra and Adi can explain it without you.

## Phase 1 — Finish pilot 3 (already frozen, do first)
- Run handoff `handoff/inbox/012-run-pilot3.md` exactly as written (600 calls, deepseek-flash).
- Calibrate first (rule 3). Then score with local TL2023 (primary, if calibration passed): `python src/pilot3/score_p3.py runs/pilot3/raw.jsonl runs/pilot3/items.json <TL2023 pdflatex.exe>` -> save as `runs/pilot3/score_tl2023.txt`; and with TL2026 -> `runs/pilot3/score_tl2026.txt` (robustness). Claude re-scores raw.jsonl on cloud TL2023 as a cross-check.
- Write nothing about pilot 3 conclusions until the primary score exists.

## Phase 2 — Literature for improvements (read, verify, extract)
For each paper: open it, then record in `notes/lit-improvements.md`: link, venue (verified), the method in 3-5 lines, its dataset/metric/baseline, and exactly what we would borrow. Short quotes only (< 15 words, max one per paper).
| Idea | Papers to read | What to extract |
|---|---|---|
| I1 Error-keyed retrieval + repair loop | RTLFixer (DAC 2024); TeXFix-Bench (arXiv 2026) fault taxonomy | how errors are categorised and mapped to guidance; loop length |
| I2 Cost-matched evaluation | Olausson et al., "Is Self-Repair a Silver Bullet for Code Generation?" (ICLR 2024) | how they compare at equal budget (pass@t / tokens) |
| I3 Weak-model setting | Edit2TikZ (arXiv 2026); IaC generation with Graph RAG (TOSEM 2026) | baseline levels where knowledge injection helped |
| I4 Multi-hop faults | "When to use Graphs in RAG" (ICLR 2026, arXiv 2506.05690); TeXFix-Bench DocMut operators | which task types graphs help; how faults are injected |
| I5 Decoding-time constraints (future work) | SynCode (TMLR 2025); Type-Constrained Code Generation (PLDI 2025) | what a constraint mask needs; open-weights requirement |
Shortlist IDs for these are in the Google Sheet "Shortlist" tab (R0834, R1068, R0648, C07, R1316, C01, R0591).

## Phase 3 — Experiments (each = plan → Ibra OK → run → score → report)
- **E0 Main generation comparison (RQ3 design, agreed with Adi).** TeXpert 245 compiling tasks. Arms: zero-shot (TeXpert setting); plain RAG with context length matched to the graph card (retrieve .cwl/doc text by similarity, truncated to the card's token count); TeXGraph-RAG; Self-Debug repair at the same call budget. Metrics: compile rate (primary); task success via deterministic checks on the compiled output (no LLM judge); undefined command/environment rate parsed from the pdflatex log; token cost. Constrained decoding = future work.
- **E1 Error-keyed graph repair loop.** Build `data/error_guidance.jsonl`: pdflatex error pattern → category (from TeXFix-Bench taxonomy where it fits) → which graph facts to retrieve. Arms at matched budget (max 3 rounds each): Self-Debug loop vs Self-Debug + error-keyed graph facts. Items: the pilot 3 population (457 eligible) minus pilot-3 items. Primary: compile within 3 rounds; secondary: rounds and tokens to first compile (I2), content preservation.
- **E2 Weak/small model.** Same arms as E1 on a small model: local (Gemma 4 E2B or Granite 4.2 3B, only if Ibra confirms GPU/RAM and disk) or a zero-retention free model. Hypothesis: the graph's gain is larger when the baseline fails more.
- **E3 Multi-hop fault set.** Inject faults that need graph chains: option-dependent loading (e.g. `xcolor[table]` → colortbl), CONFLICTS_WITH pairs, LOAD_BEFORE order, class-only commands. Every injected document must fail and its fix must compile (check both). Then repeat E1's arms.
- **E4 Structure ablation.** Re-run the best arm with 10/20/30% of graph edges removed at random (3 seeds). Shows whether the graph's facts, not just extra text, drive any gain.
Use exact two-sided McNemar on paired arms, Clopper-Pearson intervals, alpha 0.05, one primary test per experiment.

## Phase 4 — Write-up
Update `notes/` with results; draft text for the paper sections Results / Discussion in `notes/paper-updates.md` (Claude merges into the paper). Report null results plainly.

## Done when
STATUS.md shows each phase's lines; plans, frozen prompt hashes, raw outputs, scores and explain-notes exist for every run; no unverified citation is used as fact.
