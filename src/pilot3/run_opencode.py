#!/usr/bin/env python3
"""Run frozen Pilot 3 prompts via OpenCode CLI (opencode/deepseek-v4.1-flash-free).

Writes output rows in the exact schema consumed by src/pilot3/score_p3.py.
Resumable: skips (task_id, arm) already present with ok=True and finish!='length'.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src" / "e1"))
from run_loop import make_opencode_caller


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompts", default="runs/pilot3/prompts.jsonl")
    ap.add_argument("--out", default="runs/pilot3/raw_opencode.jsonl")
    ap.add_argument("--model", default="opencode/deepseek-v4.1-flash-free")
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--timeout", type=int, default=180)
    args = ap.parse_args()

    with open(args.prompts, encoding="utf-8") as fh:
        prompts = [json.loads(l) for l in fh if l.strip()]
    done = set()
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.exists():
        with open(out_path, encoding="utf-8") as fh:
            for l in fh:
                try:
                    d = json.loads(l)
                    if d.get("ok") and d.get("finish") != "length":
                        done.add((d["task_id"], d["arm"]))
                except Exception:
                    pass

    todo = [p for p in prompts if (p["task_id"], p["arm"]) not in done]
    if args.limit:
        todo = todo[: args.limit]
    print(f"{len(prompts)} total, {len(done)} done, running {len(todo)} with model {args.model}", flush=True)

    caller = make_opencode_caller(args.model, timeout_s=args.timeout)

    def one(p: dict) -> dict:
        res = caller(p["prompt"])
        p_sha = hashlib.sha256(p["prompt"].encode("utf-8")).hexdigest()
        if res["ok"]:
            return dict(
                task_id=p["task_id"],
                arm=p["arm"],
                ok=True,
                model=args.model,
                text=res["text"],
                usage=res["usage"],
                finish=res["finish"],
                prompt_sha256=p_sha,
                ts=time.strftime("%Y-%m-%dT%H:%M:%S"),
            )
        return dict(
            task_id=p["task_id"],
            arm=p["arm"],
            ok=False,
            model=args.model,
            error=res["error"],
            prompt_sha256=p_sha,
            ts=time.strftime("%Y-%m-%dT%H:%M:%S"),
        )

    n = 0
    with open(out_path, "a", encoding="utf-8") as fh, ThreadPoolExecutor(args.threads) as ex:
        for r in ex.map(one, todo):
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
            fh.flush()
            n += 1
            if not r["ok"]:
                print("FAIL", r["task_id"], r["arm"], r["error"], flush=True)
            elif n % 10 == 0 or n == len(todo):
                print(n, "/", len(todo), flush=True)
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
