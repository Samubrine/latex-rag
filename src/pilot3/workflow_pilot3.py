"""Run Pilot 3 prompts via Antigravity run_workflow (Gemini 4 Hydrogen, model='inherit').

Args:
  limit: int (0 = all remaining)
  batch_size: int (default 10)
  out: str (default 'runs/pilot3/raw_hydrogen.jsonl')
"""
import hashlib
import json
import os
import time
from pathlib import Path

ROOT = Path(WORKSPACES[0])
PROMPTS_PATH = ROOT / "runs" / "pilot3" / "prompts.jsonl"
OUT_PATH = ROOT / args.get("out", "runs/pilot3/raw_hydrogen.jsonl")
LIMIT = int(args.get("limit", 0))
BATCH_SIZE = int(args.get("batch_size", 10))

prompts = [json.loads(l) for l in open(PROMPTS_PATH, encoding="utf-8") if l.strip()]
done = set()
if OUT_PATH.exists():
    for l in open(OUT_PATH, encoding="utf-8"):
        try:
            d = json.loads(l)
            if d.get("ok"):
                done.add((d["task_id"], d["arm"]))
        except Exception:
            pass

todo = [p for p in prompts if (p["task_id"], p["arm"]) not in done]
if LIMIT > 0:
    todo = todo[:LIMIT]

log(f"Pilot 3 Hydrogen: {len(prompts)} total, {len(done)} done, running {len(todo)}")

STANDALONE_PREFIX = (
    "CRITICAL INSTRUCTIONS: Do NOT call any tools other than `finish`. "
    "Do NOT read files, edit files, or run commands. "
    "Keep reasoning minimal (lowest thinking effort) and immediately return your final answer via `finish`.\n\n"
)


async def run_one(p):
    prompt_text = STANDALONE_PREFIX + p["prompt"]
    p_sha = hashlib.sha256(p["prompt"].encode("utf-8")).hexdigest()
    try:
        res = await agent(
            prompt=prompt_text,
            schema={"type": "string"},
            role=f"{p['arm']} {p['task_id'][-8:]}",
            type_name="self",
            workspace="inherit",
            model="inherit",
        )
        return dict(
            task_id=p["task_id"],
            arm=p["arm"],
            ok=True,
            model="gemini-4-hydrogen-inherit",
            text=res or "",
            usage={},
            finish="stop",
            prompt_sha256=p_sha,
            ts=time.strftime("%Y-%m-%dT%H:%M:%S"),
        )
    except Exception as e:
        return dict(
            task_id=p["task_id"],
            arm=p["arm"],
            ok=False,
            model="gemini-4-hydrogen-inherit",
            error=str(e)[:250],
            prompt_sha256=p_sha,
            ts=time.strftime("%Y-%m-%dT%H:%M:%S"),
        )


OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
ok_cnt = 0
fail_cnt = 0
for i in range(0, len(todo), BATCH_SIZE):
    batch = todo[i : i + BATCH_SIZE]
    results = await parallel(batch, run_one)
    with open(OUT_PATH, "a", encoding="utf-8") as fh:
        for r in results:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
            if r["ok"]:
                ok_cnt += 1
            else:
                fail_cnt += 1
    log(f"Batch {i // BATCH_SIZE + 1}: done={min(i + BATCH_SIZE, len(todo))}/{len(todo)} ok={ok_cnt} fail={fail_cnt}")

print(f"FINISHED ok={ok_cnt} fail={fail_cnt} out={OUT_PATH}")
