"""Build data/modified/tasks_handwritten_v2.jsonl from v1 (test-set verification, 2026-12-11).

Changes, per notes/dataset-fix-plan.md step 1:
- every contains_cmd becomes the strict `cmd` type (backslash required, no letter after the name);
- checks that reject equally valid answers are replaced or dropped (table below);
  second pass (after reading the failing pilot 1 outputs): \\[ for equation, \\pagenumbering for
  \\setcounter, typed Lorem ipsum for \\lipsum, page~45, any light blue, any centred table, and no
  checks on wording the instruction does not give (HW018);
- references HW012 and HW019 are fixed.
v1 is left untouched so earlier scores stay reproducible.
usage: python3 src/datafix/build_checks_v2.py
"""
import json, os

SRC = 'data/modified/tasks_handwritten_v1.jsonl'
DST = 'data/modified/tasks_handwritten_v2.jsonl'

def cmd(n): return {'type': 'cmd', 'name': n}
def rx(p): return {'type': 'regex', 'pattern': p}
def anyof(*c): return {'type': 'any_of', 'checks': list(c)}
def env(n): return {'type': 'contains_env', 'name': n}

# (task prefix, check to match as JSON, replacement list; [] = drop)
REPLACE = {
    'HW001': [({'name': '\\textbf', 'type': 'contains_cmd'}, [anyof(cmd('\\textbf'), cmd('\\bfseries'))]),
              ({'text': '{|c|c|c|}', 'type': 'literal_present'}, []),
              ({'name': 'equation', 'type': 'contains_env'}, [anyof(env('equation'), env('equation*'), env('align'), env('align*'), env('displaymath'), rx(r'\\\['))]),
              ({'text': 'F = ma', 'type': 'literal_present'}, [rx(r'F\s*=\s*ma')])],
    'HW006': [({'name': 'table', 'type': 'contains_env'}, [])],
    'HW013': [({'name': '\\setcounter', 'type': 'contains_cmd'}, [anyof(cmd('\\setcounter'), cmd('\\pagenumbering'))])],
    'HW018': [({'name': '\\multicolumn', 'type': 'contains_cmd'}, []),
              ({'text': 'Centered text', 'type': 'literal_present'}, [rx(r'\\centering|\\Centering|\\hfil|\[c\]|\{c\}|\{center\}')]),
              ({'text': 'Right-aligned text', 'type': 'literal_present'}, [rx(r'\\raggedleft|\\RaggedLeft|\\hfill|\[r\]|\{r\}|flushright')]),
              ({'text': 'array', 'type': 'literal_present'}, [rx(r'\\usepackage(\[[^\]]*\])?\{[^}]*\barray\b[^}]*\}')])],
    'HW019': [({'text': 'blue!10', 'type': 'literal_present'}, [rx(r'\\fcolorbox\{blue\}')]),
              ({'text': '\\linewidth', 'type': 'literal_present'}, [rx(r'\\(linewidth|textwidth|columnwidth|hsize)')])],
    'HW002': [({'name': '\\captionsetup', 'type': 'contains_cmd'}, [])],
    'HW004': [({'text': '0.6\\textwidth', 'type': 'literal_present'}, [rx(r'0\.6\s*\\(textwidth|linewidth)')])],
    'HW006': [({'text': '{|c|c|c|}', 'type': 'literal_present'}, [])],
    'HW008': [({'name': '\\geometry', 'type': 'contains_cmd'}, [rx(r'\{geometry\}|\\geometry\{')]),
              ({'text': 'margin=2.5cm', 'type': 'literal_present'}, [rx(r'margin\s*=\s*(2\.5cm|25mm)')])],
    'HW009': [({'text': '{c3}', 'type': 'literal_present'}, [])],
    'HW010': [({'text': '[LO]', 'type': 'literal_present'}, [rx(r'\[(LO|OL)\]')]),
              ({'text': '[CE]', 'type': 'literal_present'}, [rx(r'\[(CE|EC)\]')])],
    'HW011': [({'name': '\\tocless', 'type': 'contains_cmd'}, [])],
    'HW014': [({'text': 'p.~45', 'type': 'literal_present'}, [rx(r'(pp?\.|page)\s*~?\s*45')])],
    'HW015': [({'text': '\\hyphenpenalty=5000', 'type': 'literal_present'}, [rx(r'\\hyphenpenalty\s*=?\s*5000')]),
              ({'name': '\\lipsum', 'type': 'contains_cmd'}, [anyof(cmd('\\lipsum'), cmd('\\blindtext'), {'type': 'literal_present', 'text': 'Lorem ipsum'})])],
    'HW017': [({'name': '\\lhead', 'type': 'contains_cmd'}, [rx(r'\\lhead|\\fancyhead\[[^\]]*L')]),
              ({'name': '\\cfoot', 'type': 'contains_cmd'}, [rx(r'\\cfoot|\\fancyfoot\[[^\]]*C')])],
    'HW020': [({'text': '{|c|c|c|c|}', 'type': 'literal_present'}, []),
              ({'name': 'table', 'type': 'contains_env'}, [anyof(env('table'), env('center'), cmd('\\centering'))]),
              ({'text': '8pt', 'type': 'literal_present'}, [rx(r'\\tabcolsep\}?\s*\{?\s*8\s*pt')])],
}
ADD = {  # HW005 checks were too loose: class and natbib were not checked
    'HW005': [rx(r'\\documentclass(\[[^\]]*\])?\{report\}'), rx(r'\\usepackage(\[[^\]]*\])?\{natbib\}')],
}
REF_FIX = {
    'HW012': ('\\fancyfoot[C]{Confidential}\n',
              '\\fancyfoot[C]{Confidential}\n% chapter opening pages use the plain style: give it the same footer\n'
              '\\fancypagestyle{plain}{\\fancyhf{}\\fancyfoot[C]{Confidential}}\n'),
    'HW019': ('\\fcolorbox{blue}{blue!10}{%\n\\parbox{\\linewidth}{%',
              '\\noindent\\fcolorbox{blue}{blue!10}{%\n\\parbox{\\dimexpr\\linewidth-2\\fboxsep-2\\fboxrule\\relax}{%'),
}
NOTES = {
    'HW011': 'v2: the only check of the requirement (\\tocless, the reference\'s own macro) was dropped; judge this task from the PDF.',
}

out = []
for line in open(SRC, encoding='utf-8'):
    t = json.loads(line); k = t['id'][:5]; checks = []
    for c in t['checks']:
        rep = next((r for m, r in REPLACE.get(k, []) if m == c), None)
        if rep is not None:
            checks.extend(rep)
        elif c['type'] == 'contains_cmd':
            checks.append(cmd(c['name']))
        else:
            checks.append(c)
    for m, _ in REPLACE.get(k, []):
        assert m in t['checks'], (k, m)
    checks.extend(ADD.get(k, []))
    t['checks'] = checks
    if k in REF_FIX:
        a, b = REF_FIX[k]; assert a in t['reference_code'], k
        t['reference_code'] = t['reference_code'].replace(a, b)
    t['version'] = 'v2'
    t['v2_note'] = NOTES.get(k, '') + (' Reference fixed in v2.' if k in REF_FIX else '')
    out.append(t)
with open(DST, 'w', encoding='utf-8', newline='\n') as f:
    for t in out: f.write(json.dumps(t, ensure_ascii=False) + '\n')
print(len(out), 'tasks;', sum(len(t['checks']) for t in out), 'checks ->', DST)
