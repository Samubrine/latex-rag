#!/usr/bin/env python3
"""Calibration: re-score pilot 2 with a local pdflatex. Expect B1 47, RULES 51, CARD 52 of 55; REPAIR 6 of 8; B1 then repair 53.
usage: python src/pilot3/calibrate_pilot2.py <project folder> <path to TL2023 pdflatex.exe>"""
import json,re,subprocess,tempfile,collections,sys
import os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'harness'))
from extract import extract_latex
from scipy.stats import beta,binomtest
B=(sys.argv[1].rstrip('/\\')+'/') if len(sys.argv)>1 else './'; PDFLATEX=sys.argv[2] if len(sys.argv)>2 else 'pdflatex'
def cp(k,n):
    lo=0 if k==0 else beta.ppf(.025,k,n-k+1); hi=1 if k==n else beta.ppf(.975,k+1,n-k); return round(lo,3),round(hi,3)
def comp(code):
    d=tempfile.mkdtemp(); open(d+'/t.tex','w',encoding='utf-8').write(code)
    try: r=subprocess.run([PDFLATEX,'-interaction=nonstopmode','-halt-on-error','-no-shell-escape','t.tex'],cwd=d,capture_output=True,text=True,timeout=90,errors='replace')
    except subprocess.TimeoutExpired: return False,'timeout'
    e=re.search(r'^! (.*)$',r.stdout,re.M); return r.returncode==0,(e.group(1)[:90] if e else '')
def last(f):
    L={}
    for l in open(f,encoding='utf-8'):
        d=json.loads(l)
        if d.get('ok') and d.get('finish')!='length': L[(d['task_id'],d['arm'])]=d
        elif d.get('ok') and (d['task_id'],d['arm']) not in L: L[(d['task_id'],d['arm'])]=d
    return L
R=last(B+'runs/pilot2/raw.jsonl'); RP=last(B+'runs/pilot2/repair_raw.jsonl')
rows={}
for (t,a),d in list(R.items())+list(RP.items()):
    ok,err=comp(extract_latex(d['text'])); rows[(t,a)]=dict(task=t,arm=a,compile=ok,error=err,finish=d.get('finish'),tokens=(d.get('usage') or {}).get('total_tokens'))
json.dump([v for v in rows.values()],open(B+'runs/pilot2/scored_calibration.json','w'),indent=1)
tasks=sorted({t for t,a in R}); n=len(tasks)
print('tasks',n)
for a in ['B1','RULES','CARD']:
    k=sum(rows[(t,a)]['compile'] for t in tasks if (t,a) in rows); m=sum(1 for t in tasks if (t,a) in rows)
    print(a,k,'/',m,cp(k,m), 'tokens',sum((rows[(t,a)]['tokens'] or 0) for t in tasks if (t,a) in rows))
rep=[r for r in rows.values() if r['arm']=='REPAIR']; print('REPAIR',sum(r['compile'] for r in rep),'/',len(rep),[ (r['task'],r['compile'],r['error'][:40]) for r in rep])
# B1+repair combined: B1 compile or repair compile
b1r=sum(1 for t in tasks if rows[(t,'B1')]['compile'] or rows.get((t,'REPAIR'),{}).get('compile'))
print('B1 then 1 repair round (where run):',b1r,'/',n)
# older models on same tasks
old=collections.defaultdict(dict)
for l in open(B+'data/texpert/compiled_texpert.jsonl',encoding='utf-8'):
    d=json.loads(l); k=d['key'].split('|')
    if k[0]=='model_output': old[k[3]][k[1]]=d['status']=='ok'
ids=[t.split('_')[1] for t in tasks]
per=collections.Counter(); tot=0
for i in ids:
    for m,v in old[i].items(): per[m]+=v
models=sorted({m for i in ids for m in old[i]})
for m in models: print(f'  {m:22} {per[m]}/{n}')
allold=sum(per.values()); print('older models pooled',allold,'/',n*len(models), round(allold/(n*len(models)),3))
for a in ['B1','RULES','CARD']:
    pass
# paired
def pair(a,b):
    ao=sum(1 for t in tasks if rows[(t,a)]['compile'] and not rows[(t,b)]['compile']); bo=sum(1 for t in tasks if rows[(t,b)]['compile'] and not rows[(t,a)]['compile'])
    return ao,bo,round(binomtest(bo,ao+bo,.5).pvalue,3) if ao+bo else 1
for a,b in [('B1','RULES'),('RULES','CARD'),('B1','CARD')]: print(a,b,pair(a,b))
print(collections.Counter((r['arm'],r['error'][:50]) for r in rows.values() if not r['compile']).most_common(15))
