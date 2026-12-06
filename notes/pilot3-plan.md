# Pilot 3 — graph-guided repair vs compiler-error repair (PRE-REGISTERED) — Claude, 2026-11-28

Written and frozen BEFORE any model call. Prompts: runs/pilot3/prompts.jsonl, sha256 ec9b703121f48ab4e9f0c02957a992063a3070c1c41727fe03223be07beb0848.

## Question
When an LLM repairs LaTeX that failed to compile, does adding verified facts from the TeXGraph knowledge graph help beyond showing the compiler error? (Strongest rival from defense-prep Q4: "let the model read its compiler error", i.e. Self-Debug style.)

## Items (input)
Population: the 9 older models' PUBLISHED TeXpert outputs (repo commit 32accdb) on the 245 tasks whose reference compiles under our oracle, that FAIL to compile (624). Excluded before sampling: empty outputs (20), environment artefacts = missing file/image/biblatex (144), 3 that compile on re-check. Eligible: 457.
- Graph-informative stratum: every eligible item where the graph returns at least one fact other than "no \documentclass" (n = 89, all taken).
- Other stratum: 111 of the remaining 368, random (Python random.Random(20261128), sorted keys).
Total 200 failures. The failed code comes from "previous methods" (published older-model outputs).

## Arms (one model call each, same repair model, paired on the same failure)
- R0_PLAIN: task + failed code + "it fails to compile, fix it" (no error text). Lower control.
- R1_ERR: R0 + start of the pdflatex error message. Rival (compiler feedback).
- R2_ERR_GRAPH: R1 + graph facts: providers of undefined commands/environments (REQUIRES_PKG / REQUIRES_CLS, graph v3), compile-tested conflicts and load orders, missing \documentclass. If none: an explicit "no matching fact" line.
Repair model: deepseek-flash, temperature 0, max_tokens 16000 (rerun finish==length once at 32000), one sample.

## Oracle (process)
pdflatex, TeX Live 2023, -interaction=nonstopmode -halt-on-error -no-shell-escape (same as pilots 1-2). Code extracted with src/harness/extract.py.

## Outcomes (output)
- PRIMARY: compile success after one repair, R2 vs R1, GRAPH-INFORMATIVE stratum (n=89). Exact two-sided McNemar (binomial on discordant pairs), alpha 0.05.
- Secondary: (a) same on all 200; (b) R1 vs R0 (value of the compiler error); (c) content preservation = difflib ratio between failed and repaired document body (between \begin{document} and \end{document}); report median and share < 0.5 ("gutted"); (d) tokens per arm.
- Interpretation rules (fixed now): if R2-R1 discordance is not significant, report "no measurable benefit of graph facts over compiler feedback" (not "the graph does not work"). If both R1 and R2 >= 90% on the stratum, report ceiling: repair is saturated for this model. Any gain counts only if preservation is not worse.

## Known limits
One repair model, one sample, temperature 0. Hints use graph v3 (known \chapter edge issue). Oracle = cloud TL2023. Compile success != task success (TeXFix-Bench R1068 warns of this; preservation is the partial guard).

## Hint fixes applied before freeze (v3 known issues, STATUS 2026-10-19)
`\chapter` -> only book/report (graph v3 wrongly also lists LATEX_CORE, i.e. article); `\theHchapter` class fact dropped; uninformative "defined by LATEX_CORE" (kernel) facts dropped. A first freeze (sha fa0a1dc4...) was replaced by this one before any model call.
