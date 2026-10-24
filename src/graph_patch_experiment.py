import json,re,os,subprocess,tempfile,shutil,random,collections,sys
from concurrent.futures import ThreadPoolExecutor
B="/mnt/user-data/uploads/LaTeX RAG/"
random.seed(20261019)
G=[json.loads(l) for l in open(B+"data/graph_candidates_v2.jsonl")]
P61=[p.strip() for p in open(B+"data/packages.txt") if p.strip()]
def has_sty(p):
    r=subprocess.run(["kpsewhich",p+".sty"],capture_output=True,text=True); return bool(r.stdout.strip())
avail={}
def av(p):
    if p not in avail: avail[p]=has_sty(p)
    return avail[p]
cand=collections.defaultdict(list)
for e in G:
    if e["type"]=="EDGE" and e["edge_type"]=="REQUIRES_PKG" and e["condition"] is None:
        cand[e["src"]].append(e["dst"])
for k,v in cand.items():
    v=sorted(set(v),key=lambda p:(p not in P61,p)); cand[k]=[p for p in v if av(p)]
R=json.load(open("texpert_rows.json")); C={json.loads(l)["key"]:json.loads(l) for l in open("compiled.jsonl")}
k=lambda r:f'{r["kind"]}|{r["model"]}|{r["cls"]}|{r["id"]}'
valid={r["id"] for r in R if r["kind"]=="reference" and C[k(r)]["status"]=="ok"}
fails=[r for r in R if r["kind"]=="model_output" and r["id"] in valid and C[k(r)]["status"]!="ok" and r["code"]]
def comp(code):
    d=tempfile.mkdtemp(dir="w"); open(d+"/t.tex","w").write(code)
    try:
        p=subprocess.run(["pdflatex","-interaction=nonstopmode","-halt-on-error","-no-shell-escape","t.tex"],cwd=d,capture_output=True,text=True,timeout=60,errors="replace"); out=p.stdout; ok=p.returncode==0
    except subprocess.TimeoutExpired: out="";ok=False
    shutil.rmtree(d,ignore_errors=True); return ok,out
def first_err(out):
    m=re.search(r"^! (.*)$",out,re.M)
    if not m: return None,None
    msg=m.group(1).strip()
    if msg.startswith("Undefined control sequence"):
        l=re.search(r"^l\.\d+ (.*)$",out[m.end():],re.M)
        if l:
            t=re.search(r"(\\[A-Za-z@]+)\s*$",l.group(1))
            if t: return "undef_cs",t.group(1)
        return "undef_cs",None
    e=re.search(r"Environment (\S+) undefined",msg)
    if e: return "undef_env",e.group(1)
    if re.search(r"Missing \\begin\{document\}",msg): return "no_document",None
    if "not found" in msg: return "file_not_found",None
    return "other",msg[:60]
def add_pkg(code,p):
    if re.search(r"\\usepackage(\[[^\]]*\])?\{[^}]*\b"+re.escape(p)+r"\b[^}]*\}",code): return code
    m=re.search(r"\\documentclass(\[[^\]]*\])?\{[^}]*\}",code)
    if not m: return code
    return code[:m.end()]+"\n\\usepackage{"+p+"}"+code[m.end():]
def run(r):
    code=r["code"]; rec={"key":k(r),"cls":r["cls"],"model":r["model"]}
    ok,out=comp(code); kind,name=first_err(out); rec["first_kind"]=kind; rec["first_name"]=name
    rec["in_graph"]=bool(name and cand.get(name)); rec["cands"]=len(cand.get(name,[])) if name else 0
    patched=code; applied=[]
    for _ in range(6):
        if ok: break
        kind,name=first_err(out)
        if kind not in("undef_cs","undef_env") or not name: break
        c=[p for p in cand.get(name,[])]
        if not c: break
        np=add_pkg(patched,c[0])
        if np==patched: break
        patched=np; applied.append((name,c[0])); ok,out=comp(patched)
    rec["graph_applied"]=applied; rec["graph_fixed"]=bool(applied) and ok
    if applied:
        c2=add_pkg(code,"") if False else code
        rnd=random.Random(int(__import__("hashlib").sha256(k(r).encode()).hexdigest()[:8],16)); ctrl=code
        for _ in applied:
            ctrl=add_pkg(ctrl,rnd.choice(P61))
        rec["control_fixed"]=comp(ctrl)[0]
    return rec
os.makedirs("w",exist_ok=True)
print("failing outputs:",len(fails),flush=True)
with open("patch_results.jsonl","w") as f, ThreadPoolExecutor(2) as ex:
    for i,rec in enumerate(ex.map(run,fails),1):
        f.write(json.dumps(rec)+"\n"); f.flush()
        if i%100==0: print(i,flush=True)
print("FINISHED",flush=True)
