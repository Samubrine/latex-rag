# TeXGraph-RAG: Speaker Notes and Q&A Prep

Oct 19, 2026 · @ibra & hartmann

## Read this first

This is a progress report on an idea that is **not yet proven**, and the deck says so on purpose. Your strongest position is to be the person who knows exactly what is done, what is a hint, and what is untested. A supervisor who finds a weakness you already named will trust you more, not less.

**The 90-second version (say this if you get cut short):**

> LaTeX is strict: one unknown command and no PDF is produced. We asked whether giving an AI a short card of verified class and package facts, taken from a graph, helps it write LaTeX that compiles and does what was asked. So far we built the graph (7,842 nodes, 18,286 edges, checked against the real compiler), we re-scored nine older models and found that package clashes are rare but missing or unknown commands are real, and we ran one small pilot with one current model. In the pilot almost everything already compiles, so compile success cannot separate the prompts. The card shows a small edge on following the task, but it is 4 tasks against 0 and not statistically significant. We do not claim the method works. Next we fix our checks, test the strongest rival (letting the model read its compiler error), and use harder, randomly sampled tasks.

**Three rules for answering any question:**

1. **Say which kind of statement it is:** a measured fact (compiler said so), a hint (small sample), or an untested idea. Use those exact three words.
2. **Never defend a number beyond its sample.** "20 tasks, one model" is your answer to most challenges. Agree, then say how the next step fixes it.
3. **If you do not know, say how you would find out.** "We have not verified that. We would check it by..." is a complete, respectable answer.

**Who did what (be ready to say plainly):** AI assistance (Claude and Codex) was used for code, task rewriting and slide drafting. Every artefact was compile-checked, the results come from running the real compiler, and a human spot-check of the rewritten tasks is still pending. Say this yourself before anyone asks.

## Slide-by-slide script

About 40 seconds per slide, roughly 10 minutes total. If you only have 5 minutes, give slides 1, 3, 4, 10, 12, 13 and 15 and skip the rest. Each entry: what to **say**, and the one thing the slide is for.

### 1. Cover (20 s)

**Say:** "We are asking whether a graph of package and class rules can help an AI write LaTeX that compiles and does what was asked. This is a progress report: the groundwork is done, we ran one small pilot, and the main experiments are still ahead."

**Purpose:** set expectations before anyone sees a number.

### 2. Background (40 s)

**Say:** "LaTeX is strict. This document uses \\chapter in the article class. \\chapter only exists in report and book, so LaTeX answers Undefined control sequence and produces no PDF. AI models write from memory, usually correctly, but usually is not enough when the output must compile. Our idea is to hand the model a short card of verified facts about the classes and packages the task needs."

**Purpose:** make the problem concrete with one example everyone can follow.

### 3. Problem statement (60 s)

**Say:** "We re-scored the published outputs of nine older models on the TeXpert benchmark: 2,205 outputs. 28 percent did not compile. About one in four of the compile errors is an unknown command or environment, which is the kind of fact a graph can hold. We first assumed package clashes were the cause. We tested 3,721 package-loading combinations and only 8 failed. So clashes are rare, and our question narrowed: does verified class and package knowledge still help, and on which tasks?"

**Purpose:** show you changed your hypothesis because of data. That is a strength.

**Careful:** the 28 percent is 624 of 2,205: 604 outputs that failed with a compiler error plus 20 where no code could be extracted. The bar chart on slide 11 covers only the 604.

### 4. Objectives (30 s)

**Say:** "Four objectives. One, measure how AI-written LaTeX fails: done. Two, build a checked graph: built, with one known fix open. Three, test whether the card beats a plain prompt: pilot only. Four, check whether public benchmark scores are inflated by memorisation: planned, not run."

**Purpose:** the status badges are the honest map of the whole deck. Point at the colours.

### 5. Related work (45 s)

**Say:** "TeXpert benchmarks LaTeX writing by LLMs. GraphCoder and CodexGraph use graphs for code in other languages; GraphRAG does it for text. To our knowledge nobody has built a package-and-command rule graph for LaTeX. We searched Consensus and the web in October 2026 and the search was not exhaustive, so this is a gap, not a result. The real rivals are type-constrained decoding and self-repair, where the model sees its compiler error. Both are untested against our card."

**Purpose:** name your own strongest competitors before a reviewer does.

### 6. Theoretical foundation 1/2: the graph (50 s)

**Say:** "The graph records which command needs which class or package. \\chapter needs report or book. \\fancyhead needs fancyhdr. \\citep needs natbib. It also stores argument shapes. It has 7,842 nodes and 18,286 edges, built from TeXstudio's public completion files. We checked class edges against the real compiler: 730 of 748 agree, 97.6 percent."

**Purpose:** the graph is real and verified against ground truth, not assumed.

### 7. Theoretical foundation 2/2: how we judge (45 s)

**Say:** "Four questions. Does it compile: we run pdflatex, yes or no. Did it follow the task: automatic checks, no AI judge as the main measure. Is the difference real: with 20 tasks luck matters, so we report exact confidence intervals and paired tests and avoid the word significant without one. Did the AI memorise the test: we rewrite tasks so answers cannot be recalled and compare."

**Purpose:** show the evaluation is principled, with Clopper-Pearson intervals and exact sign tests.

### 8. Methodology 1/2: the pipeline (40 s)

**Say:** "Six steps: read the task, pick likely packages from the task text only, look up the graph, write the card, ask the model once at temperature 0, then compile and check. Package picking today is a keyword lookup, not the full graph retrieval we designed."

**Purpose:** be upfront that the implemented system is simpler than the design.

### 9. Methodology 2/2: three prompts (50 s)

**Say:** "Plain: only the task. Rules: the task plus generic safety rules like one complete file and load every package. Card: the same rules plus the graph's card. Rules is the control: it tells us whether any gain comes only from stricter instructions. 40 tasks: 20 public ones, hand-picked for short references, and 20 rewritten versions with new requirements. One model, deepseek-flash, temperature 0. All 120 prompts were fixed and hashed before the run. The keyword list was written by the same author as the tasks."

**Purpose:** why there are three arms and not two, and the limits, stated before the results.

### 10. Progress 1/3: groundwork (30 s)

**Say:** "The graph, the 3,721 loading tests, 245 of the 440 benchmark answers that compile in our setup, and 20 of 20 rewritten tasks that compile. Machine-made rewrites were rejected after checking; the final 20 were written by hand and compile-checked."

**Purpose:** everything here was checked by running the compiler.

### 11. Progress 2/3: what older models get wrong (50 s)

**Say:** "No model was run for this. We compiled the published outputs of nine older models and classified the first error in 604 failures. File not found 147, no document class 128, unknown command 100, unknown environment 54, other 175. Adding the package the graph suggests fixed 29 of 59 tries; a random package fixed 1 of 51. So the graph carries real information, but only 4.8 percent of all failures are fixed this way. The gain is real and small."

**Purpose:** a result that needs no model access, with an honest ceiling.

### 12. Progress 3/3: first pilot (70 s)

**Say:** "Every prompt compiles almost everything: 20 of 20 on both task sets, except the card with 19 of 20 on public tasks. The last column is compile plus passing all our task checks on the rewritten tasks: plain 9, rules 7, card 11 of 20. The card beat rules on 4 tasks and lost on 0, exact p equals 0.125. That is a direction, not a finding. We do not claim the method works. 20 tasks and one model cannot show it."

**Purpose:** the central slide. Say the p-value out loud.

### 13. Honest limits of the pilot (60 s)

**Say:** "Four things the pilot taught us. A setup bug: 17 of 120 answers were cut off by our token limit because the model's reasoning used the budget; we fixed it, reran, and kept the original log. Compiling is not where the headroom is. Our task-following checks are too brittle: valid answers fail when they use a different command than our reference. And it is small and single-source."

**Purpose:** most credibility-building slide. Tell the bug story: it shows you inspected failures one by one.

### 14. Threats to validity (45 s)

**Say:** "What a reviewer would challenge. The strongest rival, self-repair, is not tested. Tasks were chosen, not sampled. Today the graph is only a lookup table, because conflicts proved rare. And memorisation is not ruled out because the model's training cutoff is unknown."

**Purpose:** lead into next steps. Say which one you would fix first: the self-repair baseline.

### 15. Next steps (45 s)

**Say:** "Five steps. Fix the checks. Add the strongest rival: compiler-feedback repair at matched cost, and if it matches the card, the card is not needed. Sample tasks properly with repeats. Add an older model to test memorisation. Improve the graph, fix the \\chapter error, use real retrieval, and freeze the analysis plan in writing before running."

**Purpose:** the order matters. Measurement first, then the rival, then scale.

### 16. References (10 s)

**Say:** "Sources are listed; all numbers come from our own runs logged in the project folder." Then stop and invite questions.

## Numbers cheat sheet

Every figure on the 16 slides, where it came from, and how to say it. All compile results use pdflatex from TeX Live 2023 with `-halt-on-error -no-shell-escape`.

| Number | What it is | How to say it |
| --- | --- | --- |
| 2,205 outputs | 9 older models x 245 tasks, published TeXpert outputs that we re-compiled ourselves. Only tasks whose reference answer compiles in our setup are used. | "We re-scored published outputs; we did not run those models." |
| 28% | 624 of 2,205 did not compile: 604 compiler errors plus 20 where no code could be extracted. | "About 28 percent." If pressed on 604 vs 624, explain the 20. |
| 604 failures | First error classified: file not found 147, no document class 128, unknown command 100, unknown environment 54, other 175. | "The first error the compiler reported." |
| 25.5% ("1 in 4") | 154 of 604 = unknown command (100) + unknown environment (54). The errors a command-to-package graph could address. | "About one in four involve a command or environment that was not defined." |
| 3,721 and 8 | 61 popular packages alone (61) plus every ordered pair (61 x 60 = 3,660) = 3,721 load tests. 8 failed at load time. | "Package clashes are rare. That is why we do not use conflict pruning." |
| 7,842 nodes, 18,286 edges | Graph from TeXstudio's public completion (.cwl) files: classes, packages, commands, environments. 115 packages, 4 classes. | "A typed graph built from public completion files." |
| 97.6% (730/748) | Class edges (command needs class) that agree with the real compiler. Package commands: at least 89% agree. | "We tested the graph against the compiler, not on trust." |
| 245 of 440 | TeXpert reference answers that compile in our setup. The rest are fragments or need missing files. | "We only use the subset where the reference works." |
| 20 of 20 | Rewritten tasks whose reference solution compiles. Two machine-made batches were rejected; these 20 were hand-written and compile-checked. | "Rewritten with new requirements so answers cannot be recalled." |
| 29/59 vs 1/51 | Patch test on addressable failures: add the package the graph suggests (graph covered 59 of 154 = 38%, fixed 29) vs a random package (51 tries, fixed 1). | "The graph beats random, but 29 of 604 is only 4.8 percent of all failures." |
| 120 prompts | 40 tasks x 3 prompt types (plain, rules, card). One model, one answer each, temperature 0. | "Fixed and hashed before the run." |
| 20/20, 20/20, 19/20 | Compile rate, public tasks, plain / rules / card. | "Compile is saturated." |
| 9, 7, 11 of 20 | Rewritten tasks that compile and pass all our automatic checks: plain 9, rules 7, card 11. | "Measures similarity to our reference style as much as correctness." |
| 4 vs 0, p = 0.125 | Card vs rules, paired exact sign test on those checks. Card better on 4 tasks, worse on 0. | "A direction, not a finding." |
| 17 of 120 | Answers cut off by max\_tokens=4000 because the model's reasoning counts toward the limit. Rerun at 16,000. Before the fix compile looked like 72-85%; after, about 98-100%. | "A setup bug we caught and logged." |
| 13 of 20 | Rewritten tasks where at least one automatic check failed on a valid alternative (for example \\geometry). | "Our checks are too brittle." |

**What a Clopper-Pearson interval means here:** 20 of 20 compiling still allows a true rate as low as about 83% (95% interval). 19 of 20 gives about 75% to 100%. So 20/20 vs 19/20 is not a difference you can interpret.

**What an exact sign test with 4 vs 0 means:** if the card and rules were truly equal, getting 4 wins and 0 losses out of 4 differing tasks happens 1 time in 8 by chance (two-sided p = 2 x 1/16 = 0.125). With so few differing tasks, even a perfect 4-0 cannot reach p below 0.05.

## Q&A: likely questions and honest answers

Answers are written to be said aloud, two to four sentences. Where a question has a trap, it is marked.

### The idea and the contribution

**Q. What is new here?** A. To our knowledge, a typed graph of LaTeX class and package rules, built from public completion files and checked against the real compiler, used to give an AI a short card of verified constraints. Graph-grounded generation exists for other languages; we found none for LaTeX. Our search was not exhaustive, so we call it a gap, not a result.

**Q. So does it work?** A. We do not know yet. In the pilot the card shows a small edge on following the task, 4 tasks against 0 versus the rules-only control, with p = 0.125. That is a direction, not a finding. The pilot's main value was showing that the pipeline runs end to end and where our measurement is weak.

**Q. Why not just let the model read its compiler error and try again?** A. That is the strongest rival and the first thing we will test (next step 2, slide 15). If one retry with the compiler error fixes the same failures at similar cost, the card is not needed. We would report that outcome as a result.

**Q. Why call it RAG if it is a keyword lookup?** A. Fair. Today the retrieval step is a keyword list that picks likely packages from the task text, then a graph lookup. Real graph retrieval is designed but not built; slide 8 says so. The name reflects the design.

**Q. Why a graph and not a simple table of commands?** A. For today's use, a table would do the same job, and our own limits slide says the graph is used as a lookup table. The graph earns its place only if dependencies and class scoping matter, such as \\chapter existing only in report and book. Package conflicts, the original motivation, proved rare, so we dropped that part.

**Q. What would convince you the method works?** A. A pre-written analysis plan. The card beating the rules-only control on a larger, randomly sampled set that includes hard tasks, with a paired exact test below 0.05, and beating compiler-feedback repair at matched cost, ideally replicated on a second model.

**Q. What if the card does not beat the rival?** A. Then that is the finding, and we report it. What remains useful is the verified graph, the failure analysis of nine models and the measurement setup.

### The graph

**Q. Where does the graph come from?** A. TeXstudio's public completion files (.cwl) for classes and packages: 7,842 nodes and 18,286 edges, covering 115 packages and 4 classes. We did not build it from the benchmark, so it cannot contain the benchmark answers.

**Q. How do you know it is correct?** A. We tested it against the real compiler. Of 748 class edges tested, 730 agree (97.6%). Package commands agree at least 89% of the time. It is not perfect, and one known error is open: the \\chapter edges, with a fix queued.

**Q. What are the limits of using completion files?** A. They are written for editor autocompletion, not as formal specifications, and they cover only the packages and commands someone documented. In our patch test the graph covered 38% of the wrong names (59 of 154), so coverage is a real limit.

**Q. Why only 4 classes and 115 packages?** A. Scope for a pilot. It was the set we could build and check against the compiler in the time we had. Extending coverage is possible but is not the bottleneck right now.

**Q. Why did you test 61 packages for conflicts but the graph has 115?** A. The conflict test needs every ordered pair, which grows quickly: 61 packages gives 3,721 tests. We stopped at the popular 61. Only 8 failed, so we judged more testing was not worth it.

### The method and the design

**Q. How are packages picked for the card? Could that leak the answer?** A. Picked from the task text only, never from the model's answer or the reference. The keyword list was written by the same author as the tasks, which is a risk of unconscious tuning. We flag it on slide 9. A fix is a blind keyword list or an automatic retriever.

**Q. The card is longer than the plain prompt. Is that the effect?** A. That is why there is a Rules arm: the task plus the same generic rules, but no graph facts. Comparing card with rules separates the graph's contribution from the effect of a longer, stricter prompt.

**Q. Why did Rules score lower than Plain on the checks, 7 against 9?** A. We do not want to over-read that. With 20 tasks that gap is within noise, and our checks reward matching our reference style, so stricter instructions may change style without making the answer worse. It is one more sign the checks are too brittle.

**Q. Why temperature 0 and one answer per prompt?** A. For reproducibility in a first pilot. The cost is that we did not measure run-to-run variation. Next steps include repeated answers per prompt.

**Q. Why pdflatex and TeX Live 2023 only?** A. One fixed, reproducible judge. Other engines such as XeLaTeX or LuaLaTeX may behave differently. Part of our setup was a partial TeX install, so some file-not-found errors may be our environment, not the model; slide 3 says so.

### Results and statistics

**Q. Compile is 20/20. What does the pilot actually tell you?** A. That compiling is not where the headroom is for this model on these tasks, so compile rate cannot separate the prompts. It also told us where the measurement is weak: our task-following checks. We state both on slide 13.

**Q. The card won only 4 tasks to 0. Why not run more?** A. A paired sign test only counts tasks where the two prompts differ. With 4 such tasks the smallest possible two-sided p is 0.125, so no result at this size could have reached significance. That is why the next step uses more, randomly sampled tasks.

**Q. Are the three comparisons corrected for multiple testing?** A. No, and we do not claim significance anywhere, so there is nothing to correct. In the next round we will name one primary comparison, card against rules, in writing before running.

**Q. What does 20/20 compile really mean statistically?** A. With 20 tasks, 20 of 20 is consistent with a true rate as low as about 83% (exact 95% interval). So 20/20 versus 19/20 is not a difference you can interpret.

**Q. You reran 17 answers. Is that cherry-picking?** A. No. Only answers cut off by our own token limit were rerun, with the same prompts and settings except a larger limit, for every prompt type. The original log is kept. The bug made models look worse, 72 to 85 percent compiling instead of about 98 to 100, so it was against our interest, not for it.

**Q. What are "checks" and why do you distrust them?** A. After compiling, we look for required commands, environments or text, derived from our reference answers. A valid answer that uses a different command, for example \\geometry for margins, fails. 13 of the 20 rewritten tasks had at least one such failure. So the last column measures similarity to our reference as much as correctness. Fixing this is next step 1: accept alternatives and inspect the compiled PDF.

**Q. Does compiling mean the document is right?** A. No. A document can compile and still be wrong: wrong layout, missing content. That is why we have a second question, does it follow the task, and why the checks exist. They are the weaker part of our measurement today.

**Q. What does 29/59 vs 1/51 tell me?** A. Among failures where a command or environment was undefined, adding the package the graph suggests fixed 29 of the 59 where the graph had an answer. A random package fixed 1 of 51. So the graph carries real information. But 29 is only 4.8 percent of all 604 failures, so a graph patch alone is a small gain.

### Fairness, validity and AI use

**Q. Who wrote the 20 rewritten tasks? Is there bias?** A. They were drafted with AI assistance and then compile-checked: every reference compiles. The same author wrote the tasks, the keyword list and the checks, which is a limitation we list on slides 9 and 13. A human spot-check is pending. A fix is tasks written blind to the method.

**Q. Why rewrite tasks at all?** A. To guard against memorisation. If a model has seen the public benchmark, original tasks overstate ability. Rewritten tasks have new requirements, so answers cannot simply be recalled. Comparing original and rewritten scores is how we test that.

**Q. Can you rule out that the model saw the benchmark?** A. No. The model's exact version and training cutoff are not verified; the API lists it only as deepseek-flash. That is why next step 4 is an older model trained before the benchmark existed.

**Q. Did you use AI to do this project?** A. Yes, and it is on slides 9 and 16: Claude and Codex helped with code, task rewriting and slide drafting. We did not use an AI judge to score anything. The scores come from the real compiler, and every artefact was compile-checked. Be ready to explain every design choice and number in your own words.

**Q. Why should we trust a result from one model and 20 tasks?** A. You should not trust it as a result, and we do not present it as one. It is a pilot. Slide 14 lists exactly why: one model, chosen tasks, one author. The next steps are designed to remove each of those limits.

### Planning

**Q. What is your plan and what do you need?** A. Five steps in order: fix the checks, test the compiler-feedback rival, sample tasks properly with repeats, add an older model, then improve the graph and freeze the analysis plan. The main outside dependency is access to a model trained before the benchmark appeared.

**Q. What would you do first with one more week?** A. Fix the checks and run the self-repair baseline. Measurement first, then the rival, because more data cannot help if the checks reward the wrong thing.

**Q. What is the real-world value if it works?** A. People already use AI to write LaTeX, and a document that fails to compile is useless. A cheap, verified card could improve reliability for any model, especially for class-specific and package-specific commands.

## Traps, do-not-say list and what is unverified

### Fix or check on the slides themselves

1. **Cover, student numbers.** One number is 502524118 (9 digits), the other 5025241046 (10 digits). Check it. The file name also spells the surname "Annugerah" while the slide says "Anugerah".
2. **Slide 15, "benchmark appeared (January 2025)".** TeXpert's arXiv paper was first submitted on 20 June 2025 (I checked). The dataset may have been public earlier, but I could not confirm that. Safer wording: "a model trained before the benchmark was public."
3. **Slide 3, "missing package or class name".** The 25.5% is precisely unknown command (100) plus unknown environment (54). Say "a command or environment that was not defined."
4. **Slide 3 and 11, the 147 "file not found".** Part may come from our partial TeX install, not the model. The slide footnote says so; do not present all 147 as model mistakes.
5. **Slide 11, "no document class" (128).** I believe many are fragments with no preamble, but that is not verified. If asked, say "we have not broken that one down."
6. **Slide 12 title, "small edge on following the task".** Our checks are brittle, so the edge may be style similarity to our reference. Say "a small edge on our checks".
7. **Reference \[10\].** The slide gives no authors. The type-constrained paper exists: Mündler et al., Type-Constrained Code Generation with Language Models, PLDI 2025, arXiv 2504.09246 (found by search, not read in full). Olausson et al. (2023) is the self-repair paper, cited from memory; confirm title before quoting.
8. **Model name.** The API reports only "deepseek-flash". Do not say a version number such as 4.1 on stage.
9. **How the 115 packages were chosen.** I am not certain; ask me before you are asked.
10. **The open \\chapter fix.** A known error in some class-only edges, found by compiler check, fix queued. I cannot yet say its full effect on the numbers; say exactly that.
11. **Dataset** must need further validation, and it is made by experts (consulting) primary data. Might require ethical clearance

### Do not say

- "The method works", "it improves", "it proves", "significant" (we have no significant result).
- "Evaluated on TeXpert" as if comparable to the paper's numbers. We used 245 reference-compiling tasks plus 20 hand-picked ones and our own checks.
- "State of the art" or "novel" without "to our knowledge".
- "AI judge" in any sense: nothing was scored by an AI.
- That the model "cannot have" seen the tasks. Say "may have".

### Say with confidence

- Every compile result comes from the real compiler, and the original log of the truncation bug is kept.
- We changed our hypothesis when the data (8 failures in 3,721) disagreed.
- The graph was tested against ground truth: 730 of 748 class edges agree.
- All limits on slides 13 and 14 are ones we found ourselves.

### Delivery

- Slow down on slide 12. Read the p-value aloud, then say "a direction, not a finding".
- Spend your time on slides 3, 12, 13 and 15; they carry the argument. Move quickly through 6 to 10.
- If a question stumps you, use the template: "We have not measured that. We would find out by...", then name the next step.

### Not in these slides: newer results

After these slides were exported, a second run on 55 harder tasks was done. Compile results out of 55: plain 47, rules 51, card 52, and plain with one compiler-error retry 53. None of the differences is significant, and the rules control and the self-repair retry both match the card. If someone asks whether the self-repair rival was tested, you may say a first look suggests it does at least as well as the card, and that the details are coming in the next version of the deck. Do not quote these numbers as part of this presentation.
