"""Rebuild the pilot 3 R2_ERR_GRAPH prompts whose graph facts change under graph v4.
Facts are regenerated with src/pilot3/hints.py on graph_candidates_v4.jsonl, using the same
error text that is already in the frozen prompt. Writes runs/pilot3_v4/prompts.jsonl with only
the changed prompts (a logged deviation; the frozen pilot 3 result is not replaced).
usage: python3 src/datafix/build_p3_rerun_v4.py"""
import json, os, re, sys, types, hashlib
ROOT = os.getcwd()
src = open('src/static/static_check_v2.py', encoding='utf-8').read()
src = re.sub(r'^B=.*$', f'B={os.path.join(ROOT, "data/graph_candidates_v4.jsonl")!r}', src, count=1, flags=re.M)
os.chdir('src/static'); S = types.ModuleType('static_check_v2'); exec(compile(src, 'static_check_v2.py', 'exec'), S.__dict__); os.chdir(ROOT)
sys.modules['static_check_v2'] = S
sys.path.insert(0, 'src/pilot3'); import hints

HEAD = 'Verified facts from a LaTeX knowledge graph (package/class definitions and compile-tested load rules) that are relevant to this code:\n'
TAIL = '\n\nFix the code so that it compiles'
P = [json.loads(l) for l in open('runs/pilot3/prompts.jsonl', encoding='utf-8')]
items = {x['key']: x for x in json.load(open('runs/pilot3/items.json', encoding='utf-8'))}
out = []
for p in P:
    if p['arm'] != 'R2_ERR_GRAPH': continue
    it = items[p['task_id']]
    m = re.search(r'pdflatex error \(start of the error message\):\n```\n(.*?)\n```', p['prompt'], re.S)
    log = m.group(1); err = it['err']
    new = hints.facts(it['code'], log, err)
    newblock = [f'- {f}' for f in new]
    if HEAD not in p['prompt']:
        if newblock: print('WARNING: v4 adds facts to a prompt that had none:', p['task_id'], newblock)
        continue
    i = p['prompt'].index(HEAD) + len(HEAD); j = p['prompt'].index(TAIL, i)
    old = p['prompt'][i:j].split('\n')
    if newblock != old:
        q = dict(p); q['prompt'] = p['prompt'][:i] + '\n'.join(newblock) + p['prompt'][j:]
        q['version'] = 'p3_graph_v4'; q['facts_v3'] = old; q['facts_v4'] = newblock
        q['prompt_sha256'] = hashlib.sha256(q['prompt'].encode()).hexdigest()
        out.append(q)
os.makedirs('runs/pilot3_v4', exist_ok=True)
with open('runs/pilot3_v4/prompts.jsonl', 'w', encoding='utf-8', newline='\n') as f:
    for q in out: f.write(json.dumps(q, ensure_ascii=False) + '\n')
print(len(out), 'R2 prompts change under graph v4')
for q in out: print(q['task_id'], '\n  v3:', q['facts_v3'], '\n  v4:', q['facts_v4'])
