"""Score TeXpert-protocol task success from judge output.
1) Judge validity: agreement with TeXpert's published labels on the calibration set (Cohen's kappa, accuracy).
2) Task success per experiment/model/arm with Clopper-Pearson 95% CI.
3) Strict success = task success AND compiles under pdflatex TL2023 (compile flags from the existing cloud scoring).
4) Paired comparisons vs the graph arm: exact McNemar + paired bootstrap 95% CI of the difference.
Usage: python score_task_success.py <judge_inputs.jsonl> <judge_gpt4o.jsonl> [compile_flags.json] > report"""
import json,sys,random,collections
from math import comb
from scipy.stats import beta
def cp(k,n,a=.05): return (0 if k==0 else beta.ppf(a/2,k,n-k+1), 1 if k==n else beta.ppf(1-a/2,k+1,n-k))
def mcnemar(b,c):
    n=b+c; return 1.0 if n==0 else min(1,2*sum(comb(n,i) for i in range(min(b,c)+1))/2**n)
def kappa(y,p):
    n=len(y);po=sum(a==b for a,b in zip(y,p))/n;py=sum(y)/n;pp=sum(p)/n;pe=py*pp+(1-py)*(1-pp);return (po-pe)/(1-pe) if pe<1 else 1,po
def boot(a,b,B=10000,seed=1):
    r=random.Random(seed);n=len(a);d=[]
    for _ in range(B):
        idx=[r.randrange(n) for _ in range(n)];d.append(sum(a[i]-b[i] for i in idx)/n)
    d.sort();return d[int(.025*B)],d[int(.975*B)]
Q={json.loads(l)['qid']:json.loads(l) for l in open(sys.argv[1],encoding='utf-8')}
J={}
for l in open(sys.argv[2],encoding='utf-8'):
    d=json.loads(l)
    if d.get('success') is not None: J[d['qid']]=d['success']
comp=json.load(open(sys.argv[3])) if len(sys.argv)>3 else {}
print(f'judged {len(J)}/{len(Q)}; parse failures {sum(1 for l in open(sys.argv[2]) if json.loads(l).get("success") is None)}\n')
cal=[q for q in Q.values() if q['experiment']=='calibration' and q['qid'] in J]
if cal:
    print('== Judge validity vs TeXpert published labels')
    for name,sub in [('all',cal),('excl. GPT-4o/4o-mini outputs (TeXpert judged those with DeepSeek V3)',[q for q in cal if q['gen_model'] not in('GPT-4o','GPT-4o-mini')]),
                     ('pilot-3 inputs only',[q for q in cal if '|P3_' in q['qid']])]+[(c,[q for q in cal if q['cls']==c]) for c in ['Simple','Average','Hard']]:
        if not sub: continue
        y=[q['texpert_label']=='Success' for q in sub];p=[J[q['qid']] for q in sub];k,a=kappa(y,p)
        print(f'  {name:70s} n={len(sub):4d} kappa={k:.3f} acc={a:.3f} texpert_rate={sum(y)/len(y):.3f} ours={sum(p)/len(p):.3f}')
print('\n== Task success by arm (TeXpert protocol; strict = also compiles, TL2023)')
groups=collections.defaultdict(dict)
for q in Q.values():
    if q['experiment']=='calibration' or q['qid'] not in J: continue
    task=q['qid'].split('|')[-1]; groups[(q['experiment'],q['gen_model'])].setdefault(q['arm'],{})[task]=(J[q['qid']],comp.get(q['qid']))
for (exp,m),arms in sorted(groups.items()):
    print(f'-- {exp} / {m}')
    for a,v in sorted(arms.items()):
        k=sum(s for s,_ in v.values());n=len(v);lo,hi=cp(k,n)
        st=[s and c for s,c in v.values() if c is not None]
        sts=f' strict={sum(st)/len(st):.1%}' if st else ''
        print(f'   {a:18s} n={n:4d} task_success={k/n:.1%} [{lo:.1%},{hi:.1%}]{sts}')
    g=[a for a in arms if 'GRAPH' in a]
    for ga in g:
        for ba in [a for a in arms if a!=ga and not a.startswith('E4')]:
            common=sorted(set(arms[ga])&set(arms[ba]))
            x=[int(arms[ga][t][0]) for t in common];y=[int(arms[ba][t][0]) for t in common]
            b=sum(1 for i,j in zip(x,y) if i>j);c=sum(1 for i,j in zip(x,y) if i<j)
            lo,hi=boot(x,y)
            print(f'   {ga} vs {ba}: n={len(common)} diff={(sum(x)-sum(y))/len(common)*100:+.1f} pp [{lo*100:+.1f},{hi*100:+.1f}] discordant {b}:{c} McNemar p={mcnemar(b,c):.4f}')
