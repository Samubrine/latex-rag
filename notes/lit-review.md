# Literature review + gap analysis (working draft, Claude)
Sources: Consensus + web search, 2026-10-18. Every item below was returned by a tool; venue notes follow the tool output.

## A. Problem evidence (LaTeX generation)
- TeXpert (Kale & Nadadur, SDP 2025): 440 prompts (250/150/40); GPT-4o/DeepSeek-V3 as LLM judge; hard-set accuracy 0-17.5%. Error shares: logical ~44-59%, formatting ~21-24%, package ~15-30%.
- TeXFix-Bench (2026 preprint): repair benchmark, 18-category LaTeX fault taxonomy from TeX.SE/GitHub; compile spread 56.7-84.2% across engines. Compile success alone overstates repair quality.
- TransLaTeX (Lyn & Graham, SciProdLLM 2025): template conversion with compile verification + placeholder masking; no retrieval.
- PaperOrchestrator (2026): multi-agent writing pipeline, 90.0% compile rate (60 papers).
- Struc-Bench (Tang et al.): complex structured table generation incl. LaTeX.
- LaTeXAgent (GitHub, unreviewed): stateful editing toolkit. Not a competitor.

## B. Graph / structure-grounded code generation (closest neighbours)
- SemanticForge (2025, preprint): repository KGs + SMT-guided beam search; -52% schematic hallucination.
- THINK (SANER 2025): API knowledge DB; GPT-4o program error 41.49% -> 5.58%.
- StepwiseGraphFix (SANER 2026): detects API misuse against library KG; +8.1% relative repair.
- Programming Knowledge Graph (2024 preprint): tree pruning + re-ranking, up to +20% pass@1.
- GraphCoder (ASE 2024), CodexGraph, GraphCodeAgent: repo-level code graphs.
- Deterministic AST + KB post-check (AIware 2026): 100% precision / 87.6% recall on 200 snippets.
- G-Retriever (2024): subgraph retrieval as Prize-Collecting Steiner Tree  -> prior art for our subgraph step.
- GraphRAG, LightRAG, HippoRAG, Graph-RAG survey: general GraphRAG backdrop (text QA, not code constraints).

## C. Constrained decoding (the reviewer-expected competitor)
- Type-constrained decoding (PLDI 2025): compile errors cut by more than half.
- Web-API RAG vs CD (2026 preprint): CD prevents illegal calls; RAG mixed, can hurt.
- Alignment problem (2026 preprint): INCOMPLETE constrainers can cut correctness by up to 97%.  -> our graph is a constrainer; must test incompleteness.
- Synchromesh, CRANE, AdapTrack, TreeCoder, XGrammar family.

## D. Context quality / token claims
- Context length alone hurts (Du 2025); Power of Noise (SIGIR 2024); Repoformer; AllianceCoder; LaMR context pruning.
- Self-repair costs: Olausson 2023; Verma 2026 (preprint).

## E. Gap statement (defensible wording)
To our knowledge, no prior work builds a typed package/command/environment constraint graph for LaTeX and uses conflict-aware subgraph pruning plus topologically ordered preamble serialization to ground LLM generation. Graph-grounded code generation exists for other languages (B); constrained decoding exists for typed languages (C). Novelty = (1) LaTeX package ecosystem as constraint graph, (2) conflict-pruned retrieval, (3) compile-verified evaluation with matched-length and matched-budget controls. LIMITATION: search covered Consensus + web only (no Google Scholar / Semantic Scholar API / ACL full-text); recheck before submission.

## F. Methodology amendments (required)
M1 B3: add blind-resampling at matched token budget next to 1-turn reflexion.
M2 B2: add length-matched control (naive RAG truncated to card length; plus random-text control).
M3 Add a constrained-decoding arm on an open-weights model (API models cannot take custom token masks).
M4 Incompleteness test: randomly drop 10/20/30% of edges; report degradation.
M5 Evaluation: compile + deterministic AST constraint check as primary; no LLM judge (TeXpert's weakness). If a judge is used, different model family.
M6 Report Pass@1, constraint satisfaction, prompt tokens, total tokens, latency, and pass-per-token (Olausson pass@t style).
M7 Conflict edges: mine empirically by pairwise load/use tests (the cloud VM already has pdflatex; publisher classes IEEEtran/acmart/llncs need the user's TeX Live) instead of relying on .cwl or .sty scans.
M8 Dataset: TeXpert Hard has 40 prompts (low power); report CIs; our 100-prompt suite is the primary set; ask for human spot-check of 20.
M9 Model contamination: gemini-3.8-flash may have seen TeXpert; add held-out prompts.
