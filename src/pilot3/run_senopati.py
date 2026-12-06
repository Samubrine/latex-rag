#!/usr/bin/env python3
"""Run frozen Pilot 3 prompts against an OpenAI-compatible gateway (e.g. Senopati).

Reuses make_api_caller from src/e1/run_loop.py (with User-Agent header).
Writes rows in the exact schema expected by src/pilot3/score_p3.py.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src" / "e1"))
from run_loop import make_api_caller


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompts", default="runs/pilot3/prompts.jsonl")
    ap.add_argument("--out", default="runs/pilot3/raw_qwen25_14b.jsonl")
    ap.add_argument("--model", default="qwen2.5:14b")
    ap.add_argument("--env-file", default="../senopati.env")
    ap.add_argument("--base", default="https://senopati.lab-alpro.com/llm-gateway/v1")
    ap.add_argument("--max-tokens", type=int, default=8192)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--stream", action="store_true")
    args = ap.parse_args()

    if args.env_file and os.path.exists(args.env_file):
        for ln in open(args.env_file, encoding="utf-8"):
            if "=" in ln and not ln.lstrip().startswith("#"):
                k, v = ln.strip().split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    key = os.environ.get("DEEPSEEK_API_KEY")
    if not key:
        sys.exit("API key missing")
    base = os.environ.get("DEEPSEEK_BASE_URL", args.base)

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

    caller = make_api_caller(base, key, args.model, args.max_tokens, stream=args.stream)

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
            error=res.get("error", ""),
            prompt_sha256=p_sha,
            ts=time.strftime("%Y-%m-%dT%H:%M:%S"),
        )

    n = 0
    with open(out_path, "a", encoding="utf-8") as fh, ThreadPoolExecutor(args.threads) as ex:
        futs = [ex.submit(one, p) for p in todo]
        for fut in as_completed(futs):
            r = fut.result()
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
