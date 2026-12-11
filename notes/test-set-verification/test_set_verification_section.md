### 4.5 Test-set verification

Before relying on the pilot results we verified every item the experiments use, in two layers: an automatic check of all items under the oracle of Section 4.2, followed by a manual check of every item by a second author (Adi). The manual check reads the instruction or graph fact, the code and the compiled PDF or log, and gives each item a verdict (OK, Problem or Unsure) with a written reason. All verdicts and reasons are recorded per item in the project sheet ("Test Set Verification").

Three sets were checked:

- **Set A**: the 20 hand-written tasks of pilot 1 and their 101 automatic checks.
- **Set B**: the 440 TeXpert reference solutions.
- **Set C**: the 200 pilot 3 inputs (published compile failures) and the graph facts given to the model for each.

#### Layer 1: automatic checks

| Set | Check | Result |
| --- | --- | --- |
| A | Reference compiles | 20/20 |
| A | Each check holds on its own reference | 101/101 |
| B | Reference compiles | 245/440 (Simple 143, Average 84, Hard 18), identical to the project record for all 440 |
| B | Uses only packages in the graph | 211/245 |
| C | Original input fails with the recorded error | 200/200 |
| C | `\documentclass` facts true | 81/81 |
| C | Class facts true | 6/6 |
| C | Package facts true | 102/107 (83 by a load-only probe, 19 only in context, confirmed by adding the package) |

The five false package facts all state that `\appendix` is provided by the `appendix` package; article, report and book already define it, so these facts are misleading. For the 89 graph-informative items, adding the package named by the fact made 34 inputs compile; in 25 more the original error disappeared and a later, unrelated error appeared; 17 kept the same error; 8 were fragments that could not be tested this way.

#### Layer 2: manual check

**Set A (all 20 tasks): 5 OK, 15 Problem.** Two references violate their own instruction (HW012: chapter opening pages show the page number instead of "Confidential"; HW019: the coloured box is wider than the text area). The other 13 problems are in the checks, not the references: 12 tasks have checks that reject equally valid solutions (for example `{|c|c|c|}` rejects `{ccc}`, `\textbf` rejects `\bfseries`, `[LO]` rejects `[OL]`, `0.6\textwidth` rejects `0.6\linewidth`, and one check requires the reference's own macro `\tocless`), and 2 have checks that are too loose (the backslash in command checks is optional, and the document class is not checked). The pilot 1 check scores are therefore directional only, as Section 5.2 already states.

**Set B (all 245 compiling references): 163 OK, 81 Problem, 1 Unsure.** One third of the references that compile do not do what their instruction asks.

| Class | Compiling references | Problem | Share |
| --- | --- | --- | --- |
| Simple | 143 | 31 | 22% |
| Average | 84 | 36 (+1 Unsure) | 43% |
| Hard | 18 | 14 | 78% |
| All | 245 | 81 | 33% |

The 81 problems fall into three groups:

1. *Missing external files (31).* The `.bib` file is absent, so citations print as [?] and the bibliography is empty (27), or the `.ind`, `.gls` or `\input` chapter files are absent (4). The document compiles, but the requested part is missing.
2. *Layout overflow (8).* Overfull boxes of 10 to 87 pt that visibly run past the margin.
3. *Instruction not met (42).* For example: horizontal lines drawn where the task forbids them, headers reversed or not set up at all, `twoside` not enabled so even-page settings are ignored, a counter that starts at 13 instead of 10, `\includegraphics` commented out, no `\cite` where citations are requested, `\maketitle` where a separate title page is requested, and Hard instructions that LaTeX cannot meet as written.

An automatic screen of the logs and keywords flagged 49 references, of which the manual check confirmed 43 (precision 88%). The other 38 problems were found only by reading the code and the PDF (recall of the screen 53%), so the manual check of all 245 was necessary.

**Set C (all 200 items).** For the 89 graph-informative items, a fact counts as OK only if it is true and addresses the error in the log. For the 111 other items, which do not enter the primary test, only the truth of the fact was judged.

| Stratum | OK | Problem |
| --- | --- | --- |
| Graph-informative (n = 89) | 66 (74%) | 23 (26%) |
| Other (n = 111), fact truth only | 111 | 0 |

Of the 23 problem items, 6 facts are wrong for the context (the five `\appendix` facts and `\degree`, which `siunitx` does not provide in math mode; `gensymb` does), and 17 facts are true but do not touch the real error. In those 17, the failure comes from stray text before `\documentclass`, commands placed in the preamble (`\section*`, `\listoffigures`), malformed table syntax, an unrelated undefined command (`\includemedia`, `\AtBeginPage`) or a conflicting `\newtheorem{proof}`.

The manual verdicts agree with the pilot 3 outcome for qwen2.5:14b. On the 66 items whose facts are correct and relevant, R2 beats R1 by 14 to 2 discordant pairs (41/66 vs 29/66, exact McNemar p = 0.004). On the 23 problem items there is no difference (8/23 vs 7/23, 2 to 1, p = 1.0). The pilot 3 gain therefore comes from items where the graph fact is correct and addresses the error, as the E4 ablation also suggests.

#### Consequences

- *Benchmark validity.* Compile success of the reference is not evidence that a task is well-posed: 81 of the 245 references used as the evaluation set are defective, and the defect rate rises with difficulty. Results on TeXpert should report the verified subset (163 OK references) alongside the full 245.
- *Pilot 1.* The checks penalise valid alternatives, so check-based scores cannot separate the arms.
- *Pilot 3.* About one quarter of the graph-informative stratum cannot benefit from graph facts; the measured effect is an estimate over a mixed stratum and is larger on the items where the facts apply.
- *Graph.* The `\appendix` edges and the `\degree` to `siunitx` edge should be corrected.

#### Limitations of the verification

The manual check was done by one author; a second rater has not yet re-checked a sample, so inter-rater agreement is not reported. The automatic load-only probe gave six false "fact wrong" signals for commands that are defined only in context (`\columncolor`, `\addplot`, `\thetitle`, `\isodd`); these verdicts were corrected using the repair test. The 195 references that do not compile were not judged for content.
