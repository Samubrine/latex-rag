"""Validate the pilot 2 checks and score the existing pilot 2 outputs with them.
1. Every verified-OK reference must pass all its checks; failures on Problem references are listed.
2. Existing outputs (runs/pilot2/raw.jsonl; compile results from scored_calibration.json) are scored:
   task success = compiles AND all checks pass. No model calls.
usage: python3 src/datafix/validate_checks_pilot2.py [--show-fails]"""
import json, sys, openpyxl
from collections import defaultdict
sys.path.insert(0, 'src/harness'); from score import evaluate_checks; from extract import extract_latex
from scipy.stats import binomtest
CH = {json.loads(l)['texpert_id']: json.loads(l)['checks'] for l in open('data/modified/checks_pilot2_v1.jsonl', encoding='utf-8')}
V = json.load(open('notes/test-set-verification/setB_verdicts_all.json', encoding='utf-8'))
wb = openpyxl.load_workbook('data/external/TeXpert_Dataset.xlsx', read_only=True); REF = {}
for ws in wb:
    for r in list(ws.iter_rows(values_only=True))[1:]:
        if r[0]: REF[str(r[0]).strip()] = extract_latex(r[2] or '')
def why(r): c = r['check']; return c.get('why') or c.get('pattern') or c.get('name')
bad = 0
for i, ch in CH.items():
    ok, res = evaluate_checks(REF[i], ch)
    if not ok:
        tag = 'OK-REF FAILS' if V[i]['verdict'] == 'OK' else 'problem ref'
        bad += V[i]['verdict'] == 'OK'
        print(f'{tag:13s} {i}: ' + '; '.join(why(r) for r in res if not r['passed']))
print('verified-OK references failing their checks:', bad)
raw = {}
for l in open('runs/pilot2/raw.jsonl', encoding='utf-8'):
    r = json.loads(l)
    if r.get('ok') and r.get('text'): raw[(r['task_id'], r['arm'])] = extract_latex(r['text'])
comp = {(x['task'], x['arm']): x['compile'] for x in json.load(open('runs/pilot2/scored_calibration.json'))}
out = []; fails = defaultdict(list)
for (t, a), code in raw.items():
    if a not in ('B1', 'RULES', 'CARD'): continue
    i = t.split('_')[-1]; ok, res = evaluate_checks(code, CH[i])
    out.append(dict(task_id=t, arm=a, verdict=V[i]['verdict'], compile=comp.get((t, a), False), all_checks=ok, task_success=bool(comp.get((t, a)) and ok)))
    for r in res:
        if not r['passed']: fails[(i, a)].append(why(r))
json.dump(out, open('runs/pilot2/scored_checks_v1.json', 'w'), indent=1)
for scope in ('all', 'OK'):
    row = {}
    for a in ('B1', 'RULES', 'CARD'):
        rs = [o for o in out if o['arm'] == a and (scope == 'all' or o['verdict'] == 'OK')]
        row[a] = f"compile {sum(o['compile'] for o in rs)}/{len(rs)}, task {sum(o['task_success'] for o in rs)}/{len(rs)}"
    print(scope, row)
P = {(o['task_id'], o['arm']): o['task_success'] for o in out}
T = sorted({o['task_id'] for o in out})
for a, b in (('CARD', 'B1'), ('CARD', 'RULES'), ('RULES', 'B1')):
    x = sum(P.get((t, a), False) and not P.get((t, b), False) for t in T); y = sum(P.get((t, b), False) and not P.get((t, a), False) for t in T)
    print(f'task success {a} vs {b}: {x}:{y}, exact McNemar p = {binomtest(min(x, y), x + y).pvalue if x + y else 1.0:.3f}')
if '--show-fails' in sys.argv:
    for k in sorted(fails): print('FAIL', k, fails[k])
