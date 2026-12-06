#!/usr/bin/env python3
"""Score multi-round E1/E2/E3/E4 JSONL logs with exact McNemar, Clopper-Pearson CI,
rounds/tokens to first compile, and body preservation.
"""
from __future__ import annotations

import difflib
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from scipy.stats import beta, binomtest


def body(code: str) -> str:
    m = re.search(r"\\begin\{document\}(.*?)\\end\{document\}", code, re.S)
    return (m.group(1) if m else code).strip()


def clopper_pearson(k: int, n: int) -> Tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    lo = 0.0 if k == 0 else float(beta.ppf(0.025, k, n - k + 1))
    hi = 1.0 if k == n else float(beta.ppf(0.975, k + 1, n - k))
    return (round(lo, 4), round(hi, 4))


def summarize_runs(items: List[dict], raw_rows: List[dict], arms: Optional[List[str]] = None) -> dict:
    if arms is None:
        arms = ["SELF_DEBUG", "SELF_DEBUG_GRAPH"]
    item_map = {it["key"]: it for it in items}

    # Latest valid row per (task_id, arm, round)
    best: Dict[Tuple[str, str, int], dict] = {}
    for r in raw_rows:
        if not r.get("ok"):
            continue
        k = (r["task_id"], r["arm"], int(r["round"]))
        if k not in best or best[k].get("finish") == "length":
            best[k] = r

    per_task: Dict[Tuple[str, str], dict] = {}
    for tid, it in item_map.items():
        ref_code = it.get("golden_code") or it.get("broken_code") or it.get("code") or ""
        ref_body = body(ref_code)
        for arm in arms:
            rounds = sorted(
                [v for (t, a, _), v in best.items() if t == tid and a == arm],
                key=lambda x: int(x["round"]),
            )
            cum_tokens = 0
            first_compile_round = None
            compiling_code = None
            for rr in rounds:
                cum_tokens += int(rr.get("tokens_total") or 0)
                if rr.get("compile_ok") and first_compile_round is None:
                    first_compile_round = int(rr["round"])
                    compiling_code = rr.get("extracted_code", "")
                    break
            pres = (
                difflib.SequenceMatcher(None, ref_body, body(compiling_code)).ratio()
                if compiling_code is not None
                else None
            )
            per_task[(tid, arm)] = dict(
                compile_within_budget=first_compile_round is not None,
                first_compile_round=first_compile_round,
                tokens_used=cum_tokens,
                pres=pres,
            )

    summary_arms = {}
    n = len(item_map)
    for arm in arms:
        vals = [per_task[(tid, arm)] for tid in item_map]
        c = sum(1 for v in vals if v["compile_within_budget"])
        prs = sorted(v["pres"] for v in vals if v["pres"] is not None)
        med_pres = round(prs[len(prs) // 2], 4) if prs else None
        gutted = sum(1 for p in prs if p < 0.5)
        comp_rounds = [v["first_compile_round"] for v in vals if v["first_compile_round"] is not None]
        mean_rounds = round(sum(comp_rounds) / len(comp_rounds), 3) if comp_rounds else None
        total_tokens = sum(v["tokens_used"] for v in vals)
        summary_arms[arm] = dict(
            compiled=c,
            n=n,
            rate=round(c / n, 4) if n else 0.0,
            ci95=clopper_pearson(c, n),
            mean_rounds_when_compiled=mean_rounds,
            total_tokens=total_tokens,
            median_preservation=med_pres,
            gutted_lt_0_5=gutted,
        )

    pairs = {}
    if len(arms) >= 2:
        a, b = arms[0], arms[1]
        a_only = sum(1 for tid in item_map if per_task[(tid, a)]["compile_within_budget"] and not per_task[(tid, b)]["compile_within_budget"])
        b_only = sum(1 for tid in item_map if per_task[(tid, b)]["compile_within_budget"] and not per_task[(tid, a)]["compile_within_budget"])
        pval = float(binomtest(b_only, a_only + b_only, 0.5).pvalue) if (a_only + b_only) else 1.0
        pairs[f"{a}_vs_{b}"] = dict(a_only=a_only, b_only=b_only, exact_mcnemar_p=round(pval, 4))

    return dict(arms=summary_arms, paired=pairs)


def main() -> None:
    items_txt = Path(sys.argv[1]).read_text(encoding="utf-8").strip()
    items = json.loads(items_txt) if items_txt.startswith("[") else [json.loads(l) for l in items_txt.splitlines() if l.strip()]
    raw_rows = [json.loads(l) for l in open(sys.argv[2], encoding="utf-8") if l.strip()]
    res = summarize_runs(items, raw_rows)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
