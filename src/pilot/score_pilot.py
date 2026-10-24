#!/usr/bin/env python3
"""Score pilot raw outputs: compile (pdflatex TL2023), checks (modified tasks), stats. usage: score_pilot.py raw.jsonl prompts.jsonl outdir"""
import json,re,subprocess,tempfile,sys,os,collections,itertools
from scipy.stats import beta, binomtest
raw,prompts,out=sys.argv[1:4]; os.makedirs(out,exist_ok=True)
P={(p["task_id"],p["arm"]):p for p in map(json.loads,open(prompts))}
def extract(t):
    m=re.findall(r"```(?:latex|tex)?[ \t]*(.*?)```",t,re.S|re.I)
    if m: return max(m,key=len).strip()
    t=re.sub(r"^```(?:latex|tex)?[ \t]*","",t.strip(),flags=re.I); return t.strip()
def cp(k,n,a=0.05):
    if n==0: return (None,None)
    lo=0 if k==0 else beta.ppf(a/2,k,n-k+1); hi=1 if k==n else beta.ppf(1-a/2,k+1,n-k); return (round(lo,3),round(hi,3))
def chk(code,c):
    if c["type"]=="contains_env": return "\\begin{%s}"%c["name"] in code
    if c["type"]=="contains_cmd": return c["name"] in code
    return c["text"] in code
def comp(code):
    d=tempfile.mkdtemp(); open(d+"/t.tex","w").write(code)
    try:
        r=subprocess.run(["pdflatex","-interaction=nonstopmode","-halt-on-error","-no-shell-escape","t.tex"],cwd=d,capture_output=True,text=True,timeout=90,errors="replace")
    except subprocess.TimeoutExpired: return False,"timeout"
    e=re.search(r"^! (.*)$",r.stdout,re.M)
    return r.returncode==0,(e.group(1)[:100] if e else "")
rows=[]
LAST={}
for l in open(raw):
    d=json.loads(l)
    if d.get("ok"): LAST[(d["task_id"],d["arm"])]=d
for d in LAST.values():
    p=P[(d["task_id"],d["arm"])]; code=extract(d["text"])
    ok,err=comp(code)
    cs=[chk(code,c) for c in p["checks"]]
    rows.append(dict(task_id=d["task_id"],arm=d["arm"],version=p["version"],orig_id=p["orig_id"],compile=ok,error=err,
        csr=(sum(cs)/len(cs) if cs else None),all_checks=(all(cs) if cs else None),tokens=(d.get("usage") or {}).get("total_tokens"),finish=d.get("finish"),
        pass_both=(ok and all(cs)) if cs else None))
json.dump(rows,open(out+"/scored.json","w"),indent=1)
S={}
for arm in ["B1","RULES","CARD"]:
    for ver in ["original","modified"]:
        R=[r for r in rows if r["arm"]==arm and r["version"]==ver]
        k=sum(r["compile"] for r in R); n=len(R)
        s=dict(n=n,compile=k,compile_ci=cp(k,n))
        if ver=="modified":
            kb=sum(1 for r in R if r["pass_both"]); s.update(pass_both=kb,pass_both_ci=cp(kb,n),mean_csr=round(sum(r["csr"] for r in R)/max(n,1),3))
        S[f"{arm}/{ver}"]=s
# paired discordance (same task, two arms) on compile; exact sign test
def paired(a,b,ver,key="compile"):
    A={r["task_id"]:r for r in rows if r["arm"]==a and r["version"]==ver}; B={r["task_id"]:r for r in rows if r["arm"]==b and r["version"]==ver}
    ids=[i for i in A if i in B]
    b_only=sum(1 for i in ids if B[i][key] and not A[i][key]); a_only=sum(1 for i in ids if A[i][key] and not B[i][key])
    pv=binomtest(b_only,b_only+a_only,0.5).pvalue if b_only+a_only else 1.0
    return dict(n=len(ids),first_only=a_only,second_only=b_only,exact_p=round(pv,3))
PA={}
for ver in ["original","modified"]:
    for a,b in [("B1","RULES"),("RULES","CARD"),("B1","CARD")]:
        PA[f"{a} vs {b} / {ver} / compile"]=paired(a,b,ver)
for a,b in [("B1","RULES"),("RULES","CARD"),("B1","CARD")]:
    PA[f"{a} vs {b} / modified / pass_both"]=paired(a,b,"modified","pass_both")
errs=collections.Counter((r["arm"],r["error"][:60]) for r in rows if not r["compile"])
json.dump(dict(summary=S,paired=PA,errors=[[list(k),v] for k,v in errs.most_common(25)]),open(out+"/summary.json","w"),indent=1)
print(json.dumps(S,indent=1)); print(json.dumps(PA,indent=1)); print(errs.most_common(12))
