# TeXGraph-RAG: Verified Constraint-Graph Retrieval for LaTeX Generation with Large Language Models: An Exploratory Study

Nov 28, 2026 · @ibra & hartmann

Mikail Ibrahim Hakim, Muhammad Adi Annugerah Arrahman — Department of Informatics, Institut Teknologi Sepuluh Nopember (draft)

## Abstract

Large language models (LLMs) write LaTeX that often fails to compile because a command, environment or package rule is missing. We propose TeXGraph-RAG, which retrieves verified facts from a typed constraint graph of the LaTeX package ecosystem and gives them to the model. The graph (7,842 nodes, 18,286 edge records) is extracted deterministically from TeXstudio completion files and checked against pdflatex, rather than built by an LLM. A systematic literature review (1,487 unique records from five databases) located the closest prior work, benchmarks and baselines. On TeXpert, 245 of 440 reference solutions compile under our oracle; nine older models compile 71.7% of their 2,205 outputs, and only about a quarter of their failures are of the kind the graph targets. In two pilots with one current model, the graph card raised compile success on 55 hard tasks from 47 to 52, but one round of compiler-error repair reached 53, and no difference was significant. A pre-registered third pilot now tests whether graph facts add to compiler feedback when repairing 200 published failures. We report what the graph does and does not show, and the threats to validity.

**Keywords:** LaTeX generation, retrieval-augmented generation, knowledge graph, compilation, large language models, systematic literature review

## 1. Introduction

LaTeX is unforgiving: one undefined command or a package loaded in the wrong order stops the compiler, and no PDF is produced. LLMs are increasingly used to write scientific documents, tables and figures in LaTeX, yet benchmarks show they make frequent package and formatting errors \[1\].

Two families of methods address similar problems in code generation. Retrieval-augmented and knowledge-graph methods give the model external facts about an API or a repository \[9\]-\[12\]. Feedback methods let the model read a compiler or test error and try again \[5\], \[7\]. Constrained decoding enforces a grammar or type system while tokens are produced \[4\], \[6\]. For LaTeX, the package ecosystem itself is a structured body of knowledge: which package defines a command, which class provides an environment, which packages clash. To our knowledge, no prior work turns that ecosystem into a verified constraint graph and uses it to ground LLM generation.

At the same time, recent studies report that graph-based RAG often fails to beat plain RAG and that LLM-built graphs add cost and noise \[13\]-\[15\]. A graph-based method therefore has to justify its graph and be compared with the strongest simple alternative.

**Research questions.** RQ1: which methods exist for LLM generation or repair of LaTeX and of knowledge-grounded code? RQ2: how is the LaTeX package ecosystem represented, if at all? RQ3: which datasets, oracles, metrics and baselines do these studies use, and which do we adopt? RQ4: what gap remains?

**Contributions.**

1. A systematic literature review following Kitchenham's guidelines \[17\] that identifies benchmarks, baselines and the gap.
2. TeXGraph: a typed, provenance-tracked constraint graph of 61 core packages, 54 dependent packages and 5 class files, verified against pdflatex.
3. A compile-verified re-analysis of 2,205 published TeXpert outputs from nine older models, with a failure taxonomy.
4. Two pilots and one pre-registered comparison against compiler-feedback repair, reported with exact tests and stated limits.

## 2. Related work and systematic literature review

The literature has benchmarks for LLM LaTeX generation and graph- or feedback-grounded methods for code, but none that grounds LaTeX generation in a verified model of the package ecosystem.

### 2.1 Review method

We followed Kitchenham's SLR guidelines \[17\] and reported the flow in PRISMA style \[18\], within the computing-research stages of Wahono \[21\]. The protocol fixed RQ1-RQ4, two search strings and criteria before searching.

- **S1 (LaTeX stream):** ("LaTeX" OR "TikZ" OR "TeX") AND ("large language model\*" OR "LLM\*" OR "language model\*" OR "GPT\*" OR "code generation").
- **S2 (method stream):** LLM terms AND ("code generation" OR "program synthesis" OR "code repair" OR "code completion" OR "repository-level") AND ("retriev\*" OR "knowledge graph\*" OR "code graph\*" OR "constrained decoding" OR "grammar-constrained" OR "compiler feedback" OR "self-repair" OR "API hallucination\*").
- **Inclusion:** published from July 2021 (release of Codex); English; peer-reviewed or arXiv preprint; proposes or evaluates LLM generation or repair of LaTeX, or of code grounded in external knowledge; reports an empirical evaluation with a stated metric.
- **Exclusion:** not about LM generation; no evaluation; grounding used only for natural-language QA; duplicate or earlier version; no full text; shorter than 4 pages.

Searches ran on 23-24 November 2026 in Scopus, IEEE Xplore, ScienceDirect, arXiv and the ACL Anthology. ACM Digital Library was dropped because export was unavailable to the authors (deviation D02). Recall against a known set of 20 key papers was 92% in Scopus and 90% across all databases.

| Stage | Records |
| --- | --- |
| Identified (5 databases, S1 + S2) | 2,120 |
| Duplicates removed (DOI, title + year, preprint vs published) | 633 |
| Unique records | 1,487 |
| Shortlist for human screening and extraction | 160 |

**Screening.** Two authors screened a pilot of 20 records independently (Cohen's kappa = 0.66). Because of time, full double screening was replaced by an AI-assisted shortlist (deviations D03-D05). An LLM (Claude Haiku) gave advisory title/abstract suggestions for all 1,487 records; an audit of 45 random suggestions agreed with a second reviewer in 30 cases (67%). The shortlist holds all AI-included LaTeX-stream papers (70), AI-included method papers whose titles name the closest techniques (65), and 25 papers added by a targeted Consensus search, 11 of which no database search had returned.

### 2.2 What the literature shows

- **LaTeX generation benchmarks.** TeXpert \[1\] (440 tasks, three difficulty levels) finds that formatting and package errors are common. TeXFix-Bench \[2\] evaluates document repair and warns that compile success alone overstates quality. TikZ work such as AutomaTikZ \[3\] and Edit2TikZ \[8\] judges mostly by visual similarity; only some LaTeX papers use the compiler as the oracle.
- **Knowledge- and graph-grounded code generation.** API knowledge graphs repair hallucinated calls \[10\]; KG-based retrieval of API knowledge repairs data-science code \[9\]; Graph RAG raised infrastructure-code success from 27.1% to 62.7% over a plain LLM \[11\]; deterministic AST-derived graphs beat LLM-extracted graphs for code retrieval \[12\].
- **Feedback and constrained decoding.** Self-Debug \[5\] and compiler-feedback repair \[7\] are strong, cheap baselines; self-repair has limits at matched cost \[19\]. Grammar- and type-constrained decoding cut syntax and compile errors sharply \[4\], \[6\] but need control of decoding.
- **Graph RAG in general.** Surveys describe graph organisation, retrieval and integration \[16\], \[20\]. Systematic evaluations show GraphRAG often underperforms plain RAG, with higher latency and construction cost \[13\]-\[15\].

**Gap (RQ4).** No reviewed study builds a verified constraint graph of LaTeX packages, classes and environments and tests whether its facts help an LLM beyond compiler feedback.

## 3. Proposed method: TeXGraph-RAG

TeXGraph-RAG retrieves compile-verified facts about LaTeX commands, environments, packages and classes from a typed graph and puts them in the model's prompt.

&#91;embedded content: Figure 1. TeXGraph-RAG pipeline · offline construction, online retrieval\]

### 3.1 Graph construction

The graph is parsed from TeXstudio completion files (.cwl) \[22\] for 61 core packages, 54 packages they load, and 5 class files, rather than extracted by an LLM. Every record keeps its evidence (file and line); 4,275 edges carry a condition, such as a package option.

| Node type | Count | Example |
| --- | --- | --- |
| Command | 7,532 | `\captionof`, `\rowcolor` |
| Environment | 190 | `tabularx`, `algorithm` |
| Package | 115 | `caption`, `colortbl` |
| Class | 4 | `article`, `report`, `book`, `beamer` |
| Core (LaTeX kernel) | 1 |  |

| Relation | Records | Meaning |
| --- | --- | --- |
| REQUIRES\_PKG | 10,752 | a command or environment is defined by a package |
| ARG\_SCHEMA | 5,758 | a command's argument shape (stored as a node property) |
| REQUIRES\_CLS | 792 | a command exists only in certain classes |
| SCOPED\_TO | 742 | a command is valid only inside an environment |
| REQUIRES\_DEP | 242 | a package loads another package |

Two further relation types come from compiling 61 packages alone and all 3,660 ordered pairs: CONFLICTS\_WITH (`algorithm` with `algorithm2e`; `algorithmic` with `algpseudocode`) and LOAD\_BEFORE (`amsmath` and `hyperref` before `cleveref`). Records repeat when a fact is cited on several lines; merged, the graph has 10,345 distinct relationships.

### 3.2 Verification

REQUIRES\_PKG edges were tested by compiling each command after loading its package: 89.0% of 3,301 commands are defined (a lower bound, since some commands are only valid inside environments). Class edges agree with the compiler in 730 of 748 testable cases (97.6%); the known errors (`\chapter` listed for the kernel, `\theHchapter`) are corrected in retrieval.

### 3.3 Storage

The graph is stored as JSONL (about 26,000 records, 5.9 MB) and loaded into in-memory adjacency maps. Queries are one- or two-hop lookups, so a graph database is not needed; a Neo4j export exists for exploration.

### 3.4 Retrieval and use

Seeds come from the task text, the compiler error, or a static checker that flags commands used without their providing package. For each seed the system returns its providing packages or classes, dependency closure, scope and any conflict or load-order rule, and writes them as a short constraint card. For example, a document that uses `\captionof` without `caption` receives: "`\captionof` is provided by package(s): caption (none of these is loaded)".

## 4. Experimental setup

All experiments use TeXpert \[1\] with a compile oracle; the primary outcome is whether pdflatex produces a PDF.

### 4.1 Dataset and processing

TeXpert has 440 natural-language tasks (Simple 250, Average 150, Hard 40), each with a verified reference, and ships the outputs of nine older models: GPT-4o, GPT-4o-mini, Claude-3.5-Sonnet, Gemini-1.5-Flash, Grok-2, Mistral-Large-24.11, Codestral, DeepSeek-Chat-v3 and DeepSeek-Coder-33B.

1. Code is extracted from each answer by stripping Markdown fences.
2. Every reference is compiled. Only 245 of 440 compile: 76 are fragments without `\documentclass`, 66 need a missing file or package (bibliography, images), 10 need XeLaTeX or LuaLaTeX, 43 fail for other reasons.
3. The 245 compiling tasks form the evaluation set; 211 of them (86%) use only packages in the graph.
4. The 2,205 older-model outputs on these tasks are compiled and their first error classified.

### 4.2 Oracle

pdflatex, TeX Live 2023, `-interaction=nonstopmode -halt-on-error -no-shell-escape`, one run per document. A robustness check on TeX Live 2026 is planned.

### 4.3 Experiments

| Experiment | Items | Model | Arms (one call each) |
| --- | --- | --- | --- |
| Baseline re-score | 2,205 published outputs, 245 tasks | 9 older models | none |
| Pilot 1 | 20 TeXpert tasks + 20 hand-written variants | deepseek-flash, temperature 0 | plain (B1), rules (RULES), rules + graph card (CARD) |
| Pilot 2 | 55 hard tasks (at most 4 of 9 older models compiled) | deepseek-flash | B1, RULES, CARD; one compiler-error repair round on B1 failures |
| Pilot 3 (pre-registered) | 200 published compile failures: 89 with graph facts, 111 random others | deepseek-flash | R0 plain retry, R1 + compiler error, R2 + compiler error + graph facts |

In pilot 3, empty outputs and failures caused by missing files were excluded before sampling (457 eligible). The prompts were frozen and hashed before any model call.

### 4.4 Metrics and statistics

- Compile success (primary), with exact Clopper-Pearson 95% intervals.
- Paired comparisons between arms on the same item: exact two-sided McNemar test on discordant pairs, alpha 0.05.
- Pilot 1: share of task-specific checks satisfied (secondary, known to be brittle).
- Pilot 3: content preservation, the difflib ratio between the failed and the repaired document body; total tokens per arm.

## 5. Results

So far the graph shows a small, real signal, but it has not beaten compiler-error repair; the decisive comparison (pilot 3) is pending.

### 5.1 Baseline: older models on TeXpert

Nine older models compile 1,581 of 2,205 outputs (71.7%); per model the rate is 60-82% (Wilson 95% half-width about 5-6 points). The first errors of the 604 non-empty failures are:

| First error | Count | Share | Addressable by the graph? |
| --- | --- | --- | --- |
| File not found (images, biblatex) | 147 | 24% | No: environment artefact |
| Fragment (`Missing \begin{document}`) | 128 | 21% | No: output format |
| Undefined command | 100 | 17% | Yes, if the graph knows it |
| Undefined environment | 54 | 9% | Yes, if the graph knows it |
| Other (braces, math mode, options) | 175 | 29% | Mostly no |

The graph-addressable class is 154 of 604 failures (25.5%). For 59 of these 154 (38%) the graph names a candidate package. Inserting that package with no LLM involved made 29 outputs compile, against 1 of 51 when random packages were inserted.

As a static checker (no compiler), the graph flags 85 of 604 failures (14%) with 12 false alarms on 1,581 compiling outputs (0.8%), a precision of 88%. These rules were tuned on the same data; on 165 held-out pilot-2 outputs it flagged 3 of 15 failures with 3 false alarms.

### 5.2 Pilot 1 (40 easy tasks)

| Arm | Original tasks compile | Modified tasks compile | Modified: all checks hold and compiles |
| --- | --- | --- | --- |
| B1 plain | 20/20 | 20/20 | 9/20 |
| RULES | 20/20 | 20/20 | 7/20 |
| CARD (graph) | 19/20 | 20/20 | 11/20 |

Compile success is at ceiling, so it cannot separate the arms. CARD vs RULES on the checks: 4 vs 0 discordant tasks, p = 0.125. The checks were derived from our own reference style, so this difference is directional only.

### 5.3 Pilot 2 (55 hard tasks)

| Arm | Compiles | 95% CI | Total tokens |
| --- | --- | --- | --- |
| B1 plain | 47/55 (85%) | 0.73-0.94 | 247,571 |
| RULES | 51/55 (93%) | 0.82-0.98 | 267,177 |
| CARD (graph) | 52/55 (95%) | 0.85-0.99 | 298,573 |
| B1 + one compiler-error repair | 53/55 (96%) |  | B1 + 8 repair calls |

CARD vs B1: 7 vs 2 discordant tasks, p = 0.18; CARD vs RULES: 2 vs 1, p = 1.0. One repair round on the 8 B1 failures fixed 6 of them. The nine older models compiled 25% of these tasks, but the tasks were selected because they failed, so that comparison is biased.

### 5.4 Pilot 3 (pre-registered, pending)

The primary test is R2 vs R1 on the 89 failures where the graph has relevant facts. Results will be added after the run. Decision rules fixed in advance: if the difference is not significant, we report no measurable benefit of graph facts over compiler feedback; if both arms reach 90% or more, we report that repair is saturated for this model.

## 6. Discussion and threats to validity

The evidence so far supports a narrow claim: the graph holds correct, compile-verified facts that fix a real slice of failures far better than chance, but a current model with compiler feedback already fixes most failures without it.

**Why the effect is small.** Package clashes, the original motivation, are rare at load time: 8 of 3,721 package loads failed. Only a quarter of older-model failures are undefined names, and the graph covers 38% of those. Modern models compile almost all short tasks, so compile rate saturates.

**Why a graph rather than a table.** In the current pipeline most retrieval is a one-hop lookup. The parts that need graph structure are package dependency closure, environment scoping and compile-tested conflict and load-order rules. A fair test of the graph's structure would remove edges at random and measure the loss; this is not done yet.

**Threats to validity.**

- *Internal:* one model (deepseek-flash, version and training cutoff unverified), one sample at temperature 0; pilot 1 checks were written by the same author as the references; the hard subset in pilot 2 was selected by older-model failure.
- *Construct:* compile success is not task success. Pilot 3 adds a content-preservation measure; no human or semantic judgement of correctness is used yet.
- *External:* one benchmark, mostly English article-class documents, 245 of 440 tasks usable under our oracle.
- *Contamination:* TeXpert was public from January 2025; current models may have seen it. Hand-written variants were the only guard and could not detect it at ceiling.
- *Review:* ACM DL was not searched; human screening covered a shortlist, not all 1,487 records; the method-stream string missed known papers such as Self-Debug and SynCode, found later by targeted search; the lecturer did not approve the protocol before the search (D01-D05).
- *Oracle:* TeX Live 2023 in a cloud container; some failures may be environment-specific.

**Use of AI tools.** Claude was used for code, task authoring, analysis and drafting; Codex ran harness and parsing tasks; Claude Haiku gave advisory screening suggestions. Every artefact was compile-checked, and two Codex outputs were rejected after checking.

## 7. Conclusion and future work

We built and verified a constraint graph of the LaTeX package ecosystem, located its place in the literature through a systematic review, and tested it on TeXpert. The graph's facts are accurate and repair a measurable slice of failures, but in our pilots they have not yet improved on simply showing the model its compiler error.

Next steps, in order:

1. Report pilot 3 (graph facts vs compiler feedback on 200 published failures).
2. Use a weaker or smaller model, where failures are frequent enough to measure; test the on-premise small-model + graph setting at matched cost.
3. Add document-class nodes and usage-level conflict tests, and fix the known `\chapter` edge in the graph file.
4. Test the graph's structure by removing 10-30% of edges and measuring the loss.
5. Replace reference-style checks with semantic checks of the compiled PDF and run more than one model.

## References

Entries marked \[verify\] need their venue or authors checked before submission.

1. S. Kale and V. Nadadur, "TeXpert: A Multi-Level Benchmark for Evaluating LaTeX Code Generation by LLMs," in *Proc. Workshop on Scholarly Document Processing (SDP)*, 2025. arXiv:2506.16990.
2. P. S. Venkateshmurthy, "TeXFix-Bench: An Empirically Grounded Multi-Format Benchmark for LLM-Based Document Source Repair," arXiv preprint, 2026.
3. J. Belouadi et al., "AutomaTikZ: Text-Guided Synthesis of Scientific Vector Graphics with TikZ," in *Proc. ICLR*, 2024.
4. N. Mündler et al., "Type-Constrained Code Generation with Language Models," *Proc. ACM Program. Lang. (PLDI)*, 2025.
5. X. Chen et al., "Teaching Large Language Models to Self-Debug," in *Proc. ICLR*, 2024.
6. S. Ugare et al., "SynCode: LLM Generation with Grammar Augmentation," *Transactions on Machine Learning Research*, 2025.
7. Y.-D. Tsai et al., "RTLFixer: Automatically Fixing RTL Syntax Errors with Large Language Models," in *Proc. DAC*, 2024.
8. "Edit2TikZ: A Comprehensive and Challenging Benchmark for Scientific Figure Editing with TikZ," arXiv preprint, 2026. \[verify authors\]
9. S. Ouyang et al., "Knowledge-Enhanced Program Repair for Data Science Code," in *Proc. ICSE Companion*, 2025.
10. Y. Li et al., "Progressively Mitigating API Hallucination in LLM-Generated Code via Knowledge Graph Reasoning," in *Proc. SANER*, 2026.
11. R. Nekrasov et al., "IaC Generation with LLMs: An Error Taxonomy and A Study on Configuration Knowledge Injection," *ACM TOSEM*, 2026.
12. M. R. Chinthareddy, "Reliable Graph-RAG for Codebases: AST-Derived Graphs vs LLM-Extracted Knowledge Graphs," arXiv preprint, 2026.
13. H. Han et al., "RAG vs. GraphRAG: A Systematic Evaluation and Key Insights," arXiv:2502.11371, 2025.
14. Z. Xiang et al., "When to use Graphs in RAG: A Comprehensive Analysis for Graph Retrieval-Augmented Generation," in *Proc. ICLR*, 2026. arXiv:2506.05690.
15. "GraphRAG-Bench: Challenging Domain-Specific Reasoning for Evaluating Graph Retrieval-Augmented Generation," arXiv:2506.02404, 2025. \[verify authors\]
16. Q. Zhang et al., "A Survey of Graph Retrieval-Augmented Generation for Customized Large Language Models," arXiv:2501.13958, 2025.
17. B. Kitchenham and S. Charters, "Guidelines for Performing Systematic Literature Reviews in Software Engineering," EBSE Technical Report EBSE-2007-01, 2007.
18. M. J. Page et al., "The PRISMA 2020 statement: an updated guideline for reporting systematic reviews," *BMJ*, 2021.
19. T. X. Olausson et al., "Is Self-Repair a Silver Bullet for Code Generation?," in *Proc. ICLR*, 2024.
20. B. Peng et al., "Graph Retrieval-Augmented Generation: A Survey," *ACM Transactions on Information Systems*, 2025.
21. R. S. Wahono, research stages for computing (lecture material). \[verify the exact source to cite\]
22. TeXstudio, "Completion word list (.cwl) format," TeXstudio documentation. \[verify URL\]
