# Task 006 — environment inventory (Codex, runs on the user's Windows PC). No LLM calls for scoring.

## A. TeX Live inventory (user's install is at C:/texlive, not full)
1. Write the output of `pdflatex --version`, `xelatex --version`, `lualatex --version`, `latexmk -v`, `tlmgr --version` (whichever exist; note which are missing) to `handoff/outbox/006-texlive.txt`.
2. List installed schemes/collections if `tlmgr` works: `tlmgr info --only-installed` (trim to package names only, one per line) -> `handoff/outbox/006-texlive-packages.txt`.
3. For each package name in `data/packages.txt` plus: babel tocloft ragged2e filecontents indentfirst amsfonts tocbibind lastpage fontspec biblatex iftex, run `kpsewhich <name>.sty` and record found/missing -> `handoff/outbox/006-kpse.csv` (name,found,path).
4. Report free disk space on C: and D: (numbers only).

## B. Local compile calibration (so there is one agreed oracle)
Input: `data/external/TeXpert_Dataset.xlsx` (sha256 must be 9f771cba6172edd5567de88e98b5ab0e07ff4014bbfc40e01d2fd86196c79681) and `data/texpert/compiled_texpert.jsonl` (keys `reference|REF|<Class>|<ID>`, field `status`). Take the 245 ids whose status is ok in Claude's run. Strip Markdown fences with the `strip()` function from `src/texpert_extract.py` (assert no "```" remains). Compile each with `pdflatex -interaction=nonstopmode -halt-on-error -no-shell-escape` in a fresh temp dir, 60 s timeout.
Output `handoff/outbox/006-local-compile.jsonl`: `{"key","status":"ok|error|timeout","error_first_line"}`. Do not interpret. If pdflatex is missing, write `NEEDS-CLAUDE-ORACLE` and stop B.

## C. Model route inventory (names only)
List the model ids reachable through the user's routes (Codex CLI model picker, opencodex/`ocx`, agy). Use whatever command lists them. **Do not print, copy or store any API key, token, URL with credentials, or auth file contents.** Write `handoff/outbox/006-models.txt`: one line per model id, plus the route (codex / opencodex / agy). If you can only get ids by reading a config file, extract the ids only and say so.
Do NOT call any model to test it. Do not run experiments.

Append one line to STATUS.md. Any step that could not be run is reported as `NOT-RUN` with the reason, never as pass.
