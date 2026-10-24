# Defense prep — likely supervisor questions (Claude, 2026-10-19)

1. **"Your original title says package clashes. Where are they?"** We tested 61 packages alone and in all ordered pairs (3,721 loads): 8 failed. Clashes are rare at load time, so the question changed. (Ledger C4/C60.)
2. **"A modern model compiles 98-100%. What problem are you solving?"** Honest answer: on short, simple tasks, none for compilation. The open question is constraint-following and harder documents, and our measurement for that is not yet valid. Do not claim more.
3. **"Why a graph and not a lookup table?"** Today it is effectively a lookup table (REQUIRES edges). Structure-dependent parts (dependency chains, load order, conflict pruning) are designed but unused. Say so.
4. **"Did you compare against letting the model see the compiler error?"** No. It is the strongest rival and the first next step.
5. **"How were the tasks chosen?"** Hand-picked for short references from Simple/Average TeXpert tasks, 20 of them; 20 rewritten by hand with AI assistance. Not random. Seeds (keyword list) written by the same author.
6. **"Is 11/20 vs 7/20 significant?"** No: 4 vs 0 discordant, exact p = 0.125, one model, one sample. Direction only. The checks are also brittle (derived from our reference style).
7. **"Could the model have memorised the benchmark?"** Unknown: the cutoff of deepseek-flash is unverified. Rewritten tasks are the only guard; compile saturation means the pilot can't detect it.
8. **"What did you do about the 17 truncated answers?"** Found by inspecting failures; reran only those with a larger token limit; first log kept; both numbers disclosed.
9. **"Did you use AI to do this?"** Yes: Claude (code, tasks, analysis, slides) and Codex (parsing, harness). Every artefact was compile-checked; two Codex outputs were rejected after checking. State this up front.
10. **"Is your oracle trustworthy?"** pdflatex TeX Live 2023 in the cloud; 245/440 benchmark references compile there; some 'file not found' failures may come from our partial setup.
