"""Write the Set B verification outcome and re-score existing results on the verified subset.
Inputs: notes/test-set-verification/setB_verdicts_all.json (245 verdicts from the sheet).
Outputs: data/texpert/reference_verdicts_v1.csv, data/texpert/verified_v1_ids.json,
         runs/verification/subset_rescore.json. No model calls, no recompiling.
usage: python3 src/datafix/build_verified_v1.py"""
import json, csv, os
from collections import defaultdict
from scipy.stats import binomtest
V = json.load(open('notes/test-set-verification/setB_verdicts_all.json', encoding='utf-8'))
cat = {r['texpert_id']: r['category'] for r in csv.DictReader(open('notes/test-set-verification/setB_problems.csv', encoding='utf-8'))}
os.makedirs('runs/verification', exist_ok=True)
with open('data/texpert/reference_verdicts_v1.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f); w.writerow(['texpert_id', 'class', 'verdict', 'category', 'reason'])
    for i in sorted(V, key=lambda i: ({'Simple': 0, 'Average': 1, 'Hard': 2}[V[i]['class']], i)):
        w.writerow([i, V[i]['class'], V[i]['verdict'], cat.get(i, ''), V[i]['reason']])
ok = sorted(i for i in V if V[i]['verdict'] == 'OK')
json.dump(ok, open('data/texpert/verified_v1_ids.json', 'w'), indent=0)
res = {}
# baseline: 2,205 published outputs of the nine older models on the 245 compiling tasks
c = defaultdict(lambda: [0, 0])
for l in open('data/texpert/compiled_texpert.jsonl', encoding='utf-8'):
    r = json.loads(l); p = r['key'].split('|')
    if p[0] != 'model_output' or p[3] not in V: continue
    for g in ('all', V[p[3]]['verdict']):
        c[g][1] += 1; c[g][0] += r['status'] == 'ok'
res['baseline_older_models'] = {g: {'compiled': a, 'n': n, 'rate': round(a / n, 4)} for g, (a, n) in c.items()}
# pilot 2: 55 hard tasks
c = defaultdict(lambda: [0, 0])
for x in json.load(open('runs/pilot2/scored_calibration.json')):
    g = V.get(x['task'].split('_')[-1], {}).get('verdict', '?'); c[(x['arm'], g)][1] += 1; c[(x['arm'], g)][0] += x['compile']
res['pilot2'] = {f'{a}|{g}': {'compiled': k, 'n': n} for (a, g), (k, n) in sorted(c.items())}
# pilot 3 (qwen2.5:14b), informative stratum split by the Set C verdict of each item's graph facts
C = json.load(open('notes/test-set-verification/setC_verdicts_informative.json', encoding='utf-8'))
S = {(x['task'], x['arm']): x['compile'] for x in json.load(open('runs/pilot3/scored_qwen25_14b_tl2023_local.json'))}
for g in ('OK', 'Problem'):
    ks = [k for k, v in C.items() if v == g]
    r1 = sum(S[(k, 'R1_ERR')] for k in ks); r2 = sum(S[(k, 'R2_ERR_GRAPH')] for k in ks)
    a = sum(S[(k, 'R1_ERR')] and not S[(k, 'R2_ERR_GRAPH')] for k in ks); b = sum(S[(k, 'R2_ERR_GRAPH')] and not S[(k, 'R1_ERR')] for k in ks)
    res[f'pilot3_qwen_informative_facts_{g}'] = {'n': len(ks), 'R1': r1, 'R2': r2, 'R1_only': a, 'R2_only': b,
                                                 'exact_mcnemar_p': round(binomtest(min(a, b), a + b).pvalue, 4) if a + b else 1.0}
json.dump(res, open('runs/verification/subset_rescore.json', 'w'), indent=1)
print(len(V), 'verdicts;', len(ok), 'verified OK'); print(json.dumps(res, indent=1))
