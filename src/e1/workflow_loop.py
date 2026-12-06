"""Matched-budget 3-round repair loop via Antigravity run_workflow (Gemini 4 Hydrogen).

Args:
  items: str (path relative to workspace root, e.g. 'data/e3_multihop_faults.jsonl' or 'runs/e1/items.json')
  out: str (path relative to workspace root, e.g. 'runs/e3/raw_hydrogen.jsonl')
  max_rounds: int (default 3)
  batch_size: int (default 10)
  drop_edge_fraction: float (default 0.0, for E4 ablation)
  seed: int (default 0, for E4 ablation)
  arms: list[str] (default ['SELF_DEBUG', 'SELF_DEBUG_GRAPH'])
  limit: int (default 0)
"""
import hashlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(WORKSPACES[0])
sys.path.insert(0, str(ROOT / "src" / "harness"))
sys.path.insert(0, str(ROOT / "src" / "e1"))

from extract import extract_latex
from error_guidance import GraphKnowledge
from run_loop import build_round_prompt, compile_latex, load_items

ITEMS_PATH = ROOT / args.get("items", "data/e3_multihop_faults.jsonl")
OUT_PATH = ROOT / args.get("out", "runs/e3/raw_hydrogen.jsonl")
MAX_ROUNDS = int(args.get("max_rounds", 3))
BATCH_SIZE = int(args.get("batch_size", 10))
DROP_FRAC = float(args.get("drop_edge_fraction", 0.0))
SEED = int(args.get("seed", 0))
ARMS = list(args.get("arms", ["SELF_DEBUG", "SELF_DEBUG_GRAPH"]))
LIMIT = int(args.get("limit", 0))
PDFLATEX = r"D:\texlive\2023\bin\windows\pdflatex.exe"

items = load_items(ITEMS_PATH)
if LIMIT > 0:
    items = items[:LIMIT]

OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
existing = {}
if OUT_PATH.exists():
    for ln in open(OUT_PATH, encoding="utf-8"):
        try:
            d = json.loads(ln)
            if d.get("ok"):
                existing[(d["task_id"], d["arm"], int(d["round"]))] = d
        except Exception:
            pass

gk = GraphKnowledge(drop_edge_fraction=DROP_FRAC, seed=SEED)
MODEL_LABEL = f"gemini-4-hydrogen-inherit" + (f"-drop{DROP_FRAC}-s{SEED}" if DROP_FRAC > 0 else "")

STANDALONE_PREFIX = (
    "CRITICAL INSTRUCTIONS: Do NOT call any tools other than `finish`. "
    "Do NOT read files, edit files, or run commands. "
    "Keep reasoning minimal (lowest thinking effort) and immediately return your final answer via `finish`.\n\n"
)


async def run_one_item(it):
    task_id = it["key"]
    task_text = it.get("task_prompt") or it.get("task") or ""
    init_code = it.get("broken_code") or it.get("code") or ""
    init_err = it.get("err") or ""
    init_log = it.get("log") or ""
    new_rows = []

    for arm in ARMS:
        cur_code, cur_err, cur_log = init_code, init_err, init_log
        for rnd in range(1, MAX_ROUNDS + 1):
            prev = existing.get((task_id, arm, rnd))
            if prev:
                cur_code = prev["extracted_code"]
                cur_err = prev.get("compile_err", "")
                cur_log = prev.get("compile_log", "")
                if prev.get("compile_ok"):
                    break
                continue

            raw_prompt = build_round_prompt(task_text, cur_code, cur_err, cur_log, arm, gk, rnd)
            p_hash = hashlib.sha256(raw_prompt.encode("utf-8")).hexdigest()
            try:
                text = await agent(
                    prompt=STANDALONE_PREFIX + raw_prompt,
                    schema={"type": "string"},
                    role=f"{arm} r{rnd} {task_id[-8:]}",
                    type_name="self",
                    workspace="inherit",
                    model="inherit",
                )
            except Exception as e:
                new_rows.append(
                    dict(
                        task_id=task_id,
                        arm=arm,
                        round=rnd,
                        ok=False,
                        model=MODEL_LABEL,
                        error=str(e)[:250],
                        prompt_sha256=p_hash,
                        ts=time.strftime("%Y-%m-%dT%H:%M:%S"),
                    )
                )
                break

            cand_code = extract_latex(text or "")
            c_ok, c_err, c_log = compile_latex(PDFLATEX, cand_code)
            row = dict(
                task_id=task_id,
                arm=arm,
                round=rnd,
                ok=True,
                model=MODEL_LABEL,
                finish="stop",
                usage={},
                tokens_completion=0,
                tokens_total=0,
                compile_ok=c_ok,
                compile_err=c_err,
                compile_log=c_log,
                extracted_code=cand_code,
                text=text or "",
                prompt_sha256=p_hash,
                ts=time.strftime("%Y-%m-%dT%H:%M:%S"),
            )
            new_rows.append(row)
            if c_ok:
                break
            cur_code, cur_err, cur_log = cand_code, c_err, c_log
    return new_rows


log(f"Starting loop: items={len(items)} out={OUT_PATH.name} arms={ARMS} drop={DROP_FRAC}")
total_written = 0
for i in range(0, len(items), BATCH_SIZE):
    batch = items[i : i + BATCH_SIZE]
    res_lists = await parallel(batch, run_one_item)
    with open(OUT_PATH, "a", encoding="utf-8") as fh:
        for rows in res_lists:
            for r in rows:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
                total_written += 1
    log(f"Batch {i // BATCH_SIZE + 1}: items={min(i + BATCH_SIZE, len(items))}/{len(items)} rows_written={total_written}")

print(f"DONE rows_written={total_written} out={OUT_PATH}")
