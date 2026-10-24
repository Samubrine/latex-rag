# Shared workspace rules (read first: Claude + Codex/Gemini)

Project: TeXGraph-RAG (constraint-graph retrieval for compilation-safe LaTeX generation).
Model for Codex-side work: agy/gemini-3.8-flash (routed via opencodex).

## Roles
- Claude: research, verification, literature, gap analysis, methodology, review of all outputs.
- Codex/Gemini: bulk generation and mechanical work only, via handoff files.

## Loop (all communication is files in this folder)
1. Claude writes a task to `handoff/inbox/NNN-<name>.md` (goal, inputs, output format, acceptance checks).
2. Codex reads it, writes result to `handoff/outbox/NNN-<name>.<ext>` and appends one line to `STATUS.md`.
3. Claude validates against the acceptance checks, records PASS/FAIL in `STATUS.md`, and issues fixes as NNN-b.
Never edit another agent's file in place; write a new file or append to STATUS.md.

## Hard rules for Codex/Gemini
- NEVER invent citations, papers, authors, numbers, package behaviours, or URLs. If unsure write `UNVERIFIED`.
- Do not state a claim as fact unless the task file supplied it or you can point to a file here.
- Stay inside this folder. Do not install packages or download large files (disk is tight).
- Keep every output file under 1 MB. Do not run experiments unless a task says so.
- Do not touch `ledger/` (Claude owns it).
