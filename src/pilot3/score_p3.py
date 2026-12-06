#!/usr/bin/env python3
"""Score pilot 3 (notes/pilot3-plan.md). usage: python src/pilot3/score_p3.py runs/pilot3/raw.jsonl [runs/pilot3/items.json] [path-to-pdflatex]
Primary oracle = pdflatex TeX Live 2023 (Claude side). A local TeX Live 2026 run is a ROBUSTNESS check only: report it separately."""
import json,re,subprocess,tempfile,difflib,collections,sys,shutil
import os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'harness')); from extract import extract_latex
from scipy.stats import binomtest
from concurrent.futures import ThreadPoolExecutor
raw=sys.argv[1]; ITEMS=sys.argv[2] if len(sys.argv)>2 else 'runs/pilot3/items.json'; PDFLATEX=sys.argv[3] if len(sys.argv)>3 else 'pdflatex'
items={m['key']:m for m in json.load(open(ITEMS,encoding='utf-8'))}
L={}
for l in open(raw,encoding='utf-8'):
    d=json.loads(l)
    if d.get('ok'):
        k=(d['task_id'],d['arm'])
        if k not in L or L[k].get('finish')=='length': L[k]=d
def body(c):
    m=re.search(r'\\begin\{document\}(.*?)\\end\{document\}',c,re.S); return (m.group(1) if m else c).strip()
def score(kv):
    (t,a),d=kv; code=extract_latex(d['text']); dd=tempfile.mkdtemp(); open(dd+'/t.tex','w',encoding='utf-8').write(code)
    try: r=subprocess.run([PDFLATEX,'-interaction=nonstopmode','-halt-on-error','-no-shell-escape','t.tex'],cwd=dd,capture_output=True,text=True,timeout=90,errors='replace'); ok=r.returncode==0; out=r.stdout
    except subprocess.TimeoutExpired: ok=False; out=''
    shutil.rmtree(dd,ignore_errors=True)
    e=re.search(r'^! (.*)$',out,re.M)
    pres=difflib.SequenceMatcher(None,body(items[t]['code']),body(code)).ratio()
    return dict(task=t,arm=a,compile=ok,error=(e.group(1)[:80] if e else ''),pres=pres,tokens=(d.get('usage') or {}).get('total_tokens') or 0,finish=d.get('finish'),inf=items[t]['informative'])
with ThreadPoolExecutor(8) as ex: R=list(ex.map(score,L.items()))
json.dump(R,open(os.path.join(os.path.dirname(raw),'scored.json'),'w'),indent=1)
X={(r['task'],r['arm']):r for r in R}
arms=['R0_PLAIN','R1_ERR','R2_ERR_GRAPH']
for name,sel in [('graph-informative',lambda m:m['informative']),('other',lambda m:not m['informative']),('all',lambda m:True)]:
    ks=[k for k,m in items.items() if sel(m)]
    print(f'## {name} n={len(ks)}')
    for a in arms:
        rr=[X[(k,a)] for k in ks if (k,a) in X]; c=sum(r['compile'] for r in rr)
        pr=sorted(r['pres'] for r in rr if r['compile']); med=pr[len(pr)//2] if pr else None
        print(f'  {a:14} compile {c}/{len(rr)}  median preservation {med and round(med,3)}  gutted(<0.5) {sum(p<.5 for p in pr)}  tokens {sum(r["tokens"] for r in rr)}')
    for a,b in [('R1_ERR','R2_ERR_GRAPH'),('R0_PLAIN','R1_ERR')]:
        kk=[k for k in ks if (k,a) in X and (k,b) in X]
        ao=sum(X[(k,a)]['compile'] and not X[(k,b)]['compile'] for k in kk); bo=sum(X[(k,b)]['compile'] and not X[(k,a)]['compile'] for k in kk)
        print(f'  {a} only {ao} vs {b} only {bo}  exact p={round(binomtest(bo,ao+bo,.5).pvalue,4) if ao+bo else 1}')
print(collections.Counter((r['arm'],r['error'][:45]) for r in R if not r['compile']).most_common(12))
