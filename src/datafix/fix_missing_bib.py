"""Fix the TeXpert references whose bibliography is empty because the .bib file does not exist
(category missing_bib in data/texpert/reference_verdicts_v1.csv).

The oracle runs pdflatex only (no BibTeX), so each \\bibliography{...} becomes a thebibliography
environment. Entries are clearly marked example entries (the originals point to .bib files that
were never shipped), one per cited key, with natbib-style [Author(Year)] labels when natbib is
loaded. If nothing is cited: an instruction that asks for a bibliography or citations gets three
example entries; otherwise the empty bibliography is removed. Everything else stays unchanged.
Each fixed reference is compiled twice under the oracle and must have no undefined citation.
usage: python3 src/datafix/fix_missing_bib.py -> data/texpert/references_fixed_bib_v1.jsonl"""
import csv, json, os, re, subprocess, sys, tempfile, shutil
import openpyxl
sys.path.insert(0, 'src/harness'); from extract import extract_latex

wb = openpyxl.load_workbook('data/external/TeXpert_Dataset.xlsx', read_only=True); T = {}
for ws in wb:
    for r in list(ws.iter_rows(values_only=True))[1:]:
        if r[0]: T[str(r[0]).strip()] = (str(r[1]).strip(), extract_latex(r[2] or ''))
ids = [r['texpert_id'] for r in csv.DictReader(open('data/texpert/reference_verdicts_v1.csv', encoding='utf-8')) if r['category'] == 'missing_bib']
CITE = re.compile(r'\\(?:no)?cite[a-zA-Z]*\*?(?:\[[^\]]*\])*\{([^}]*)\}')

def label(key):
    m = re.match(r'([A-Za-z]+?)(\d{4})', key)
    name = (m.group(1) if m else re.match(r'[A-Za-z]+', key).group(0) if re.match(r'[A-Za-z]+', key) else 'Author')
    return name[:1].upper() + name[1:].lower(), (m.group(2) if m else '2020')

def bibblock(keys, natbib):
    items = []
    for k in keys:
        a, y = label(k)
        lab = f'[{a}({y})]' if natbib else ''
        items.append(f'\\bibitem{lab}{{{k}}} {a}, A. ({y}). \\emph{{Example reference ({k.replace("_", chr(92) + "_")})}}. Example Publisher.')
    return '\\begin{thebibliography}{99}\n' + '\n'.join(items) + '\n\\end{thebibliography}'

def compile2(code):
    d = tempfile.mkdtemp()
    try:
        open(f'{d}/t.tex', 'w', encoding='utf-8').write(code)
        for _ in range(2):
            subprocess.run(['pdflatex', '-interaction=nonstopmode', '-halt-on-error', '-no-shell-escape', 't.tex'], cwd=d, capture_output=True, timeout=120)
        log = open(f'{d}/t.log', errors='replace').read() if os.path.exists(f'{d}/t.log') else ''
        return os.path.exists(f'{d}/t.pdf'), log
    finally:
        shutil.rmtree(d, ignore_errors=True)

# decided by reading each instruction after the automatic pass (2026-12-11)
STATUS = {
    '14C52F4C': ('needs_manual', 'instruction asks for citations in the text; add \\cite commands'),
    '7DA62B51': ('needs_manual', 'instruction asks for formatted citations; add \\cite commands'),
    'E9555497': ('needs_manual', 'instruction asks for a bibliography section with citations; add \\cite commands'),
    'F6DF87A1': ('needs_manual', 'instruction: cite a reference without listing it in the references; thebibliography lists every item'),
    'EDCF9E23': ('needs_manual', 'still a 6.9 pt overfull box, and the Hard task has other open requirements'),
    '373C17CA': ('exclude_needs_bibtex', 'instruction requires citations from a bibliography file; the pdflatex-only oracle cannot run BibTeX'),
    'F8DE39CC': ('exclude_needs_bibtex', 'instruction is about BibTeX listing only cited entries; meaningless without BibTeX'),
}

def _sub(code, old, new_, count=1):
    assert old in code, old[:60]
    return code.replace(old, new_, count)

def _b6bd(c):  # superscript citation numbers
    return _sub(c, '\\usepackage{cite}', '\\usepackage[super]{cite}'), 'citation numbers set as superscripts (cite [super])'

def _0716(c):  # two-column bibliography with custom spacing; journal and conference cited in different styles
    c = _sub(c, '\\usepackage{natbib}', '\\usepackage{natbib}\n\\setlength{\\bibsep}{10pt plus 2pt} % customised spacing between entries')
    c = _sub(c, 'The results were first reported in \\citeyear{wang2020}.', 'The results were first reported in \\citeyearpar{wang2020}.')
    c = _sub(c, '\\citet[pp. 12-15]{kim2017} elaborated on the experimental setup.', 'The experimental setup is elaborated in detail \\citep[pp.~12--15]{kim2017}.')
    c = _sub(c, '\\subsection*{Conference Papers}', '\\subsection*{Conference Papers}\n\\emph{(parenthetical citation style)}')
    c = _sub(c, '\\subsection*{Journal Articles}', '\\subsection*{Journal Articles}\n\\emph{(textual citation style)}')
    jour = {'smith2020': 'Journal of Example Studies, 12(3), 101--118', 'jones2019': 'Example Science Letters, 7(1), 22--35', 'brown2018': 'Journal of Applied Examples, 4(2), 40--58'}
    conf = {'lee2021': 'Proceedings of the Example Conference', 'wang2020': 'Proceedings of the Workshop on Examples', 'kim2017': 'Proceedings of the Symposium on Example Systems'}
    for k, v in jour.items():
        c = re.sub(r'(\\bibitem\[[^\]]*\]\{' + k + r'\} [^\n]*?)\\emph\{Example reference \(' + k + r'\)\}\. Example Publisher\.', lambda m: m.group(1) + 'Example journal article. \\emph{' + v.split(',')[0] + '}' + v[len(v.split(',')[0]):] + '.', c)
    for k, v in conf.items():
        c = re.sub(r'(\\bibitem\[[^\]]*\]\{' + k + r'\} [^\n]*?)\\emph\{Example reference \(' + k + r'\)\}\. Example Publisher\.', lambda m: m.group(1) + 'Example conference paper. In \\emph{' + v + '}.', c)
    c = _sub(c, '\\begin{thebibliography}{99}', '\\begin{multicols}{2}\n\\begin{thebibliography}{99}')
    c = _sub(c, '\\end{thebibliography}', '\\end{thebibliography}\n\\end{multicols}')
    return c, 'bibliography in two columns with \\bibsep spacing; journal entries cited textually, conference entries parenthetically; entries typed as journal or conference'

def _0b08(c):  # the lists of figures and tables must list something; sections get a sentence each
    for sec in ('Introduction', 'Methodology', 'Results', 'Discussion', 'Conclusion'):
        c = c.replace('\\section{' + sec + '}\n% Content here', '\\section{' + sec + '}\nThis section describes the ' + sec.lower() + ' of the report.')
    c = c.replace('\\subsection{Subsection 1}\n% Content here', '\\subsection{Subsection 1}\nFirst part of the method.')
    c = c.replace('\\subsection{Subsection 2}\n% Content here', '\\subsection{Subsection 2}\nSecond part of the method.')
    c = _sub(c, 'This section describes the results of the report.',
             'This section describes the results of the report, summarised in Figure~\\ref{fig:result} and Table~\\ref{tab:result}.\n'
             '\\begin{figure}[htbp]\n\\centering\n\\includegraphics[width=0.5\\textwidth]{example-image}\n\\caption{Example result figure}\n\\label{fig:result}\n\\end{figure}\n'
             '\\begin{table}[htbp]\n\\centering\n\\begin{tabular}{lc}\n\\hline\nMeasure & Value \\\\\n\\hline\nAccuracy & 0.92 \\\\\nRecall & 0.88 \\\\\n\\hline\n\\end{tabular}\n\\caption{Example result table}\n\\label{tab:result}\n\\end{table}')
    return c, 'one figure and one table added so the lists of figures and tables are not empty; a sentence in each section'

def _titlepage(c):
    return _sub(c, '\\documentclass', '\\documentclass[titlepage]', 1) if '\\documentclass{' in c else re.sub(r'\\documentclass\[', r'\\documentclass[titlepage,', c, count=1), 'titlepage option: title on its own page'

def _bc6b(c):  # title and abstract span the page before the two columns; plain-style bibliography
    m = re.search(r'\\maketitle\s*\\begin\{abstract\}(.*?)\\end\{abstract\}', c, re.S)
    c = c[:m.start()] + '\\twocolumn[\n\\begin{@twocolumnfalse}\n\\maketitle\n\\begin{abstract}' + m.group(1) + '\\end{abstract}\n\\vspace{1em}\n\\end{@twocolumnfalse}\n]' + c[m.end():]
    c = re.sub(r'\\bibitem\{newton1687\}[^\n]*', lambda _: '\\bibitem{newton1687} I.~Newton. \\newblock \\emph{Philosophi\\ae{} Naturalis Principia Mathematica}. \\newblock Royal Society, London, 1687.', c)
    return c, 'title and abstract set across the page above the two columns; bibliography entry in plain style (as \\bibliographystyle{plain} in the original)'

def _c383(c):  # numbered list of references, as the instruction asks
    return _sub(c, '\\usepackage{natbib}', '\\usepackage[numbers]{natbib}'), 'natbib numbers: the reference list is numbered'

THIRD = {'B6BD7375': _b6bd, '07163C33': _0716, '0B08F108': _0b08, '32F7A8FD': _titlepage, '7C1CE4D3': _titlepage,
         'EB8576DF': _titlepage, 'BC6BCE13': _bc6b, 'C383DFDC': _c383}

out = []
for i in ids:
    ins, code = T[i]; new = code
    natbib = bool(re.search(r'\\usepackage(\[[^\]]*\])?\{natbib\}', code))
    keys = []
    for m in CITE.findall(code):
        for k in m.split(','):
            k = k.strip()
            if k and k != '*' and k not in keys: keys.append(k)
    new = re.sub(r'\\begin\{filecontents\*?\}(\[[^\]]*\])?\{[^}]*\}.*?\\end\{filecontents\*?\}\n?', '', new, flags=re.S)
    new = re.sub(r'\\usepackage\{filecontents\}\n?', '', new)
    new = re.sub(r'\\bibliographystyle\{[^}]*\}[^\n]*\n?', '', new)
    asks = bool(re.search(r'bibliograph|citation|\bcite', ins, re.I))
    if keys:
        action = f'thebibliography with {len(keys)} cited keys'
    elif asks:
        m = re.search(r'bibliography with (\w+) entries', ins, re.I)
        n = {'three': 3, 'five': 5, 'four': 4, 'two': 2}.get(m.group(1).lower(), 3) if m else 3
        keys = ['example2020', 'sample2021', 'demo2019', 'paper2018', 'study2022'][:n]
        action = f'nothing cited; instruction asks for a bibliography: {n} example entries'
    else:
        action = 'nothing cited and no bibliography requested: empty \\bibliography removed'
    # per-item corrections found in Adi's review of the first pass (2026-12-11)
    if i == '7C64AD1A':  # raw BibTeX text sat in the document body; and add the missing space before \cite
        new = re.sub(r'% In references\.bib:\n@book\{.*?\n\}\n', '', new, flags=re.S)
        new = new.replace('Smith\\cite[p.~45]', 'Smith~\\cite[p.~45]')
    if i == 'C383DFDC':  # '100%' started a comment and cut the sentence; the manual list becomes the bibliography
        new = new.replace('100% renewable', '100\\% renewable')
        m = re.search(r'\\section\*\{References\}\s*\\begin\{enumerate\}(.*?)\\end\{enumerate\}', new, re.S)
        entries = [e.strip() for e in re.split(r'\\item', m.group(1)) if e.strip()]
        order = ['jacobson2015clean', 'lecun2015deep', 'nielsen2002quantum', 'ipcc2021climate', 'stringer2012origin']
        labs = ['Jacobson et~al.(2015)', 'LeCun et~al.(2015)', 'Nielsen and Chuang(2002)', 'IPCC(2021)', 'Stringer(2012)']
        bib = '\\begin{thebibliography}{99}\n' + '\n'.join(f'\\bibitem[{l}]{{{k}}} {e}' for k, l, e in zip(order, labs, entries)) + '\n\\end{thebibliography}'
        new = new[:m.start()] + bib + new[m.end():]
        keys = []; action = 'manual reference list turned into thebibliography (real entries kept); 100% fixed'
    if i == '0B08F108':  # report class with \\section but no \\chapter numbers sections 0.1, 0.2, ...
        new = new.replace('\\usepackage{natbib}\n', '\\usepackage{natbib}\n\\renewcommand{\\thesection}{\\arabic{section}}\n', 1)
        action += '; section numbers no longer start with 0.'
    if i == '7D791046':  # the instruction asks for a title page
        new = new.replace('\\documentclass{article}', '\\documentclass[titlepage]{article}', 1)
        action += '; titlepage option added'
    if re.search(r'\\begin\{thebibliography\}', new) and re.search(r'\\bibliography\{', new):
        # the document already has its own list: only the dangling \bibliography is removed
        new = re.sub(r'\\bibliography\{[^}]*\}[^\n]*\n?', '', new); keys = []
        if 'manual reference list' not in action: action = 'own thebibliography kept; dangling \\bibliography removed'
    # thebibliography prints its own heading; drop a \section*{References} written just before \bibliography
    new = re.sub(r'\\section\*\{(References|Bibliography)\}\s*\n(\s*\\bibliography\{)', r'\2', new)
    if re.search(r'\\bibliography\{', new):
        rep = bibblock(keys, natbib) if (keys and (asks or action.startswith('thebib'))) else ''
        new = re.sub(r'\\bibliography\{[^}]*\}[^\n]*', lambda m: rep, new, count=1)
    elif not re.search(r'\\begin\{thebibliography\}', new):  # citations but no list at all: add one before \end{document}
        new = new.replace('\\end{document}', bibblock(keys, natbib) + '\n\\end{document}')
        action += ' (no \\bibliography command in the original: list added at the end)'
    # third pass (2026-12-11 evening): requirements the original references never met, found when the
    # 21 fixed references were checked against their instructions
    if i in THIRD:
        new, note = THIRD[i](new); action += '; ' + note
    ok, log = compile2(new)
    undef = len(re.findall(r'Citation `[^\']*\' (on page \d+ )?undefined', log))
    over = max([float(x) for x in re.findall(r'Overfull \\hbox \(([\d.]+)pt', log)] or [0])
    out.append(dict(texpert_id=i, instruction=ins, action=action, compiles=ok, undefined_citations=undef,
                    max_overfull_pt=over, reference_code_v1=code, reference_code_fixed=new,
                    status=STATUS.get(i, ('fixed_pending_review', 'Adi to confirm from the PDF'))[0],
                    status_note=STATUS.get(i, ('', 'Adi to confirm from the PDF'))[1]))
    print(i, '|', out[-1]['status'], '|', action, '| compiles' if ok else '| FAILS', f'| undefined cites {undef} | overfull {over}pt')
with open('data/texpert/references_fixed_bib_v1.jsonl', 'w', encoding='utf-8', newline='\n') as f:
    for o in out: f.write(json.dumps(o, ensure_ascii=False) + '\n')
print(len(out), 'written;', sum(o['compiles'] and o['undefined_citations'] == 0 for o in out), 'compile with no undefined citations')
