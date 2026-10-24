#!/usr/bin/env python3
"""Run frozen pilot prompts against an OpenAI-compatible chat API (DeepSeek). Stdlib only.
Key is read ONLY from env var DEEPSEEK_API_KEY (never written to disk or logs).
Usage:  python src/pilot/run_pilot.py --list-models
        python src/pilot/run_pilot.py --model <MODEL_ID> [--limit 3]
Resumable: re-running skips finished (task_id, arm). Output: runs/pilot1/raw.jsonl (append-only)."""
import argparse,json,os,sys,time,hashlib,urllib.request,urllib.error
from concurrent.futures import ThreadPoolExecutor
ap=argparse.ArgumentParser()
ap.add_argument("--prompts",default="runs/pilot1/prompts.jsonl"); ap.add_argument("--out",default="runs/pilot1/raw.jsonl")
ap.add_argument("--model"); ap.add_argument("--base",default=os.environ.get("DEEPSEEK_BASE_URL","https://api.deepseek.com"))
ap.add_argument("--env-file",help="optional KEY=VALUE file OUTSIDE the project folder"); ap.add_argument("--max-tokens",type=int,default=16000); ap.add_argument("--limit",type=int,default=0); ap.add_argument("--threads",type=int,default=4); ap.add_argument("--list-models",action="store_true")
a=ap.parse_args()
if a.env_file and os.path.exists(a.env_file):
    for ln in open(a.env_file,encoding="utf-8"):
        if "=" in ln and not ln.lstrip().startswith("#"):
            k,v=ln.strip().split("=",1); os.environ.setdefault(k.strip(),v.strip().strip('"').strip("'"))
key=os.environ.get("DEEPSEEK_API_KEY")
if not key: sys.exit("Set DEEPSEEK_API_KEY first (PowerShell:  $env:DEEPSEEK_API_KEY = Read-Host 'key')")
def call(path,body=None):
    req=urllib.request.Request(a.base.rstrip("/")+path,data=None if body is None else json.dumps(body).encode(),
        headers={"Authorization":"Bearer "+key,"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=180) as r: return json.loads(r.read().decode())
if a.list_models:
    print(json.dumps([m.get("id") for m in call("/models").get("data",[])],indent=1)); sys.exit()
if not a.model: sys.exit("--model required (use --list-models)")
P=[json.loads(l) for l in open(a.prompts)]
done=set()
if os.path.exists(a.out):
    for l in open(a.out):
        try: d=json.loads(l); done.add((d["task_id"],d["arm"])) if (d.get("ok") and d.get("finish")!="length") else None
        except Exception: pass
todo=[p for p in P if (p["task_id"],p["arm"]) not in done]
if a.limit: todo=todo[:a.limit]
print(f"{len(P)} total, {len(done)} done, running {len(todo)} with model {a.model}",flush=True)
def one(p):
    body={"model":a.model,"messages":[{"role":"user","content":p["prompt"]}],"temperature":0,"max_tokens":a.max_tokens,"stream":False}
    err=""
    for k in range(3):
        try:
            r=call("/chat/completions",body)
            m=r["choices"][0]["message"]
            return dict(task_id=p["task_id"],arm=p["arm"],ok=True,model=a.model,text=m.get("content") or "",usage=r.get("usage"),
                        finish=r["choices"][0].get("finish_reason"),prompt_sha256=hashlib.sha256(p["prompt"].encode()).hexdigest(),ts=time.strftime("%Y-%m-%dT%H:%M:%S"))
        except urllib.error.HTTPError as e:
            err=f"HTTP {e.code}: {e.read().decode()[:200]}"
            if e.code in(401,403,404): break
        except Exception as e: err=str(e)[:200]
        time.sleep(3*(k+1))
    return dict(task_id=p["task_id"],arm=p["arm"],ok=False,error=err,model=a.model)
os.makedirs(os.path.dirname(a.out),exist_ok=True)
n=0
with open(a.out,"a",encoding="utf-8") as f, ThreadPoolExecutor(a.threads) as ex:
    for r in ex.map(one,todo):
        f.write(json.dumps(r,ensure_ascii=False)+"\n"); f.flush(); n+=1
        if not r["ok"]: print("FAIL",r["task_id"],r["arm"],r["error"],flush=True)
        elif n%10==0: print(n,"/",len(todo),flush=True)
print("DONE")
