#!/usr/bin/env python3
"""Matched-budget multi-round repair loop runner for E1, E2, E3, and E4.

Runs up to --max-rounds (default 3) for paired arms:
- SELF_DEBUG: compiler error log feedback only
- SELF_DEBUG_GRAPH: compiler error + error-keyed TeXGraph guidance

Resumable append-only JSONL output. Supports --drop-edge-fraction & --seed for E4.
Reads DEEPSEEK_API_KEY only from env / --env-file (never logs or echoes keys).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src" / "harness"))
sys.path.insert(0, str(ROOT / "src" / "e1"))

from extract import extract_latex
from error_guidance import GraphKnowledge, format_prompt_guidance

OPENCODE_EXE = r"C:\Users\ibra\AppData\Roaming\npm\node_modules\opencode-ai\bin\opencode.exe"


def parse_opencode_events(stdout: str) -> Tuple[str, dict, str]:
    texts: List[str] = []
    tokens: dict = {}
    finish = "stop"
    for line in stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            ev = json.loads(line)
        except Exception:
            continue
        etype = ev.get("type")
        part = ev.get("part") or {}
        if etype == "text" and isinstance(part.get("text"), str):
            texts.append(part["text"])
        elif etype == "step_finish":
            if isinstance(part.get("tokens"), dict):
                tokens = part["tokens"]
            if part.get("reason"):
                finish = part["reason"]
    usage = {
        "prompt_tokens": tokens.get("input", 0) or 0,
        "completion_tokens": (tokens.get("output", 0) or 0) + (tokens.get("reasoning", 0) or 0),
        "output_tokens": tokens.get("output", 0) or 0,
        "reasoning_tokens": tokens.get("reasoning", 0) or 0,
        "total_tokens": tokens.get("total", 0) or 0,
    }
    return "\n".join(texts).strip(), usage, finish


def make_opencode_caller(model: str, timeout_s: int = 180) -> Callable[[str], dict]:
    def call_fn(prompt: str) -> dict:
        err = ""
        for k in range(3):
            tmp = tempfile.mkdtemp(prefix="oc_loop_")
            try:
                p = subprocess.run(
                    [OPENCODE_EXE, "run", "-m", model, "--format", "json", "--pure", "--dir", tmp],
                    input=prompt,
                    capture_output=True,
                    text=True,
                    timeout=timeout_s,
                    errors="replace",
                )
                if p.returncode == 0:
                    text, usage, finish = parse_opencode_events(p.stdout)
                    if text:
                        return dict(ok=True, text=text, usage=usage, finish=finish)
                    err = f"empty text (finish={finish})"
                else:
                    err = f"rc={p.returncode}: {p.stderr[-200:] or p.stdout[-200:]}"
            except subprocess.TimeoutExpired:
                err = f"timeout after {timeout_s}s"
            except Exception as e:
                err = str(e)[:200]
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
            time.sleep(2 * (k + 1))
        return dict(ok=False, error=err, text="", usage={}, finish="error")

    return call_fn


def load_items(path: Path) -> List[dict]:
    txt = path.read_text(encoding="utf-8").strip()
    if txt.startswith("["):
        return json.loads(txt)
    return [json.loads(l) for l in txt.splitlines() if l.strip()]


def compile_latex(pdflatex_exe: str, code: str) -> Tuple[bool, str, str]:
    dd = tempfile.mkdtemp()
    Path(dd, "t.tex").write_text(code, encoding="utf-8")
    try:
        p = subprocess.run(
            [pdflatex_exe, "-interaction=nonstopmode", "-halt-on-error", "-no-shell-escape", "t.tex"],
            cwd=dd,
            capture_output=True,
            text=True,
            timeout=90,
            errors="replace",
        )
        ok = p.returncode == 0
        out = p.stdout
    except subprocess.TimeoutExpired:
        ok = False
        out = "timeout"
    shutil.rmtree(dd, ignore_errors=True)
    i = out.find("\n! ")
    excerpt = out[i + 1 : i + 1 + 700] if i >= 0 else out[-700:]
    m = re.search(r"^! (.*)$", out, re.M)
    err = m.group(1) if m else ""
    return ok, err, excerpt


def build_round_prompt(
    task_text: str,
    code: str,
    err: str,
    log: str,
    arm: str,
    gk: Optional[GraphKnowledge],
    round_idx: int,
) -> str:
    base = (
        f"You are a LaTeX expert (repair round {round_idx}). "
        "The LaTeX code below failed to compile with pdflatex (TeX Live 2023).\n\n"
        f"Task:\n{task_text}\n\n"
        f"Current code:\n```latex\n{code}\n```\n\n"
        f"pdflatex error:\n{log}\n\n"
    )
    if arm == "SELF_DEBUG_GRAPH" and gk is not None:
        diag = gk.retrieve(code, err, log)
        base += format_prompt_guidance(diag) + "\n\n"
    return base + "Fix the code so it compiles while preserving the original content. Return ONLY one ```latex code block."


def parse_sse_stream(lines: Iterable[bytes]) -> dict:
    parts: List[str] = []
    usage: dict = {}
    finish = "stop"
    for raw in lines:
        ln = raw.decode("utf-8", "replace").strip()
        if not ln.startswith("data: "):
            continue
        payload = ln[6:]
        if payload == "[DONE]":
            break
        try:
            d = json.loads(payload)
        except Exception:
            continue
        ch = (d.get("choices") or [{}])[0]
        delta = ch.get("delta") or {}
        if isinstance(delta.get("content"), str):
            parts.append(delta["content"])
        if ch.get("finish_reason"):
            finish = ch["finish_reason"]
        if isinstance(d.get("usage"), dict):
            usage = d["usage"]
    return dict(ok=True, text="".join(parts), usage=usage, finish=finish)


def make_api_caller(
    base_url: str, key: str, model: str, max_tokens: int, stream: bool = False
) -> Callable[[str], dict]:
    def call_fn(prompt: str) -> dict:
        body = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0,
            "max_tokens": max_tokens,
            "stream": stream,
        }
        err = ""
        for k in range(3):
            try:
                req = urllib.request.Request(
                    base_url.rstrip("/") + "/chat/completions",
                    data=json.dumps(body).encode("utf-8"),
                    headers={
                        "Authorization": "Bearer " + key,
                        "Content-Type": "application/json",
                        "User-Agent": "Mozilla/5.0",
                    },
                )
                with urllib.request.urlopen(req, timeout=240) as r:
                    if stream:
                        return parse_sse_stream(r)
                    res = json.loads(r.read().decode("utf-8"))
                msg = res["choices"][0]["message"]
                return dict(
                    ok=True,
                    text=msg.get("content") or "",
                    usage=res.get("usage") or {},
                    finish=res["choices"][0].get("finish_reason"),
                )
            except urllib.error.HTTPError as e:
                err = f"HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:200]}"
                if e.code in (401, 402, 403, 404):
                    break
            except Exception as e:
                err = str(e)[:200]
            time.sleep(3 * (k + 1))
        return dict(ok=False, error=err, text="", usage={}, finish="error")

    return call_fn


def run_pair_for_item(
    item: dict,
    arms: List[str],
    max_rounds: int,
    gk: Optional[GraphKnowledge],
    call_fn: Callable[[str], dict],
    compile_fn: Callable[[str], Tuple[bool, str, str]],
    existing: Dict[Tuple[str, str, int], dict],
    model_name: str,
) -> List[dict]:
    task_id = item["key"]
    task_text = item.get("task_prompt") or item.get("task") or ""
    init_code = item.get("broken_code") or item.get("code") or ""
    init_err = item.get("err") or ""
    init_log = item.get("log") or ""

    out_rows: List[dict] = []
    for arm in arms:
        cur_code, cur_err, cur_log = init_code, init_err, init_log
        for rnd in range(1, max_rounds + 1):
            prev = existing.get((task_id, arm, rnd))
            if prev and prev.get("ok") and prev.get("finish") != "length":
                cur_code = prev["extracted_code"]
                cur_err = prev.get("compile_err", "")
                cur_log = prev.get("compile_log", "")
                if prev.get("compile_ok"):
                    break
                continue

            prompt = build_round_prompt(task_text, cur_code, cur_err, cur_log, arm, gk, rnd)
            resp = call_fn(prompt)
            p_hash = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
            if not resp.get("ok"):
                row = dict(
                    task_id=task_id,
                    arm=arm,
                    round=rnd,
                    ok=False,
                    model=model_name,
                    error=resp.get("error", ""),
                    prompt_sha256=p_hash,
                    ts=time.strftime("%Y-%m-%dT%H:%M:%S"),
                )
                out_rows.append(row)
                break

            cand_code = extract_latex(resp["text"])
            c_ok, c_err, c_log = compile_fn(cand_code)
            row = dict(
                task_id=task_id,
                arm=arm,
                round=rnd,
                ok=True,
                model=model_name,
                finish=resp.get("finish"),
                usage=resp.get("usage"),
                tokens_completion=(resp.get("usage") or {}).get("completion_tokens") or 0,
                tokens_total=(resp.get("usage") or {}).get("total_tokens") or 0,
                compile_ok=c_ok,
                compile_err=c_err,
                compile_log=c_log,
                extracted_code=cand_code,
                text=resp["text"],
                prompt_sha256=p_hash,
                ts=time.strftime("%Y-%m-%dT%H:%M:%S"),
            )
            out_rows.append(row)
            if c_ok:
                break
            cur_code, cur_err, cur_log = cand_code, c_err, c_log
    return out_rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--items", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--backend", choices=["api", "opencode"], default="opencode")
    ap.add_argument("--env-file", default="")
    ap.add_argument("--base", default=os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com"))
    ap.add_argument("--pdflatex", default=r"D:\texlive\2023\bin\windows\pdflatex.exe")
    ap.add_argument("--arms", nargs="+", default=["SELF_DEBUG", "SELF_DEBUG_GRAPH"])
    ap.add_argument("--max-rounds", type=int, default=3)
    ap.add_argument("--max-tokens", type=int, default=16000)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--drop-edge-fraction", type=float, default=0.0)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    if args.backend == "api":
        if args.env_file and os.path.exists(args.env_file):
            for ln in open(args.env_file, encoding="utf-8"):
                if "=" in ln and not ln.lstrip().startswith("#"):
                    k, v = ln.strip().split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
        key = os.environ.get("DEEPSEEK_API_KEY")
        if not key:
            sys.exit("DEEPSEEK_API_KEY missing")
        call_fn = make_api_caller(args.base, key, args.model, args.max_tokens)
    else:
        call_fn = make_opencode_caller(args.model)

    items = load_items(Path(args.items))
    if args.limit:
        items = items[: args.limit]
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    existing: Dict[Tuple[str, str, int], dict] = {}
    if out_path.exists():
        for ln in open(out_path, encoding="utf-8"):
            try:
                d = json.loads(ln)
                if d.get("ok"):
                    k = (d["task_id"], d["arm"], int(d["round"]))
                    if k not in existing or existing[k].get("finish") == "length":
                        existing[k] = d
            except Exception:
                pass

    gk = GraphKnowledge(drop_edge_fraction=args.drop_edge_fraction, seed=args.seed)
    compile_fn = lambda code: compile_latex(args.pdflatex, code)

    with open(out_path, "a", encoding="utf-8") as fh, ThreadPoolExecutor(args.threads) as ex:
        futs = [
            ex.submit(run_pair_for_item, it, args.arms, args.max_rounds, gk, call_fn, compile_fn, existing, args.model)
            for it in items
        ]
        for idx, fut in enumerate(as_completed(futs), 1):
            rows = fut.result()
            for r in rows:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
            fh.flush()
            if idx % 10 == 0 or idx == len(futs):
                print(f"{idx} / {len(futs)}", flush=True)


if __name__ == "__main__":
    main()
