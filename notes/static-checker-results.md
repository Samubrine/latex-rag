# Static graph checker: exploratory result (2026-10-19, Claude)

Question: can the graph (v3) flag failing LaTeX BEFORE compiling, with no model calls?
Rules (src/static/static_check_v2.py): R1 command used but its provider package/class is not loaded (after REQUIRES_DEP closure, minus commands already defined in the bare class and local \newcommand etc.); R2 same for environments; R3 no \documentclass; R4 \usepackage before \documentclass.
Data: 2,185 published TeXpert outputs with code (9 older models, tasks whose reference compiles): 1,581 compile, 604 fail. Ground truth = pdflatex TL2023.

## Result (graph rules R1+R2 only)
- Failures flagged: 85/604 = 14% (95% CI 11.4-17.1%). Undefined-command failures: 65/100. Undefined-environment: 2/54 (graph env coverage low; many are fragments with no documentclass).
- False alarms on compiled-OK outputs: 12/1581 = 0.8% (CI 0.4-1.3%). Precision of a flag: 85/97 = 88%.
- With trivial R3 (no \documentclass, not a graph fact): 320/604 = 53% caught, same 12 false alarms. 235 failures are no-documentclass: mostly an output-format problem (fragment, not a document), which the RULES prompt addresses.
- file-not-found 4/147 caught: the checker has no package-existence list. 'other' (syntax) 74/175 mostly via R3.
- Cost: well under 1 ms per output vs seconds per compile.

## Caveats (important)
- TUNED ON THE SAME DATA. First version had 61 false alarms (3.9%): beamer base list was broken and xcolor[table] loads colortbl (option-dependent loading not in graph). Fixed both, 12 left. So 0.8% is optimistic.
- Held-out check on pilot 2 (DeepSeek outputs, 165): 3/15 failures caught, 3/150 false alarms (2%). Small n.
- Exploratory, not pre-registered. Graph v3 still has the known \chapter-edge issue.
- Does not replace the compiler: warnings (overfull hbox), layout, semantics are not covered.

## Reading
The graph works as a cheap, high-precision pre-check but with low recall (~14% of failures). Standalone it is not a strong claim; as the first stage of a repair loop (flag -> graph hint -> retry) it is plausible. Needs a proper test: graph-guided repair vs plain self-repair at equal calls (see methodology in chat).
