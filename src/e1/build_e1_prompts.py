#!/usr/bin/env python3
"""Freeze E1 Round-1 prompts (257 held-out eligible items x 2 arms = 514 prompts)."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src" / "e1"))
from error_guidance import GraphKnowledge, format_prompt_guidance


def main() -> None:
    items_path = ROOT / "runs" / "e1" / "items.json"
    out_path = ROOT / "runs" / "e1" / "round1_prompts.jsonl"
    items = json.load(open(items_path, encoding="utf-8"))
    gk = GraphKnowledge()

    rows = []
    for it in items:
        diag = gk.retrieve(it["code"], it["err"], it["log"])
        base = (
            "You are a LaTeX expert. Your earlier code for the task below failed to compile with pdflatex (TeX Live 2023).\n\n"
            f"Task:\n{it['task_prompt']}\n\n"
            f"Earlier code:\n```latex\n{it['code']}\n```\n\n"
            f"pdflatex error:\n{it['log']}\n\n"
        )
        p_sd = base + "Fix the code so it compiles while preserving the original content. Return ONLY one ```latex code block."
        p_sdg = base + format_prompt_guidance(diag) + "\n\nFix the code so it compiles while preserving the original content. Return ONLY one ```latex code block."
        rows.append(dict(task_id=it["key"], arm="SELF_DEBUG", prompt=p_sd))
        rows.append(dict(task_id=it["key"], arm="SELF_DEBUG_GRAPH", prompt=p_sdg))

    with open(out_path, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")

    sha = hashlib.sha256(out_path.read_bytes()).hexdigest()
    items_sha = hashlib.sha256(items_path.read_bytes()).hexdigest()
    print(f"E1 items={len(items)} items_sha256={items_sha}")
    print(f"E1 round1_prompts={len(rows)} prompts_sha256={sha}")


if __name__ == "__main__":
    main()
