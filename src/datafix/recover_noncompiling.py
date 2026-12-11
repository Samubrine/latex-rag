"""First automatic pass at the 195 TeXpert references that do not compile under the oracle.
Goal: estimate how many tasks could be added to the test set, by difficulty. Nothing here is
verified for content yet: every recovered reference still needs the same manual check as the 245.

Fixes, applied in order, only where needed:
 A fragment without \\documentclass: wrapped in an article with a fixed set of common packages;
   preamble-only lines (\\usepackage, \\newcommand, ...) are kept in the preamble.
 B missing image files: the file name in \\includegraphics becomes example-image (options kept).
 C missing .bib: BibTeX/biblatex calls become a thebibliography with one marked example entry per
   cited key (biblatex citation commands mapped to natbib).
 D missing \\input/\\include files: created with filecontents* holding a short placeholder.
 XeLaTeX/LuaLaTeX-only references (fontspec, unicode-math) are left out.
Success = compiles with the oracle (pdflatex TL2023, one run, -halt-on-error), as for the 245.
usage: python3 src/datafix/recover_noncompiling.py -> data/texpert/references_recovered_auto_v1.jsonl"""
import json, os, re, subprocess, sys, tempfile, shutil
from collections import Counter, defaultdict
import openpyxl
sys.path.insert(0, 'src/harness'); from extract import extract_latex

wb = openpyxl.load_workbook('data/external/TeXpert_Dataset.xlsx', read_only=True); T = {}
for ws in wb:
    for r in list(ws.iter_rows(values_only=True))[1:]:
        if r[0]: T[str(r[0]).strip()] = (ws.title, str(r[1]).strip(), extract_latex(r[2] or ''))
fail = {}
for l in open('data/texpert/compiled_texpert.jsonl', encoding='utf-8'):
    r = json.loads(l)
    if r['key'].startswith('reference') and r['status'] != 'ok': fail[r['key'].split('|')[3]] = r

BUNDLE = ['amsmath', 'amssymb', 'amsthm', 'graphicx', '[table]{xcolor', 'booktabs', 'multirow', 'array',
          'tabularx', 'longtable', 'enumitem', 'caption', 'subcaption', 'float', 'hyperref', 'tikz', 'geometry']
PRE = re.compile(r'^\s*\\(usepackage|RequirePackage|newcommand|renewcommand|providecommand|definecolor|colorlet|usetikzlibrary|pgfplotsset|newtheorem|theoremstyle|DeclareMathOperator|title|author|date|geometry|pagestyle|fancyhf|fancyhead|fancyfoot|setlength|newenvironment|renewenvironment|lstset|hypersetup|graphicspath|captionsetup|setlist|newcounter|setcounter|makeatletter|makeatother|newlist|DeclareCaptionFormat|tcbuselibrary|newtcolorbox|sisetup|titleformat|newgeometry|bibliographystyle|addbibresource)\b')

def oracle(code, runs=1):
    d = tempfile.mkdtemp()
    try:
        open(f'{d}/t.tex', 'w', encoding='utf-8').write(code)
        for _ in range(runs):
            p = subprocess.run(['pdflatex', '-interaction=nonstopmode', '-halt-on-error', '-no-shell-escape', 't.tex'], cwd=d, capture_output=True, timeout=120)
        log = open(f'{d}/t.log', errors='replace').read() if os.path.exists(f'{d}/t.log') else ''
        m = re.search(r'^! (.*)$', log, re.M)
        return os.path.exists(f'{d}/t.pdf'), (m.group(1) if m else ''), log
    finally:
        shutil.rmtree(d, ignore_errors=True)

EXTRA = ['lipsum', 'fancyhdr', 'setspace', 'ragged2e', 'multicol', 'wrapfig', 'listings', 'mathtools', 'siunitx', 'pgfplots', 'tcolorbox', 'mdframed', 'pdflscape', 'textcomp', 'gensymb', 'bm', 'cancel', 'url', 'soul', 'ulem']

def wrap(code, extended=False, mathbody=False):
    lines = code.split('\n'); pre, body = [], []
    for ln in lines:
        (pre if PRE.match(ln) and not body else body if body or not PRE.match(ln) else pre).append(ln)
    loaded = set(re.findall(r'\\usepackage(?:\[[^\]]*\])?\{([^}]*)\}', '\n'.join(pre)))
    loaded = {x.strip() for g in loaded for x in g.split(',')}
    extra = [f'\\usepackage{b}}}' if b.startswith('[') else f'\\usepackage{{{b}}}' for b in BUNDLE + (EXTRA if extended else []) if b.split('{')[-1] not in loaded]
    if mathbody: body = ['\\[', *body, '\\]']
    hasdoc = '\\begin{document}' in code
    if hasdoc:
        return '\\documentclass{article}\n' + '\n'.join(extra) + '\n' + code
    return '\\documentclass{article}\n' + '\n'.join(extra + pre) + '\n\\begin{document}\n' + '\n'.join(body) + '\n\\end{document}\n'

def fix_images(code):
    return re.sub(r'(\\includegraphics\*?(?:\[[^\]]*\])?)\{(?!example-image)[^}]*\}', r'\1{example-image}', code)

CITE = re.compile(r'\\(?:no)?cite[a-zA-Z]*\*?(?:\[[^\]]*\])*\{([^}]*)\}')
def fix_bib(code):
    if not re.search(r'\\bibliography\{|\\printbibliography|\\addbibresource', code): return code
    natbib = bool(re.search(r'\{natbib\}|\{biblatex\}', code))
    code = re.sub(r'\\usepackage(\[[^\]]*\])?\{biblatex\}', r'\\usepackage{natbib}', code)
    for a, b in (('parencite', 'citep'), ('textcite', 'citet'), ('autocite', 'citep'), ('footcite', 'citep')):
        code = re.sub(r'\\' + a + r'\b', lambda m: '\\' + b, code)
    code = re.sub(r'\\addbibresource\{[^}]*\}[^\n]*\n?', '', code)
    code = re.sub(r'\\bibliographystyle\{[^}]*\}[^\n]*\n?', '', code)
    keys = []
    for m in CITE.findall(code):
        for k in m.split(','):
            k = k.strip()
            if k and k != '*' and k not in keys: keys.append(k)
    keys = keys or ['example2020', 'sample2021', 'demo2019']
    items = '\n'.join(f'\\bibitem{"[" + k.capitalize() + "(2020)]" if natbib else ""}{{{k}}} Example reference ({k.replace("_", chr(92) + "_")}). Example Publisher, 2020.' for k in keys)
    bib = '\\begin{thebibliography}{99}\n' + items + '\n\\end{thebibliography}'
    code = re.sub(r'\\bibliography\{[^}]*\}[^\n]*|\\printbibliography(\[[^\]]*\])?', lambda m: bib, code, count=1)
    return re.sub(r'\\bibliography\{[^}]*\}[^\n]*|\\printbibliography(\[[^\]]*\])?', '', code)

def fix_inputs(code):
    names = re.findall(r'\\(?:input|include|subfile)\{([^}]*)\}', code)
    files = ''.join(f'\\begin{{filecontents*}}[overwrite]{{{n if n.endswith(".tex") else n + ".tex"}}}\nPlaceholder content of {n.replace("_", chr(92) + "_")}.\n\\end{{filecontents*}}\n' for n in dict.fromkeys(names))
    return files + code if files else code

out = []; tally = defaultdict(Counter)
for i, r in sorted(fail.items()):
    cls, ins, code = T[i]
    if re.search(r'fontspec|unicode-math|xeCJK|polyglossia', code):
        out.append(dict(texpert_id=i, cls=cls, original_error=r['error'], steps=[], compiles=False, status='excluded_needs_xelatex'))
        tally[cls]['excluded (XeLaTeX)'] += 1; continue
    new, steps = code, []
    if '\\documentclass' not in new: new = wrap(new); steps.append('A wrap fragment')
    for name, f in (('B images', fix_images), ('C bibliography', fix_bib), ('D input files', fix_inputs)):
        n2 = f(new)
        if n2 != new: new = n2; steps.append(name)
    ok, err, _ = oracle(new)
    if not ok and steps and steps[0] == 'A wrap fragment':  # retries for fragments only
        for ext, mb, tag in ((True, False, 'A2 more packages'), (False, True, 'A3 math-only fragment shown as display math'), (True, True, 'A2+A3')):
            if 'Missing $' not in err and mb: continue
            alt = wrap(code, ext, mb)
            for f in (fix_images, fix_bib, fix_inputs): alt = f(alt)
            ok2, err2, _ = oracle(alt)
            if ok2: new, ok, err = alt, True, ''; steps.append(tag); break
    out.append(dict(texpert_id=i, cls=cls, instruction=ins, original_error=r['error'], steps=steps, compiles=ok, remaining_error=err,
                    reference_code_v1=code, reference_code_recovered=new if ok else None,
                    status='auto_recovered_pending_review' if ok else 'not_recovered'))
    tally[cls]['recovered' if ok else 'not recovered'] += 1
with open('data/texpert/references_recovered_auto_v1.jsonl', 'w', encoding='utf-8', newline='\n') as f:
    for o in out: f.write(json.dumps(o, ensure_ascii=False) + '\n')
print('class      | non-compiling | recovered | not recovered | excluded (XeLaTeX)')
for c in ('Simple', 'Average', 'Hard'):
    t = tally[c]; print(f"{c:10s} | {sum(t.values()):13d} | {t['recovered']:9d} | {t['not recovered']:13d} | {t['excluded (XeLaTeX)']}")
print('remaining errors:', Counter(re.sub(r'`[^\']*\'', 'X', o.get('remaining_error', ''))[:50] for o in out if o['status'] == 'not_recovered').most_common(12))
