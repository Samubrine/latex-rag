#!/usr/bin/env python3
"""Score E4 graph-structure ablation runs on Pilot 3 informative items (n=89).

Combines unchanged R2_ERR_GRAPH completions from Pilot 3 raw JSONL with
changed-prompt completions from E4 raw JSONL, compiles unique LaTeX documents
with pdflatex (using an in-memory SHA-256 compile cache so identical outputs
compile once), and computes per-seed and pooled exact McNemar tests,
Clopper-Pearson 95% CIs, and Spearman monotonicity across 0% -> 10% -> 20% -> 30%.
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Dict, List, Tuple

from scipy.stats import binomtest, spearmanr

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src" / "e1"))
sys.path.insert(0, str(ROOT / "src" / "harness"))

from extract import extract_latex  # noqa: E402
from score_loop import body, clopper_pearson  # noqa: E402


def compile_code(code: str, pdflatex: str) -> Tuple[bool, str]:
    if not code or not code.strip():
        return False, "empty"
    tmp = tempfile.mkdtemp(prefix="e4_comp_")
    try:
        Path(tmp, "t.tex").write_text(code, encoding="utf-8")
        try:
            p = subprocess.run(
                [pdflatex, "-interaction=nonstopmode", "-halt-on-error", "-no-shell-escape", "t.tex"],
                cwd=tmp,
                capture_output=True,
                text=True,
                timeout=60,
                errors="replace",
            )
            ok = p.returncode == 0
            out = p.stdout
        except subprocess.TimeoutExpired:
            ok = False
            out = "! timeout"
        m = re.search(r"^! (.*)$", out, re.M)
        err = "" if ok else (m.group(1) if m else "no_pdf")
        return ok, err
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def mcnemar_exact(a_bools: List[bool], b_bools: List[bool]) -> dict:
    a_only = sum(1 for a, b in zip(a_bools, b_bools) if a and not b)
    b_only = sum(1 for a, b in zip(a_bools, b_bools) if b and not a)
    tot = a_only + b_only
    p = 1.0 if tot == 0 else float(binomtest(min(a_only, b_only), tot, 0.5).pvalue)
    return {
        "a_only": a_only,
        "b_only": b_only,
        "exact_p": round(p, 6),
    }


def load_latest_ok(path: Path) -> Dict[Tuple[str, str], dict]:
    out: Dict[Tuple[str, str], dict] = {}
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            r = json.loads(line)
            if r.get("ok") and r.get("finish") != "length":
                out[(r["task_id"], r["arm"])] = r
    return out


def score_e4(
    e4_prompts_path: Path,
    e4_raw_changed_path: Path,
    p3_raw_path: Path,
    p3_items_path: Path,
    pdflatex: str,
    out_path: Path,
    threads: int = 8,
) -> dict:
    items = json.loads(p3_items_path.read_text(encoding="utf-8"))
    inf_items = {f"P3_{it['model']}_{it['cls']}_{it['id']}": it for it in items if it.get("informative")}
    task_ids = sorted(inf_items.keys())
    e4_prompts = [json.loads(l) for l in e4_prompts_path.read_text(encoding="utf-8").splitlines() if l.strip()]

    p3_raw = load_latest_ok(p3_raw_path)
    e4_changed_raw = load_latest_ok(e4_raw_changed_path)

    # Assemble complete (task_id, arm) -> text map including R1_ERR, R2_ERR_GRAPH (0%), and all 9 E4 conditions
    arm_texts: Dict[Tuple[str, str], str] = {}
    for tid in task_ids:
        arm_texts[(tid, "R1_ERR")] = extract_latex(p3_raw[(tid, "R1_ERR")]["text"])
        arm_texts[(tid, "R2_ERR_GRAPH")] = extract_latex(p3_raw[(tid, "R2_ERR_GRAPH")]["text"])

    conditions = sorted({(r["drop_edge_fraction"], r["seed"], r["arm"]) for r in e4_prompts})
    for r in e4_prompts:
        tid, arm = r["task_id"], r["arm"]
        if r["changed_from_full"]:
            arm_texts[(tid, arm)] = extract_latex(e4_changed_raw[(tid, arm)]["text"])
        else:
            arm_texts[(tid, arm)] = arm_texts[(tid, "R2_ERR_GRAPH")]

    # Deduplicate by code SHA-256 before calling pdflatex
    code_by_sha: Dict[str, str] = {}
    sha_for_key: Dict[Tuple[str, str], str] = {}
    for key, code in arm_texts.items():
        h = hashlib.sha256(code.encode("utf-8")).hexdigest()
        sha_for_key[key] = h
        if h not in code_by_sha:
            code_by_sha[h] = code

    unique_shas = list(code_by_sha.keys())
    compile_cache: Dict[str, Tuple[bool, str]] = {}
    with ThreadPoolExecutor(max_workers=threads) as ex:
        results = list(ex.map(lambda h: compile_code(code_by_sha[h], pdflatex), unique_shas))
    for h, res in zip(unique_shas, results):
        compile_cache[h] = res

    def eval_arm(arm: str) -> Tuple[dict, List[bool]]:
        oks: List[bool] = []
        prs: List[float] = []
        for tid in task_ids:
            code = arm_texts[(tid, arm)]
            ok, _ = compile_cache[sha_for_key[(tid, arm)]]
            oks.append(ok)
            if ok:
                ref_body = body(inf_items[tid]["code"])
                prs.append(difflib.SequenceMatcher(None, ref_body, body(code)).ratio())
        c = sum(1 for x in oks if x)
        n = len(oks)
        prs.sort()
        med_pres = round(prs[len(prs) // 2], 4) if prs else None
        gutted = sum(1 for p in prs if p < 0.5)
        return {
            "compiled": c,
            "n": n,
            "rate": round(c / n, 4),
            "ci95": clopper_pearson(c, n),
            "median_preservation": med_pres,
            "gutted_lt_0_5": gutted,
        }, oks

    r1_summary, r1_oks = eval_arm("R1_ERR")
    r2_summary, r2_oks = eval_arm("R2_ERR_GRAPH")

    per_condition = {}
    by_frac: Dict[float, List[Tuple[int, str, dict, List[bool]]]] = {}
    for frac, seed, arm in conditions:
        s, oks = eval_arm(arm)
        s["vs_full_0pct"] = mcnemar_exact(r2_oks, oks)
        s["vs_r1_err"] = mcnemar_exact(r1_oks, oks)
        per_condition[arm] = s
        by_frac.setdefault(frac, []).append((seed, arm, s, oks))

    pooled_by_fraction = {}
    spearman_x = [0.0]
    spearman_y = [r2_summary["rate"]]
    for frac in sorted(by_frac.keys()):
        entries = by_frac[frac]
        pooled_full: List[bool] = []
        pooled_drop: List[bool] = []
        pooled_r1: List[bool] = []
        seed_rates = []
        for seed, arm, s, oks in entries:
            pooled_full.extend(r2_oks)
            pooled_drop.extend(oks)
            pooled_r1.extend(r1_oks)
            seed_rates.append(s["rate"])
            spearman_x.append(frac)
            spearman_y.append(s["rate"])
        c_pool = sum(1 for x in pooled_drop if x)
        n_pool = len(pooled_drop)
        pooled_by_fraction[str(frac)] = {
            "compiled_pooled": c_pool,
            "n_pooled": n_pool,
            "mean_compiled": round(c_pool / len(entries), 2),
            "mean_rate": round(sum(seed_rates) / len(seed_rates), 4),
            "pooled_ci95": clopper_pearson(c_pool, n_pool),
            "pooled_vs_full_0pct": mcnemar_exact(pooled_full, pooled_drop),
            "pooled_vs_r1_err": mcnemar_exact(pooled_r1, pooled_drop),
        }

    rho, rho_p = spearmanr(spearman_x, spearman_y)
    # Also compute mean rate across the 4 fractions [0.0, 0.1, 0.2, 0.3]
    frac_means_x = [0.0] + sorted(by_frac.keys())
    frac_means_y = [r2_summary["rate"]] + [pooled_by_fraction[str(f)]["mean_rate"] for f in sorted(by_frac.keys())]
    rho_means, rho_means_p = spearmanr(frac_means_x, frac_means_y)

    report = {
        "pdflatex": pdflatex,
        "unique_programs_compiled": len(unique_shas),
        "baseline_R1_ERR": r1_summary,
        "baseline_R2_ERR_GRAPH_0pct": r2_summary,
        "baseline_R2_vs_R1": mcnemar_exact(r1_oks, r2_oks),
        "per_condition": per_condition,
        "pooled_by_fraction": pooled_by_fraction,
        "spearman_across_runs": {"rho": round(float(rho), 4), "p": round(float(rho_p), 6)},
        "spearman_fraction_means": {"rho": round(float(rho_means), 4), "p": round(float(rho_means_p), 6)},
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--e4-prompts", type=Path, default=ROOT / "runs" / "e4" / "prompts_meta.jsonl")
    ap.add_argument("--e4-raw-changed", type=Path, default=ROOT / "runs" / "e4" / "raw_qwen25_14b_changed.jsonl")
    ap.add_argument("--p3-raw", type=Path, default=ROOT / "runs" / "pilot3" / "raw_qwen25_14b.jsonl")
    ap.add_argument("--p3-items", type=Path, default=ROOT / "runs" / "pilot3" / "items.json")
    ap.add_argument("--pdflatex", default=r"D:\texlive\2023\bin\windows\pdflatex.exe")
    ap.add_argument("--out", type=Path, default=ROOT / "runs" / "e4" / "score_e4_tl2023.json")
    ap.add_argument("--threads", type=int, default=8)
    args = ap.parse_args()
    rep = score_e4(
        e4_prompts_path=args.e4_prompts,
        e4_raw_changed_path=args.e4_raw_changed,
        p3_raw_path=args.p3_raw,
        p3_items_path=args.p3_items,
        pdflatex=args.pdflatex,
        out_path=args.out,
        threads=args.threads,
    )
    print(json.dumps(rep, indent=2))


if __name__ == "__main__":
    main()
