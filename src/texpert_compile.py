import json, os, re, subprocess, tempfile, shutil, sys, hashlib
from concurrent.futures import ThreadPoolExecutor
R=json.load(open("texpert_rows.json"))
OUT="compiled.jsonl"; W="w"; os.makedirs(W,exist_ok=True)
done=set()
if os.path.exists(OUT):
    done={json.loads(l)["key"] for l in open(OUT)}
def key(r): return f'{r["kind"]}|{r["model"]}|{r["cls"]}|{r["id"]}'
def run(r):
    k=key(r)
    if r["code"] is None:
        return dict(key=k,status="no_code",error="",envmissing=False)
    d=tempfile.mkdtemp(dir=W)
    open(d+"/t.tex","w").write(r["code"])
    try:
        p=subprocess.run(["pdflatex","-interaction=nonstopmode","-halt-on-error","-no-shell-escape","t.tex"],cwd=d,capture_output=True,text=True,timeout=60,errors="replace")
        out=p.stdout; st="ok" if p.returncode==0 else "error"
    except subprocess.TimeoutExpired:
        out="";st="timeout"
    m=re.search(r"^! (.*)$",out,re.M); err=m.group(1)[:200] if m else ""
    env=bool(re.search(r"File `[^']+' not found|Unknown graphics extension|I can't find file",out))
    has_doc="\\begin{document}" in r["code"]
    shutil.rmtree(d,ignore_errors=True)
    return dict(key=k,status=st,error=err,envmissing=env,has_document=has_doc)
todo=[r for r in R if key(r) not in done]
print(len(todo),flush=True)
with open(OUT,"a") as f, ThreadPoolExecutor(2) as ex:
    for i,rec in enumerate(ex.map(run,todo),1):
        f.write(json.dumps(rec)+"\n"); f.flush()
        if i%500==0: print(i,flush=True)
print("FINISHED",flush=True)
