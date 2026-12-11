"""Compile every v2 reference twice with the oracle and run its v2 checks on it.
Also reports overfull boxes and, for HW012, whether every page footer says Confidential.
usage: python3 src/datafix/verify_checks_v2.py"""
import json, os, re, subprocess, sys, tempfile, shutil
sys.path.insert(0, 'src/harness'); from score import evaluate_checks
bad = 0
for line in open('data/modified/tasks_handwritten_v2.jsonl', encoding='utf-8'):
    t = json.loads(line); d = tempfile.mkdtemp()
    open(f'{d}/t.tex', 'w', encoding='utf-8').write(t['reference_code'])
    for _ in range(2):
        subprocess.run(['pdflatex', '-interaction=nonstopmode', '-halt-on-error', '-no-shell-escape', 't.tex'], cwd=d, capture_output=True, timeout=120)
    ok = os.path.exists(f'{d}/t.pdf'); log = open(f'{d}/t.log', errors='replace').read()
    over = [float(x) for x in re.findall(r'Overfull \\hbox \(([\d.]+)pt', log)]
    allp, res = evaluate_checks(t['reference_code'], t['checks'])
    extra = ''
    if t['id'].startswith('HW012') and ok:
        txt = subprocess.run(['pdftotext', '-layout', 't.pdf', '-'], cwd=d, capture_output=True, text=True).stdout.split('\f')
        pages = [p for p in txt if p.strip()]
        extra = f" pages={len(pages)} confidential_on={sum('Confidential' in p for p in pages)}"
    flag = ok and allp and max(over or [0]) <= 5
    bad += not flag
    print(t['id'], 'compiles' if ok else 'FAILS', f"checks {sum(r['passed'] for r in res)}/{len(res)}", f"max_overfull={max(over or [0])}pt" + extra, '' if flag else '<-- CHECK')
    shutil.rmtree(d, ignore_errors=True)
print('problems:', bad)
