# Baseline findings (no model run; Claude, 2026-10-19)

Data: the 9 older models' published TeXpert outputs (repo commit 32accdb), restricted to the 245 tasks whose reference compiles under our oracle (pdflatex, TeX Live 2023) = 2,205 outputs. Scripts: `src/texpert_extract.py`, `src/texpert_compile.py`, `src/graph_patch_experiment.py`. Results: `data/texpert/compiled_texpert.jsonl`, `data/texpert/patch_results.jsonl`.

## 1. How often do older models fail to compile?
- 1,581 of 2,205 outputs compile (71.7%); 624 fail (28.3%), 20 of those are empty. Per-model compile rate 60-82% (Wilson CI half-width about 5-6 points; see C43).
- This is a plain-model baseline (zero-shot B1-equivalent, compile only). It says nothing about whether the task was done correctly.

## 2. Why do they fail? (first compile error, 604 non-empty failures)
| Cause | Count | Share | Method-addressable? |
|---|---|---|---|
| Fragment instead of full document (`Missing \begin{document}`) | 128 | 21% | No: output-format issue |
| File not found (images, biblatex etc.) | 147 | 24% | No: task/environment artefact |
| Undefined command | 100 | 17% | Yes, if the graph knows the command |
| Undefined environment | 54 | 9% | Yes, if the graph knows it |
| Other (unbalanced braces, math mode, options, ...) | 175 | 29% | Mostly no: syntax, not package knowledge |
So the failure class a package/command graph targets is about a quarter of failures (154/604 = 25.5%), not "package clashes and syntax hallucinations" as a whole.

## 3. Could the graph have fixed those? (deterministic test, no LLM)
Method: for each failure whose first error is an undefined command/environment, look the name up in the graph (REQUIRES_PKG, unconditional edges), insert `\usepackage{P}` for the first candidate package, recompile; repeat up to 6 times. Control: the same number of random packages from the 61.
- Name found in the graph with a candidate package: 59 of 154 (38%). Names not found are mostly class-level things (`table`, `figure`, `\section`, `\chapter`), i.e. the graph has no document-class knowledge yet.
- Failures that then compile: 29 (4.8% of all failures; 1.3% of all 2,205 outputs). Random-package control: 1 of 51 patched outputs vs 29 of 51 with the graph.
- Most frequent fixes: `\rowcolor`->colortbl (8), `\captionof`->caption (4), `\rowcolors`->colortbl (3).

## 4. What this does and does not show
- It shows the graph encodes information that repairs a real, small slice of real model failures, and does so far better than chance (29/51 vs 1/51).
- It does NOT test the proposed method (retrieval then generation). It is a post-hoc repair, the upper-level effect of giving models this knowledge up front is unmeasured and could be larger or smaller.
- Compile success is not task success; the TeXpert judge labels were not checked.
- The gain on this slice is modest. The honest headline is "the targeted failure class is a quarter of failures, and the graph currently covers about 38% of it".
- Needed next: document-class nodes (CLS) so `table`, `figure`, `\section` resolve; manual check of the "Other" 29%; compile-vs-label disagreement sample.
