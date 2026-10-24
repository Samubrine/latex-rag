# 003 compile-based conflict mining (Claude, cloud TeX Live 2023, article class)
Oracle: pdflatex -halt-on-error, 61 singles + 3,660 ordered pairs = 3,721 tests. Load-only document (`\begin{document}x\end{document}`).
Results: 3,713 ok / 8 error. All 61 singles compile.
- CONFLICTS_WITH (fail in both orders): algorithm+algorithm2e (\algorithm / \listofalgorithms already defined); algorithmic+algpseudocode (\algorithmic / \algorithmicindent already defined).
- LOAD_BEFORE (order-dependent): amsmath<cleveref; hyperref<cleveref; cleveref<... fails before glossaries and mathtools (both load amsmath internally: cleveref must be loaded after amsmath).
- Everything else loads cleanly in both orders. 354 passing pairs emit warnings (compat-mode, graphics, shell-escape, `cite` notice) - not conflicts.
LIMITATION: load-time only. subfig+subcaption loads fine in both orders; its clash (C19) only shows when both are used. Usage-level conflicts need usage tests (next).
Caveat: C14-type claims hold; `algorithm2e`+`algorithm` fails both orders (C35 confirmed independently).
