"""Build the judge queue for TeXpert-protocol task success. Only original public TeXpert tasks.
Pilot 2 (modified 'hard' task versions) and E3 (constructed faults) are excluded: modified tasks may go only to zero-retention models."""
import json,re,random,collections,glob
U="/mnt/user-data/uploads/LaTeX RAG/"
tasks={json.loads(l)['id']:json.loads(l) for c in ['simple','average','hard'] for l in open(U+f'data/texpert/extracted/texpert_tasks_{c}.jsonl')}
def L(f): return [json.loads(l) for l in open(U+f)]
def extract(text):
    m=re.search(r'```latex(.*?)```',text or '',re.S)
    if m: return '```latex'+m.group(1)+'```'
    m=re.search(r'```(?:tex)?\s*\n(.*?)```',text or '',re.S)
    if m: return '```latex\n'+m.group(1).strip()+'\n```'
    t=(text or '').strip()
    return '```latex\n'+t+'\n```' if '\\' in t else ''
def tid(k):
    p=k.split('_'); return p[-1],p[-2]
Q=[];seen=set()
def add(qid,exp,model,arm,task,cls,code,extra=None):
    if qid in seen: return
    seen.add(qid); t=tasks[task]
    Q.append(dict(qid=qid,experiment=exp,gen_model=model,arm=arm,task=task,cls=cls,instruction=t['instruction'],reference=t['verified_latex_code'] if cls=='Hard' else None,code=code,**(extra or {})))
# pilot 3
for f,m in [('runs/pilot3/raw_qwen25_14b.jsonl','qwen2.5:14b'),('runs/pilot3/raw_hydrogen.jsonl','gemini-4-hydrogen')]:
    last={}
    for d in L(f):
        if d.get('ok') and d.get('text'): last[(d['task_id'],d['arm'])]=d
    for (k,a),d in last.items():
        i,c=tid(k); add(f'P3|{m}|{a}|{k}','pilot3',m,a,i,c,extract(d['text']))
# E1 qwen: final round per task/arm
last={}
for d in L('runs/e2/raw_qwen25_14b_e1.jsonl'):
    key=(d['task_id'],d['arm'])
    if d.get('text') and (key not in last or d['round']>last[key]['round']): last[key]=d
for (k,a),d in last.items():
    i,c=tid(k); add(f'E1|qwen2.5:14b|{a}|{k}','e1','qwen2.5:14b',a,i,c,extract(d['text']),{'round':d['round']})
# E4 changed prompts
for d in L('runs/e4/raw_qwen25_14b_changed.jsonl'):
    if d.get('text'):
        i,c=tid(d['task_id']); add(f"E4|qwen2.5:14b|{d['arm']}|{d['task_id']}",'e4','qwen2.5:14b',d['arm'],i,c,extract(d['text']))
# calibration: the 200 pilot-3 inputs (published outputs) + stratified published sample with both labels
pub={}
for f in glob.glob(U+'data/texpert/extracted/texpert_results_*.jsonl'):
    for l in open(f):
        r=json.loads(l); pub[(r['model'],r['class'],r['id'])]=r
items=json.load(open('/home/claude/proj/p3/p3_items.json'))
for it in items:
    r=pub.get((it['model'],it['cls'],it['id']))
    if r: add(f"CAL|{it['model']}|published|P3_{it['model']}_{it['cls']}_{it['id']}",'calibration',it['model'],'published',it['id'],it['cls'],r['llm_latex_code_raw'] and extract(r['llm_latex_code_raw']) or extract(r['llm_latex_code']),{'texpert_label':r['result']})
rng=random.Random(11); strata=collections.defaultdict(list)
for (m,c,i),r in pub.items():
    if m in ('GPT-4o','GPT-4o-mini'): continue   # TeXpert judged these with DeepSeek V3, not GPT-4o
    strata[(c,r['result'])].append(r)
want={('Simple','Success'):40,('Simple','Fail'):30,('Average','Success'):35,('Average','Fail'):30,('Hard','Success'):15,('Hard','Fail'):20}
for s,n in want.items():
    for r in rng.sample(strata[s],min(n,len(strata[s]))):
        add(f"CAL|{r['model']}|published|S_{r['model']}_{r['class']}_{r['id']}",'calibration',r['model'],'published',r['id'],r['class'],extract(r['llm_latex_code_raw'] or r['llm_latex_code']),{'texpert_label':r['result']})
# Tag each item with the test-set verification verdicts (Adi, 2026-12-11; data/texpert/reference_verdicts_v1.csv,
# notes/test-set-verification/setC_verdicts_informative.json). The judge prompt itself is unchanged (TeXpert protocol).
import csv,os
R=os.environ.get('TS_PROJECT',U)
ver={r['texpert_id']:r for r in csv.DictReader(open(R+'data/texpert/reference_verdicts_v1.csv',encoding='utf-8'))}
facts=json.load(open(R+'notes/test-set-verification/setC_verdicts_informative.json',encoding='utf-8'))
for q in Q:
    v=ver.get(q['task']); q['ref_verdict']=v['verdict'] if v else 'not verified'; q['ref_category']=(v['category'] if v else '') or ''; q['ref_reason']=v['reason'] if v else ''
    key=q['qid'].split('|')[-1]
    if key.startswith('P3_') and q['experiment'] in ('pilot3','e4'): q['facts_verdict']=facts.get(key)
with open('judge_inputs.jsonl','w') as f:
    for q in Q: f.write(json.dumps(q,ensure_ascii=False)+'\n')
print(len(Q),collections.Counter((q['experiment'],q['gen_model'],q['arm']) for q in Q))
print('empty code',sum(not q['code'] for q in Q))
cal=[q for q in Q if q['experiment']=='calibration'];print('cal labels',collections.Counter(q['texpert_label'] for q in cal))
# token estimate (chars/4) incl. system prompt ~600 tokens
est=sum(600+(len(q['instruction'])+len(q['code'])+len(q['reference'] or ''))/4 for q in Q)
print('est input tokens',int(est),'+ output ~',len(Q)*80)
