# Literature for Improvements (I1–I5) — Verified Notes

Compiled by Antigravity (2026-11-29) under `handoff/inbox/013-antigravity-pipeline.md`. Every paper below was opened directly via arXiv (`abs`/`html`/`pdf`) and/or verified via Crossref DOI metadata; unverified venues are explicitly marked `UNVERIFIED`.

---

## I1 — Error-Keyed Retrieval + Repair Loop

### 1. RTLFixer: Automatically Fixing RTL Syntax Errors with Large Language Models
- **Authors:** Yun-Da Tsai, Mingjie Liu, Haoxing Ren
- **Links:** [arXiv:2311.16543](https://arxiv.org/abs/2311.16543) | [HTML](https://arxiv.org/html/2311.16543) | [DOI: 10.1145/3649329.3657353](https://doi.org/10.1145/3649329.3657353)
- **Venue (verified):** 61st ACM/IEEE Design Automation Conference (DAC '24), June 23–27, 2024 (verified via arXiv HTML header and Crossref).
- **Method:** Combines an LLM debugging agent using ReAct (`Thought`/`Action`/`Observation` up to `n` iterations with `Compiler`, `RAG`, and `Finish` actions) and a curated retrieval database. Compiler error logs are grouped by compiler error tags (7 categories / 30 entries for `iverilog`, 11 categories / 45 entries for `Quartus`) and mapped to human expert instructions and demonstrations. When compilation fails, the agent retrieves tag-matched guidance alongside the compiler error to iteratively revise the code.
- **Dataset / Metric / Baseline:** `VerilogEval-syntax` (212 erroneous implementations from VerilogEval) plus `VerilogEval-Human` / `VerilogEval-Machine`; metrics = compile fix rate (`n=10` expectation) and functional `pass@1`/`pass@5`; baselines = One-shot prompting (single-turn compiler feedback) and ReAct without RAG (Quartus fix rate: 0.985 vs 0.536 One-shot w/o RAG and 0.731 ReAct w/o RAG).
- **What we borrow:** Map `pdflatex` error patterns to structured categories and curated graph-backed guidance (`data/error_guidance.jsonl`) inside a bounded multi-round repair loop (max 3 rounds).
- **Quote:** `"categorize various syntax errors into groups using error number tags provided by compilers"` (§3.3).

### 2. TeXFix-Bench: An Empirically Grounded Multi-Format Benchmark for LLM-Based Document Source Repair
- **Authors:** Prajwal S. Venkateshmurthy
- **Links:** [arXiv:2608.07617](https://arxiv.org/abs/2608.07617) | [HTML](https://arxiv.org/html/2608.07617)
- **Venue (verified):** arXiv preprint (`2608.07617`, Aug 2026); peer-reviewed publication venue `UNVERIFIED`.
- **Method:** Uses Grounded Theory on 168 localized hard-crash LaTeX faults mined from TeX Stack Exchange, GitHub commits, and package documentation to build an 18-category fault taxonomy (`UndefinedControlSequence`, `OtherFatalCompile`, `InputEncodingFault`, `BraceGroupFault`, `MathModeFault`, `GraphicsIncludeFault`, `MissingRequiredPackage`, `TableAlignmentFault`, `DocumentBoundaryFault`, `FontEngineFault`, `UndefinedEnvironment`, `EnvironmentMismatch`, `MissingExternalFile`, `ShellEscapeFault`, `BabelLanguageFault`, `AmsmathStructureFault`, `PreambleMisuseFault`, `PackageOptionClash`). Instantiates 13 of 18 nonempty categories into **DocMut v0.2.0**, a library of 48 AST-aware mutation operators (25 LaTeX: 16 hard-track, 9 soft-track; 15 Typst; 8 Markdown), where hard-track mutants must have a compiling golden source and failing mutant. Evaluates full-source repair with a pinned engine gate and a `pdftotext` token-LCS Dice restoration oracle (`S_pdf`).
- **Dataset / Metric / Baseline:** 10,437 instances from 743 seeds (6,613-instance balanced matrix across 7 LLMs: `qwen3.7-max`, `grok-4.3`, `deepseek-v4-pro`, `codestral-2508`, `deepseek-v4-flash`, `glm-5.2`, `llama-4-maverick`), plus `n=391` pattern-based Set A vs DocMut Set B cross-benchmark; metrics = `CR_api`, `CR_itt` (56.7–84.2%), exact-revert rate, and `S_pdf` (13.6–18.5% of compiling repairs fall below `S_pdf = 0.95`).
- **What we borrow:** (1) Key `data/error_guidance.jsonl` categories to TeXFix-Bench's 18-category LaTeX taxonomy where applicable; (2) enforce content-preservation reporting alongside compile pass.
- **Quote:** `"Compile success alone overstates repair quality."` (Abstract).

---

## I2 — Cost-Matched Evaluation

### 3. Is Self-Repair a Silver Bullet for Code Generation?
- **Authors:** Theo X. Olausson, Jeevana Priya Inala, Chenglong Wang, Jianfeng Gao, Armando Solar-Lezama
- **Links:** [arXiv:2306.09896](https://arxiv.org/abs/2306.09896) | [HTML](https://arxiv.org/html/2306.09896)
- **Venue (verified):** ICLR 2024 (verified via arXiv comments: `"Accepted to ICLR 2024"`).
- **Method:** Formalizes LLM self-repair as a 4-stage tree (`code generation -> execution -> feedback generation -> code repair`) and evaluates it at equal program/sample budget `n_p + n_p * n_fr` (and sequential DFS `pass@t` in Appendix A.2) against i.i.d. resampling without repair. Isolates the feedback bottleneck by replacing the model's own feedback (`M_P = M_F`) with feedback from a stronger model (`M_F`) or human debugging participants.
- **Dataset / Metric / Baseline:** Python tasks from `HumanEval` and `APPS` on `CodeLlama-13b-instruct`, `GPT-3.5`, and `GPT-4`; metric = `pass@k` / sequential `pass@t` as a function of total generated samples/tokens; baseline = i.i.d. sampling without repair (`pass@k`). Finds self-repair gains at equal budget are modest or absent, but jump significantly when external feedback quality is boosted.
- **What we borrow:** Compare E1/E2 arms at strictly matched round budget (max 3 rounds each) and track both rounds and total tokens to first compile, testing whether external graph-grounded feedback breaks the self-feedback bottleneck.
- **Quote:** `"self-repair is bottlenecked by the model's ability to provide feedback on its own code"` (Abstract).

---

## I3 — Weak-Model Setting

### 4. Edit2TikZ: A Comprehensive and Challenging Benchmark for Scientific Figure Editing with TikZ
- **Authors:** Zongyun Zhang, Jiacheng Ruan, Xian Gao, Ruizhu Zhou, Lingcheng Meng, Lining Hu, Ting Liu, Yuzhuo Fu
- **Links:** [arXiv:2608.13441](https://arxiv.org/abs/2608.13441) | [HTML](https://arxiv.org/html/2608.13441)
- **Venue (verified):** arXiv preprint (`2608.13441`, Aug 2026; peer-reviewed publication venue `UNVERIFIED`, marked work in progress).
- **Method:** Defines instruction-guided TikZ figure editing (input: unmodified rendered figure, text edit instruction, optional translucent-red visual localization box; output: compilable TikZ code that applies the edit while preserving unrelated elements). Also introduces `TikZEditMix` (32,448 samples: 20,244 image-to-TikZ reconstruction + 12,204 editing pairs) with a two-stage reconstruction-then-editing curriculum to strengthen compact models (<9B).
- **Dataset / Metric / Baseline:** 1,548 samples (real + synthetic, single and multi-step); metrics = compilation success rate, `cBLEU`, `TED`, Restoration Score (`RS`), and Edit Correctness Score (`ECS`); evaluated 8 proprietary MLLMs (75.15% avg compile) vs 6 compact open-source models including `Gemma-4-E2B-it`, `Gemma-4-E4B-it`, `Qwen3.5-2B/4B/9B`, `Qwen3.6-27B` (39.95% avg compile; `Qwen3.5-2B` 13.24% compile).
- **What we borrow:** Quantifies the baseline compile-rate regime (`~13–40%` for compact open models <9B, including `Gemma-4-E2B-it`) where compile saturation disappears and knowledge injection / curriculum support produces large measurable gains.
- **Quote:** `"six open-source models reach only 39.95%, 23.49, and 21.99, respectively."` (§4.2).

### 5. IaC Generation with LLMs: An Error Taxonomy and A Study on Configuration Knowledge Injection
- **Authors:** Roman Nekrasov, Stefano Fossati, Indika Kumara, Damian Andrew Tamburri, Willem-Jan van den Heuvel
- **Links:** [arXiv:2512.14792](https://arxiv.org/abs/2512.14792) | [HTML](https://arxiv.org/html/2512.14792) | [DOI: 10.1145/3817608](https://doi.org/10.1145/3817608)
- **Venue (verified):** *ACM Transactions on Software Engineering and Methodology* (TOSEM), May 2026 (verified via Crossref `10.1145/3817608`).
- **Method:** Develops a two-dimensional NL2IaC error taxonomy for Terraform and evaluates progressive configuration knowledge injection: Base (no RAG), Naive RAG (vector chunks of Terraform docs), and Graph RAG (`GR-Base` encoding resources, schemas, and inter-resource dependencies, plus `GR-OptMatch`, `GR-LLMSum`, `GR-Ref` variants).
- **Dataset / Metric / Baseline:** Enhanced `IaC-Eval` (457 prompts with cloud emulation); metrics = Technical Validation (`TV`) pass rate, Intent Validation (`IV`) pass rate, and overall `TV & IV` success; baseline = `Base` GPT-4o (`TV` 37.2%, overall 27.1%) vs `Naive RAG` (`TV` 70.2%, overall 52.5%) vs `Graph RAG` (`GR-Base` `TV` 80.3%, `GR-OptMatch` `TV` 84.2%, overall up to 62.6%). Highlights the "Correctness-Congruence Gap" where technical validity rises steeply while intent alignment plateaus.
- **What we borrow:** Supports E2's hypothesis that graph-structured dependency/configuration knowledge produces large technical-validation gains when baseline validation is low (`~37%`), and reinforces keeping compile pass separate from task intent/content preservation.
- **Quote:** `"injecting structured configuration knowledge increased technical validation success to 75.3%"` (Abstract).

---

## I4 — Multi-Hop Faults

### 6. When to use Graphs in RAG: A Comprehensive Analysis for Graph Retrieval-Augmented Generation
- **Authors:** Zhishang Xiang, Chuanjie Wu, Qinggang Zhang, Shengyuan Chen, Zijin Hong, Xiao Huang, Jinsong Su
- **Links:** [arXiv:2506.05690](https://arxiv.org/abs/2506.05690) | [HTML](https://arxiv.org/html/2506.05690) | [OpenReview: VD-AYtP0dve](https://openreview.net/forum?id=VD-AYtP0dve)
- **Venue (verified):** ICLR 2026 (OpenReview forum `VD-AYtP0dve`; direct API returned 403, venue confirmed via OpenReview/ICLR 2026 search listing).
- **Method:** Introduces **GraphRAG-Bench**, scaling query complexity along Knowledge Breadth (triple count) and Reasoning Depth (inference hops) across four task categories (`Fact Retrieval`, `Complex Reasoning`, `Contextual Summarize`, `Creative Generation`) on hierarchical Medical guidelines (NCCN) and Narrative Novels, with stage-specific metrics for graph quality, retrieval, generation, and token cost.
- **Dataset / Metric / Baseline:** Novel + Medical corpora evaluating 11 GraphRAG methods (`MS-GraphRAG`, `HippoRAG`, `HippoRAG2`, `LightRAG`, `Fast-GraphRAG`, `RAPTOR`, etc.) against `Standard RAG` (w/ and w/o rerank); metrics = `Accuracy`, `ROUGE-L`, `Evidence Recall`, `Context Relevance`, `Evidence Coverage`, `Faithfulness`, and average prompt tokens. Vanilla RAG beats GraphRAG on single-passage Fact Retrieval (83.2% Evidence Recall on Novel), whereas GraphRAG excels on Level 2–3 multi-hop reasoning (87.9–90.9% Evidence Recall for HippoRAG) and resists corpus-scale noise.
- **What we borrow:** Explains why single-hop undefined-symbol errors resemble Fact Retrieval (where compiler error alone suffices), motivating E3's multi-hop fault benchmark (chaining option-dependent loading, `CONFLICTS_WITH`, `LOAD_BEFORE`, and class-only commands) and E4's graph-structure ablation.
- **Quote:** `"GraphRAG’s advantages emerge clearly as questions grow more complex."` (§4.2, Obs. 5).

*(Also see **TeXFix-Bench** [arXiv:2608.07617](https://arxiv.org/abs/2608.07617) above for DocMut AST-aware mutation design and golden-compile / mutant-fail gating used in E3.)*

---

## I5 — Decoding-Time Constraints (Future Work)

### 7. SynCode: LLM Generation with Grammar Augmentation
- **Authors:** Shubham Ugare, Tarun Suresh, Hangoo Kang, Sasa Misailovic, Gagandeep Singh
- **Links:** [arXiv:2403.01632](https://arxiv.org/abs/2403.01632) | [HTML](https://arxiv.org/html/2403.01632) | [OpenReview: HiUZtgAPoH](https://openreview.net/forum?id=HiUZtgAPoH)
- **Venue (verified):** *Transactions on Machine Learning Research* (TMLR), 2025 (OpenReview forum `HiUZtgAPoH`; direct API returned 403, venue confirmed via OpenReview/TMLR search listing).
- **Method:** Enforces sound and complete Context-Free Grammar (CFG) constraints during decoding using an incremental LR(1) parser over partial outputs and an offline-constructed **DFA mask store** mapped to the LLM's tokenizer vocabulary `V`, masking invalid tokens at each step in `O(T_union * |A|)` time.
- **Dataset / Metric / Baseline:** JSON, Text-to-SQL, Python and Go (`HumanEval`, `MBXP`) on open-weight models (`Llama-2-7B-chat`, `Gemma2-2B-it`, `Llama-3.2-1B/3B`, `CodeGen-350M`, `WizardCoder-1B`, `LLaMA-7B`); metrics = syntax error count, validation accuracy, generation time, mask-store memory (<2 GB); baselines = `Standard`, `llama.cpp`, `guidance`, `Outlines`, `GCD`. Eliminates JSON syntax errors and reduces Python/Go syntax errors by 91–99%.
- **What we borrow:** Establishes what a LaTeX constraint mask requires—a formal grammar/DFA over valid tokens plus direct logit masking over open-weight tokenizer vocabularies—and why it cannot run on closed API endpoints.
- **Quote:** `"closed-source LLMs, such as GPT-4 or Gemini, do not expose generation logits"` (§5).

### 8. Type-Constrained Code Generation with Language Models
- **Authors:** Niels Mündler, Jingxuan He, Hao Wang, Koushik Sen, Dawn Song, Martin Vechev
- **Links:** [arXiv:2504.09246](https://arxiv.org/abs/2504.09246) | [DOI: 10.1145/3729274](https://doi.org/10.1145/3729274)
- **Venue (verified):** *Proceedings of the ACM on Programming Languages* (PACMPL), PLDI 2025 (published 2025-06-10, verified via Crossref `10.1145/3729274`).
- **Method:** Extends constrained decoding beyond CFGs to context-sensitive type rules using prefix automata and type-inhabitation search over partial expressions, maintaining a live symbol/type environment and zeroing invalid token probabilities `v[t] := 0` during open-weight sampling (Algorithm 1).
- **Dataset / Metric / Baseline:** TypeScript Synthesis, Translation, and Repair on `HumanEval` (159) and `MBPP` (384) from MultiPL-E across 6 open-weight models (`Gemma 2 2B/9B/27B`, `DS Coder 33B`, `CodeLlama 34B`, `Qwen2.5 32B`); metrics = compiler error count and `pass@1`; baselines = `Vanilla` (unconstrained) and idealized `Syntax`-only constraining. Reduces compilation errors by 75.3% (HumanEval) and 52.1% (MBPP) in synthesis vs 9.0%/4.8% for syntax-only constraining.
- **What we borrow:** Explains why syntax-only masks miss symbol/package/order errors in LaTeX: a LaTeX constrained decoder needs a stateful preamble/package symbol environment (tracking loaded packages, load order, and class scope) and logit-vector access `v[t]` on open-weight models.
- **Quote:** `"on average 94% of compilation errors result from failing type checks."` (§1).
