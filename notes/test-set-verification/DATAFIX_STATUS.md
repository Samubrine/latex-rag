# Dataset fix status (2026-12-11, Adi with Claude)

Plan: `notes/test-set-verification/dataset-fix-plan.md`. Verdicts: `notes/test-set-verification/`.
Every fix writes a new file; no v1 file was overwritten. Oracle: pdflatex TeX Live 2023; fixed references were compiled twice.
Note: the laptop VM has TeX Live 2022, so compile checks were run in the cloud container (TL2023).

## Done

| Step | Output | Result |
| --- | --- | --- |
| Set A checks v2 | `data/modified/tasks_handwritten_v2.jsonl`, `src/datafix/build_checks_v2.py` | 20 tasks, 96 checks (v1: 101), after two passes: the second pass read every failing pilot 1 output and also accepts `\[...\]` for the equation, `\pagenumbering` for the page reset, typed Lorem ipsum as dummy text, `page~45`, any light blue background, any centred table, and drops checks on wording the instruction never gives (HW018). New check types `cmd` (strict), `regex`, `any_of` in `src/harness/score.py`; v1 `contains_cmd` left unchanged so v1 scores reproduce. |
| Set A references | same file | HW012: `\fancypagestyle{plain}` added, "Confidential" now on 5/5 pages. HW019: box width `\linewidth-2\fboxsep-2\fboxrule`, no overfull. All 20 references compile and pass their v2 checks (`src/datafix/verify_checks_v2.py`). HW015 keeps a 5.3 pt overfull box (judged OK). |
| Pilot 1 re-score | `runs/pilot1/scored_checks_v2.json`, `src/datafix/rescore_pilot1_v2.py` | Compiles and passes all checks: v1 B1 9, RULES 7, CARD 11 of 20; v2 B1 19, RULES 19, CARD 19 of 20, no discordant pairs. The one remaining failure is HW019 in all three arms: the box is only as wide as its text, not as wide as the text block, which the instruction asks for. With fair checks the earlier CARD lead disappears completely. Reproduction note: the v1 checks file gives a different result for HW008 than `scored.json` in all three arms, so that file was probably edited after pilot 1 was scored. |
| Graph v4 | `data/graph_candidates_v4.jsonl`, `src/datafix/build_graph_v4.py` | 17 REQUIRES_PKG edges for kernel/class commands marked `kernel_redefinition` (for example `\appendix`→appendix, `\caption`→caption, `\cite`→natbib); `\degree`→siunitx marked `scoped:%unit`; `\degree`→gensymb added (compile-checked). |
| Pilot 3 prompts on v4 | `runs/pilot3_v4/prompts.jsonl`, `src/datafix/build_p3_rerun_v4.py` | Exactly 6 R2 prompts change (five 6BFC4E2F items lose the `\appendix` fact; 12EE36C2 now names gensymb). All other R2 facts are reproduced identically. |
| Set B verdicts | `data/texpert/reference_verdicts_v1.csv`, `data/texpert/verified_v1_ids.json` | 245 verdicts: 163 OK, 81 Problem, 1 Unsure. |
| Re-scores on the verified subset | `runs/verification/subset_rescore.json`, `src/datafix/build_verified_v1.py` | Older models 75.3% on the 163 verified tasks (71.7% on all 245, 64.6% on problem tasks). Pilot 2: on verified tasks B1 32/34, RULES 33/34, CARD 34/34. Pilot 3 qwen, facts OK: R1 29, R2 41 of 66, 2:14, p = 0.004; facts Problem: 7 vs 8 of 23, 1:2, p = 1.0. |
| Missing bibliography (27) | `data/texpert/references_fixed_bib_v1.jsonl`, `src/datafix/fix_missing_bib.py` | `\bibliography` replaced by `thebibliography` (marked example entries). 27/27 compile with no undefined citation. Status: 20 fixed (pending Adi's review), 5 need manual work (14C52F4C, 7DA62B51, E9555497 need `\cite` in the text; F6DF87A1 needs a citation not listed in the references; EDCF9E23 still overflows), 2 excluded because they need BibTeX (373C17CA, F8DE39CC). |
| Bibliography fix, second pass (after Adi's review) | same files | Corrected: raw BibTeX text in the body (7C64AD1A), double "References" headings (0B08F108, 6F31A22B), a second list added where the document already had one (C383DFDC, EB8576DF; C383DFDC now turns its real manual list into `thebibliography` and fixes a `100%` that commented out the rest of a sentence), no separate title page (7D791046, `titlepage` option), and section numbers 0.1, 0.2 in a report without chapters (0B08F108, `\thesection` set to arabic). Several other reported defects were misreadings of the low-resolution review images (for example "Ezample", a missing `x`, empty figure numbers); the compiled text shows them correctly. The first review PDF showed only two pages per document, which made long documents look cut off; it now shows every page. |
| Missing aux files (4) | `data/texpert/references_fixed_aux_v1.jsonl`, `src/datafix/fix_missing_aux.py` | 8C7BBF38 fixed (chapters 1 and 3 included, chapter 2 skipped as asked). 08CCEC51, 502EADF8 (makeindex) and 65B7D0A2 (makeglossaries) excluded. |
| Review sheet | `notes/test-set-verification/review_fixed_references.pdf` | The 21 fixed references: instruction plus the first two compiled pages, for Adi's check. |

## To do

1. Adi: check the 21 pages of `review_fixed_references.pdf`; mark any that still do not meet the instruction.
2. Run the 6 changed Pilot 3 prompts with qwen2.5:14b (Adi's own Senopati key, on the laptop):
   `python src/pilot3/run_senopati.py --prompts runs/pilot3_v4/prompts.jsonl --out runs/pilot3_v4/raw_qwen25_14b.jsonl --env-file <path to senopati.env>`
   then score: `python src/pilot3/score_p3.py runs/pilot3_v4/raw_qwen25_14b.jsonl`. Report as a sensitivity check (deviation), not as a replacement for the frozen result.
3. Manual fixes after the draft: 8 overflow, 43 instruction_not_met (42 Problem + 1 Unsure), 5 needs_manual from the bibliography pass.
4. Log deviations in the sheet (Deviations tab): checks v2, graph v4, Pilot 3 six-prompt re-run, reference fixes and exclusions.
5. The `src/datafix` re-score scripts use scipy; the laptop VM's Python has none, so run them in your own Python environment.
