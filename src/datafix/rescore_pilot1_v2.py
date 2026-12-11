"""Re-score the existing pilot 1 outputs on the 20 modified tasks with the v2 checks.
No model calls and no recompiling: compile results are taken from runs/pilot1/scored.json.
First reproduces the v1 check results as a sanity check.
usage: python3 src/datafix/rescore_pilot1_v2.py  -> runs/pilot1/scored_checks_v2.json"""
import json, sys
sys.path.insert(0, 'src/harness')
from score import evaluate_checks
from extract import extract_latex
from scipy.stats import binomtest

T1 = {json.loads(l)['id']: json.loads(l) for l in open('data/modified/tasks_handwritten_v1.jsonl', encoding='utf-8')}
T2 = {json.loads(l)['id']: json.loads(l) for l in open('data/modified/tasks_handwritten_v2.jsonl', encoding='utf-8')}
S = [x for x in json.load(open('runs/pilot1/scored.json')) if x['version'] == 'modified']
raw = {}
for l in open('runs/pilot1/raw.jsonl', encoding='utf-8'):
    r = json.loads(l)
    if r.get('ok') and r['task_id'] in T1: raw[(r['task_id'], r['arm'])] = r['text']   # last ok record wins

out, mism = [], 0
for x in S:
    code = extract_latex(raw[(x['task_id'], x['arm'])])
    v1 = evaluate_checks(code, T1[x['task_id']]['checks'])[0]
    mism += v1 != bool(x['all_checks'])
    v2 = evaluate_checks(code, T2[x['task_id']]['checks'])[0]
    out.append(dict(task_id=x['task_id'], arm=x['arm'], compile=x['compile'], all_checks_v1=x['all_checks'],
                    all_checks_v2=v2, pass_both_v1=x['pass_both'], pass_both_v2=bool(x['compile'] and v2)))
print('v1 reproduction mismatches:', mism, 'of', len(S))
json.dump(out, open('runs/pilot1/scored_checks_v2.json', 'w'), indent=1)
arms = ['B1', 'RULES', 'CARD']
for k in ('pass_both_v1', 'pass_both_v2'):
    print(k, {a: f"{sum(o[k] for o in out if o['arm']==a)}/20" for a in arms})
P = {(o['task_id'], o['arm']): o['pass_both_v2'] for o in out}
for a, b in (('CARD', 'RULES'), ('CARD', 'B1'), ('RULES', 'B1')):
    ao = sum(P[(t, a)] and not P[(t, b)] for t in T2); bo = sum(P[(t, b)] and not P[(t, a)] for t in T2)
    print(f'v2 {a} vs {b}: {ao}:{bo} discordant, exact McNemar p = {binomtest(min(ao,bo), ao+bo).pvalue if ao+bo else 1.0:.3f}')
