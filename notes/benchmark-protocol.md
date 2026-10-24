# Benchmark protocol v0.1 (DRAFT, not yet frozen) — Claude, 2026-10-18

Status: **no model has been run.** Everything below is design plus checks on public artefacts.

## 0. Why two cases
A public benchmark can be contaminated for models trained after its release. Two cases separate "does the method help" from "is the score inflated".

| | Case 1 (MVP) | Case 2 |
|---|---|---|
| Benchmark | TeXpert, public, unmodified | TeXpert + a small hand-checked modified set (EXPLORATORY) |
| Models | training cutoff **before 2025-01-05** (earliest commit date of TeXpert's GitHub repo; NOT the arXiv date 2025-06-20) | training cutoff **after** that date |
| Question | Does TeXGraph-RAG beat baselines where leakage is impossible by chronology? | Do gains/scores survive when tasks cannot have been memorised? |
| Contamination | Excluded by chronology, *if cutoff dates are verified* | Measured, not assumed |

Model cutoff dates are **UNVERIFIED** until taken from vendor documentation (see `config/models.yaml`, to be filled when access exists). Never infer them from release date.

## 1. Fact base (verified 2026-10-18)
- TeXpert: Kale & Nadadur, arXiv:2506.16990, submitted 2025-06-20; ACL SDP 2025. Code: github.com/knowledge-verse-ai/TeXpert (commit 32accdb, 2025-09-14). Data on HuggingFace, MIT licence (dataset card). GitHub repo itself shows no LICENSE file.
- `data/TeXpert_Dataset.xlsx` (sha256 9f771cba…9681) holds Simple 250 / Average 150 / Hard 40 = 440 tasks with reference code. The HuggingFace viewer showed only 250 rows; the xlsx has all 440.
- The repo ships raw outputs and the paper's labels from 9 older models (GPT-4o, GPT-4o-mini, Claude-3.5-Sonnet, Gemini-1.5-Flash, Grok-2-1212, Mistral-Large-24.11, Codestral, DeepSeek-Chat-v3, DeepSeek-Coder-33B) for all 440 tasks. These predate the benchmark, so they are Case-1-type models and can be **re-scored without any model access**.

## 2. Findings that change the design (our compile oracle: pdflatex, TeX Live 2023, nonstopmode)
Files: `data/texpert/compiled_texpert.jsonl`, scripts `src/texpert_extract.py`, `src/texpert_compile.py`.
1. Only **245 of 440** reference solutions compile under plain pdflatex here: 76 are fragments without `\documentclass`, 66 need a file/package missing in our environment (biblatex, images), 10 need XeLaTeX/LuaLaTeX (fontspec), 43 fail for other reasons. So the "verified" references are **not** a compile oracle by themselves, and part of the gap is our environment, not TeXpert.
2. Consequence: scoring must define, per task, the engine, wrapper and allowed environment. Tasks whose reference does not compile under the declared setup are excluded or fixed *before* any model run, and the exclusion list is frozen.
3. On the 245-task subset, the 9 old models compile 60–82% of outputs (Wilson 95% CI half-width ≈ 5–6 points). Compile ≠ correct, but zero-shot compile rates are not low. The room for the method is therefore in constraint satisfaction, not raw compilability.
4. Paper "Success" labels and compile status disagree on 30–47% of items; 247 of 2,205 outputs labelled Success do not compile here. Part of this is expected (Success is semantic, compile is syntactic) and part may be our environment. **Not yet concluded**; needs manual inspection of a sample before any statement about the paper's judge.
5. Extraction bug found and fixed on the way: code fences without a newline (```` ```latex\documentclass ````) made all Hard references look broken. First-pass numbers were discarded. Lesson recorded: every scorer change reruns the reference check.

## 3. Case 1 (MVP) design
- Tasks: TeXpert 440 minus the frozen exclusion list from §2.2.
- Arms: B1 zero-shot, B2 naive dense RAG (length-matched control), B3 compile-reflexion, Ours-A (no pruning), Ours-Full. Models: pre-2025-06 cutoff only.
- Primary metrics (no LLM judge): compile pass under the declared engine; deterministic constraint satisfaction (CSR) from per-task machine-checkable specs; pass-per-token.
- Secondary: the paper's LLM-judge label, reported separately and only with calibration on a human-labelled sample.
- Free baseline already available: re-scoring of the 9 published outputs (B1-equivalent) with our scorer.
- Statistics: exact (Clopper–Pearson) or Bayesian intervals, paired McNemar / paired bootstrap-free analysis for arm differences; no CLT error bars (n small per class; Hard has ≤40).

## 4. Case 2 design
- Modified set M: for each selected TeXpert task, deterministic, semantics-preserving transforms (spec in `handoff/inbox/004-*.md`): rename entities/strings/numbers, reorder requirements, change the required package family where a verified checker exists. No LLM paraphrase in the primary set (not reproducible, and rewording alone did not reliably resist contamination in a controlled study).
- Every modified task ships with a machine-checkable spec and a reference that **compiles**, and equivalence of difficulty is checked, not assumed.
- Design = 2×2: model era (old/new) × task version (original/modified).
  - Fidelity check: old models should score the same on original vs modified. If not, the transform changed difficulty and is dropped.
  - Contamination signal: (new − old) gap on original minus the same gap on modified. A positive value is evidence of memorisation of the public set.
  - Ours-vs-baseline effect is reported on both versions; a claim is made only if it holds on M.
- Time-split: add tasks from sources dated after the newest model's cutoff when that cutoff is known.

## 5. Freeze rules (gates)
G1 task list + exclusions + spec files hashed (sha256) and committed before any model call. G2 prompts, decoding settings, seeds, engine and wrapper fixed. G3 analysis script committed before results. G4 every deviation logged in STATUS.md as exploratory. G5 run logs append-only. G6 contamination statements limited to what §4 measures. G7 Claude logs PASS before downstream use.

## 6. Open items / known limits
- Model access and cutoff dates pending (UNVERIFIED).
- Publisher classes and some packages missing in cloud TeX; a full TeX Live on the user's machine is needed for those tasks.
- Hard split: 40 tasks, 18 with compilable references; low power. Report intervals; do not rank models on it.
- TeXpert's task type mix may rarely exercise the package/command constraints our graph encodes; check by classifying tasks (Codex task 005) before claiming relevance.
- Construct validity: write the construct (constraint satisfaction in compilable LaTeX) and map each metric to it; the eight recommendations of the construct-validity review still need to be extracted from the full paper.
- Fresh real-world sampled set (post-cutoff sources) remains planned, not built.

## 7. Amendments 2026-10-19
- **Case 2 is exploratory** (user decision): about 20-30 hand-checked modified tasks, descriptive reporting only, no significance claims. Case 1 remains the confirmatory MVP.
- **Contamination threshold moved to 2025-01-05.** TeXpert's GitHub repo shows its first commit and "Add dataset" on that date (self-reported commit dates; true publication date unverified). Gemini 2.5 Flash/Pro list a January 2025 cutoff, so they are borderline and must not be called clean.
- **Known models:** `gemini-3.8-flash` (released 2026-09-02, cutoff March 2026) = Case 2 type. No Case-1 model with confirmed access yet. The 9 published model outputs in the TeXpert repo (GPT-4o, Claude-3.5-Sonnet, Gemini-1.5-Flash, etc.) are Case-1-type for the baseline only; their exact cutoffs are not yet verified.
- **Confound to report:** if old and new models come from different families, the era effect is mixed with the family effect.
- **Oracle:** every result records TeX Live version and engine. Cloud oracle = TeX Live 2023; the user's local install is not full (inventory in task 006). The two must agree on the 245-reference calibration set before either is used alone.

## 8. Amendment 2026-10-19 (user decision): Case 1 redefined
No free OpenCode model is a confirmed pre-2025 model (see C53), so Case 1 is no longer "old models only".
- **Clean baseline:** the 9 published pre-2025 model outputs in the TeXpert repo, re-scored with our compile oracle. No new runs. Used only as the B1-equivalent reference.
- **Method test:** within-model paired comparison (B1, B2, B3, Ours-A, Ours-Full) on free OpenCode models. Preferred first: `opencode/glm-5.3-flash-free`, `opencode/deepseek-v4.1-flash-free`, `opencode/space-bunny-free`, `opencode/longcat-2.5-preview-free` (zero-retention, no-training per the Zen docs).
- **What we may claim:** the effect of the method on a given model, with intervals. **What we may not claim:** absolute pass rates as clean, or rankings across models. Absolute scores are labelled "contamination unknown".
- **Privacy gate:** the exploratory modified set and any fresh/private tasks are sent only to the four zero-retention models. Five free models may train on prompts (big-pickle, ll-alpha-free, exo-free, mimo-v2.6-flash-free, mimo-v2.5-free) and three NVIDIA endpoints log use; they get public TeXpert tasks only, or are not used.
- **Availability:** all free models are "limited time". Before freezing (G1), re-check the list; record model id, date and route in every run; store raw outputs. If a model disappears mid-study, results stay with that id and are not mixed.
- **Open:** knowledge cutoffs of the four chosen models are UNVERIFIED and must be searched before any contamination statement.
