#!/usr/bin/env python3
"""Build pre-registered E4 graph-structure ablation prompts on Pilot 3 informative items.

Takes the 89 graph-informative items from runs/pilot3/items.json + runs/pilot3/prompts.jsonl
(R2_ERR_GRAPH arm) and regenerates ONLY the graph-facts block using
GraphKnowledge(drop_edge_fraction=f, seed=s) for f in {0.1, 0.2, 0.3} and
seeds {101, 202, 303}. Verifies that f=0.0 reproduces 89/89 R2_ERR_GRAPH prompts
byte-for-byte.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src" / "e1"))
from error_guidance import CONFLICTS_WITH, LOAD_BEFORE, GraphKnowledge  # noqa: E402

HEADER_WITH_FACTS = (
    "Verified facts from a LaTeX knowledge graph "
    "(package/class definitions and compile-tested load rules) "
    "that are relevant to this code:\n"
)
HEADER_EMPTY = (
    "Verified facts from a LaTeX knowledge graph: "
    "none of the names in this code or error match a known fact."
)
FOOTER_MARKER = "\n\nFix the code so that it compiles with pdflatex"


def extract_log_excerpt(prompt: str) -> str:
    """Extract pdflatex log excerpt embedded inside an R2_ERR_GRAPH prompt."""
    m = re.search(
        r"pdflatex error \(start of the error message\):\n```\n(.*?)\n```",
        prompt,
        re.S,
    )
    return m.group(1) if m else ""


def build_p3_facts(gk: GraphKnowledge, code: str, log: str, err: str) -> List[str]:
    """Reproduce src/pilot3/hints.py fact generation backed by ablated GraphKnowledge."""
    facts: List[str] = []
    pk, _ = gk.parse_packages(code)
    pkset = set(pk)
    names = set()
    u = gk.extract_undefined_from_log(log, err)
    if u:
        names.add(u)
    try:
        fl = gk.static_missing(code)
    except Exception:
        fl = []
    for t, n in fl:
        if t in ("cmd", "env"):
            names.add((t, n))
    for t, n in sorted(names):
        if t == "cmd":
            p = sorted(gk.cmd_pkg.get(n, ()))
            c = sorted(gk._filtered_cls(n))
            if p:
                facts.append(
                    f"`{n}` is provided by package(s): {', '.join(p[:4])}"
                    + (" (none of these is loaded)" if not (set(p) & gk.closure(pkset)) else "")
                )
            if c:
                facts.append(f"`{n}` exists only in document class(es): {', '.join(c[:4])}")
        else:
            p = sorted(gk.env_pkg.get(n, ()))
            if p:
                facts.append(
                    f"environment `{n}` is provided by package(s): {', '.join(p[:4])}"
                    + (" (none of these is loaded)" if not (set(p) & gk.closure(pkset)) else "")
                )
    for a, b in CONFLICTS_WITH:
        if a in pkset and b in pkset:
            facts.append(
                f"packages `{a}` and `{b}` conflict when loaded together (compile-tested)"
            )
    for a, b in LOAD_BEFORE:
        if a in pk and b in pk and pk.index(b) < pk.index(a):
            facts.append(f"`{a}` must be loaded before `{b}` (compile-tested)")
    if not re.search(r"\\documentclass", code):
        facts.append(
            "the code has no \\documentclass; a complete document needs "
            "\\documentclass ... \\begin{document} ... \\end{document}"
        )
    return facts


def replace_facts_block(prompt: str, facts: List[str]) -> str:
    """Replace the graph-facts section of an R2_ERR_GRAPH prompt."""
    start = prompt.find(HEADER_WITH_FACTS)
    if start < 0:
        start = prompt.find(HEADER_EMPTY)
    if start < 0:
        raise ValueError("Could not locate Verified facts block in prompt")
    end = prompt.find(FOOTER_MARKER, start)
    if end < 0:
        raise ValueError("Could not locate footer marker after facts block")
    if facts:
        block = HEADER_WITH_FACTS + "\n".join(f"- {f}" for f in facts)
    else:
        block = HEADER_EMPTY
    return prompt[:start] + block + prompt[end:]


def condition_arm(frac: float, seed: int) -> str:
    pct = int(round(frac * 100))
    return f"E4_DROP{pct}_S{seed}"


def build_e4_dataset(
    items_path: Path = ROOT / "runs" / "pilot3" / "items.json",
    prompts_path: Path = ROOT / "runs" / "pilot3" / "prompts.jsonl",
    out_meta: Path = ROOT / "runs" / "e4" / "prompts_meta.jsonl",
    out_changed: Path = ROOT / "runs" / "e4" / "prompts_changed.jsonl",
    fractions: Tuple[float, ...] = (0.1, 0.2, 0.3),
    seeds: Tuple[int, ...] = (101, 202, 303),
) -> Dict[str, object]:
    items = json.loads(items_path.read_text(encoding="utf-8"))
    item_by_id = {f"P3_{it['model']}_{it['cls']}_{it['id']}": it for it in items}
    prompts = [json.loads(l) for l in prompts_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    r2_inf = [p for p in prompts if p["arm"] == "R2_ERR_GRAPH" and p.get("informative")]

    gk_zero = GraphKnowledge(drop_edge_fraction=0.0, seed=0)
    mismatches = 0
    for p in r2_inf:
        it = item_by_id[p["task_id"]]
        log = extract_log_excerpt(p["prompt"])
        f0 = build_p3_facts(gk_zero, it["code"], log, it["err"])
        rebuilt = replace_facts_block(p["prompt"], f0)
        if rebuilt != p["prompt"]:
            mismatches += 1
    if mismatches:
        raise RuntimeError(f"Zero-drop reconstruction failed on {mismatches}/{len(r2_inf)} items")

    out_meta.parent.mkdir(parents=True, exist_ok=True)
    meta_rows: List[dict] = []
    changed_rows: List[dict] = []
    summary_counts: Dict[str, int] = {}

    for frac in fractions:
        for seed in seeds:
            gk = GraphKnowledge(drop_edge_fraction=frac, seed=seed)
            arm = condition_arm(frac, seed)
            changed = 0
            for p in r2_inf:
                it = item_by_id[p["task_id"]]
                log = extract_log_excerpt(p["prompt"])
                facts = build_p3_facts(gk, it["code"], log, it["err"])
                new_prompt = replace_facts_block(p["prompt"], facts)
                is_changed = new_prompt != p["prompt"]
                if is_changed:
                    changed += 1
                meta_rows.append({
                    "task_id": p["task_id"],
                    "arm": arm,
                    "orig_arm": "R2_ERR_GRAPH",
                    "drop_edge_fraction": frac,
                    "seed": seed,
                    "changed_from_full": is_changed,
                    "facts": facts,
                    "prompt_sha256": hashlib.sha256(new_prompt.encode("utf-8")).hexdigest(),
                })
                if is_changed:
                    changed_rows.append({
                        "task_id": p["task_id"],
                        "arm": arm,
                        "orig_arm": "R2_ERR_GRAPH",
                        "drop_edge_fraction": frac,
                        "seed": seed,
                        "changed_from_full": True,
                        "facts": facts,
                        "prompt": new_prompt,
                        "orig_id": p.get("orig_id", it["id"]),
                        "source_model": p.get("source_model", it["model"]),
                        "texpert_class": p.get("texpert_class", it["cls"]),
                        "first_error": p.get("first_error", it["err"]),
                    })
            summary_counts[arm] = changed

    with open(out_meta, "w", encoding="utf-8") as fh:
        for r in meta_rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(out_changed, "w", encoding="utf-8") as fh:
        for r in changed_rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")

    sha_meta = hashlib.sha256(out_meta.read_bytes()).hexdigest()
    sha_changed = hashlib.sha256(out_changed.read_bytes()).hexdigest()
    return {
        "n_informative": len(r2_inf),
        "total_conditions_x_items": len(meta_rows),
        "changed_prompts": len(changed_rows),
        "zero_drop_mismatches": mismatches,
        "changed_by_condition": summary_counts,
        "sha256_meta": sha_meta,
        "sha256_changed": sha_changed,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-meta", type=Path, default=ROOT / "runs" / "e4" / "prompts_meta.jsonl")
    ap.add_argument("--out-changed", type=Path, default=ROOT / "runs" / "e4" / "prompts_changed.jsonl")
    args = ap.parse_args()
    stats = build_e4_dataset(out_meta=args.out_meta, out_changed=args.out_changed)
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
