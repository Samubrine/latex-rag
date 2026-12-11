"""Fix or exclude the four TeXpert references that need files the benchmark does not ship
(category missing_aux_file).
- 8C7BBF38: create chapter1/2/3.tex with filecontents* before \\documentclass, so \\includeonly
  has something to include (chapter 2 must be skipped, chapters 1 and 3 must appear).
- 08CCEC51, 502EADF8 (index) and 65B7D0A2 (glossary) need makeindex/makeglossaries, which the
  pdflatex-only oracle does not run: excluded.
usage: python3 src/datafix/fix_missing_aux.py -> data/texpert/references_fixed_aux_v1.jsonl"""
import json, os, re, subprocess, sys, tempfile, shutil
import openpyxl
sys.path.insert(0, 'src/harness'); from extract import extract_latex
wb = openpyxl.load_workbook('data/external/TeXpert_Dataset.xlsx', read_only=True); T = {}
for ws in wb:
    for r in list(ws.iter_rows(values_only=True))[1:]:
        if r[0]: T[str(r[0]).strip()] = (str(r[1]).strip(), extract_latex(r[2] or ''))
out = []
ins, code = T['8C7BBF38']
files = ''.join(f'\\begin{{filecontents*}}[overwrite]{{chapter{n}.tex}}\n\\chapter{{Included File {n}}}\nThis text comes from chapter{n}.tex.\n\\end{{filecontents*}}\n' for n in (1, 2, 3))
new = files + code
d = tempfile.mkdtemp()
open(f'{d}/t.tex', 'w').write(new)
for _ in range(2):
    subprocess.run(['pdflatex', '-interaction=nonstopmode', '-halt-on-error', '-no-shell-escape', 't.tex'], cwd=d, capture_output=True, timeout=120)
txt = subprocess.run(['pdftotext', 't.pdf', '-'], cwd=d, capture_output=True, text=True).stdout if os.path.exists(f'{d}/t.pdf') else ''
shutil.rmtree(d, ignore_errors=True)
got = {n: f'chapter{n}.tex' in txt for n in (1, 2, 3)}
print('8C7BBF38 compiles' if txt else '8C7BBF38 FAILS', 'included files in PDF:', got)
out.append(dict(texpert_id='8C7BBF38', instruction=ins, action='chapter1-3.tex created with filecontents*', compiles=bool(txt),
                included_in_pdf=got, reference_code_v1=code, reference_code_fixed=new,
                status='fixed_pending_review' if got == {1: True, 2: False, 3: True} else 'needs_manual', status_note='Adi to confirm from the PDF'))
for i, what in (('08CCEC51', 'makeindex'), ('502EADF8', 'makeindex'), ('65B7D0A2', 'makeglossaries')):
    out.append(dict(texpert_id=i, instruction=T[i][0], action='excluded', reference_code_v1=T[i][1],
                    status=f'exclude_needs_{what}', status_note=f'the task needs {what}, which the pdflatex-only oracle does not run'))
with open('data/texpert/references_fixed_aux_v1.jsonl', 'w', encoding='utf-8', newline='\n') as f:
    for o in out: f.write(json.dumps(o, ensure_ascii=False) + '\n')
print([(o['texpert_id'], o['status']) for o in out])
