"""Write task checks for the 55 pilot 2 tasks: data/modified/checks_pilot2_v1.jsonl.

TeXpert ships no checks. These checks test only what each instruction states explicitly, and
every check accepts the usual equivalent ways of writing it (lessons from Set A: no column
specs, no wording the instruction does not give, no single-package requirements unless the
instruction names the package). Checks read the code only; they cannot see the PDF, so they
are a lower bar than human judgement. Validation: every verified-OK reference must pass all of
its checks (src/datafix/validate_checks_pilot2.py).
usage: python3 src/datafix/build_checks_pilot2.py"""
import json

def rx(p, why=''): return {'type': 'regex', 'pattern': p, 'why': why}
def anyof(*c, why=''): return {'type': 'any_of', 'checks': list(c), 'why': why}

DISPLAY = rx(r'\\begin\{(equation|align|gather|multline|flalign|eqnarray|displaymath|dmath)\*?\}|\\\[|\$\$', 'displayed equation')
NUMBERED_EQ = rx(r'\\begin\{(equation|align|gather|multline|flalign|eqnarray)\}', 'numbered equation')
ALIGNED = rx(r'\\begin\{(align|alignat|flalign|eqnarray|aligned|split|gather)\*?\}|&\s*=', 'aligned equations')
FRAC = rx(r'\\[dt]?frac|\\cfrac|\\over\b|/', 'fraction')
SQRT = rx(r'\\sqrt', 'square root')
INT = rx(r'\\i*int|\\oint', 'integral')
SUM = rx(r'\\sum', 'summation')
LIM = rx(r'\\lim', 'limit')
BOLD = rx(r'\\textbf|\\bfseries|\\mathbf|\\bf\b', 'bold')
ITAL = rx(r'\\textit|\\itshape|\\emph|\\textsl|\\it\b|\\slshape', 'italic')
CAPTION = rx(r'\\caption(of)?\b|\\subcaption|\\subfloat\[', 'caption')
LABEL = rx(r'\\label\{', 'label')
REF = rx(r'\\(ref|autoref|cref|Cref|pageref|nameref|vref)\{', 'cross-reference')
FIG = rx(r'\\begin\{(figure|wrapfigure|subfigure|SCfigure)\*?\}|\\captionof\{figure\}', 'figure')
TAB = rx(r'\\begin\{(tabular|tabularx|tabulary|longtable|tblr|longtblr|talltblr|supertabular|xltabular|tabu|longtabu|NiceTabular)\*?\}', 'table')
MULTIPAGE = rx(r'\\begin\{(longtable|longtblr|supertabular|xltabular|longtabu|mpsupertabular)\*?\}|\\usepackage(\[[^\]]*\])?\{[^}]*\b(longtable|xltabular|supertabular)\b', 'multi-page table')
ROWCOLORS = rx(r'\\rowcolors|\\rowcolor|row\{(odd|even)\}|\\ifodd|\\cellcolor', 'alternating row colours')
TITLE = rx(r'\\maketitle|\\begin\{titlepage\}|\\title\{|\\(LARGE|Huge|huge|Large)\b', 'title')
TITLEPAGE = rx(r'\\begin\{titlepage\}|\\maketitle', 'title page')
TOC = rx(r'\\tableofcontents', 'table of contents')
LOF = rx(r'\\listoffigures', 'list of figures')
ABSTRACT = rx(r'\\begin\{abstract\}|\\section\*?\{Abstract\}|\\abstract\{|Abstract', 'abstract')
BIB = rx(r'\\begin\{thebibliography\}|\\bibliography\{|\\printbibliography|\\(section|chapter)\*?\{[^}]*(Reference|Bibliograph)', 'bibliography')
CITE = rx(r'\\(no)?cite[a-zA-Z]*\*?(\[[^\]]*\])*\{|\\(parencite|textcite|autocite|footcite)', 'citation')
SECTION = rx(r'\\section\*?\{', 'section')
SUBSECTION = rx(r'\\subsection\*?\{', 'subsection')
CHAPTER_OR_SECTION = rx(r'\\(chapter|section)\*?\{', 'chapter or section')
ITEMIZE = rx(r'\\begin\{(itemize|compactitem)\}', 'bulleted list')
ENUMERATE = rx(r'\\begin\{(enumerate|compactenum)\}', 'numbered list')
IMAGE = rx(r'\\includegraphics|\\begin\{tikzpicture\}|\\begin\{axis\}|\\rule\{|\\fbox|\\framebox|\\includemedia|\\begin\{picture\}', 'image or graphic')
LINK = rx(r'\\href\{|\\url\{', 'hyperlink')
HEADER = rx(r'\\fancyhead|\\lhead|\\rhead|\\chead|\\markboth|\\markright|\\pagestyle\{(headings|myheadings)\}|\\fancypagestyle|\\ihead|\\ohead', 'running header')
FOOTER = rx(r'\\fancyfoot|\\lfoot|\\rfoot|\\cfoot|\\ifoot|\\ofoot|\\pagestyle\{plain\}', 'footer')
ODD_EVEN = rx(r'\[[^\]]*(O|E)[^\]]*\]|\\ifodd|\\markboth|twoside|\\isodd|\\checkoddpage', 'odd/even pages')
NEWPAGE = rx(r'\\(new|clear|cleardouble)page|\\FloatBarrier|\[p\]|\\begin\{titlepage\}', 'new page')
CENTER = rx(r'\\centering|\\begin\{center\}|\\centerline|\\Centering', 'centred')
MULTIROW = rx(r'\\multirow|\\SetCell\[r|\\SetCell\[c=\d+,\s*r|r=\d', 'multi-row cell')
MULTICOL = rx(r'\\multicolumn|\\SetCell\[c|\\SetCell\[r=\d+,\s*c|c=\d', 'multi-column cell')
FOOTNOTE = rx(r'\\footnote\b|\\footcite', 'footnote')
SUBFIG = rx(r'\\begin\{subfigure\}|\\subfloat|\\subcaptionbox|\\begin\{minipage\}', 'subfigures')
COLOR = rx(r'\\(text)?color|\\colorbox|\\fcolorbox|\\pagecolor|\\cellcolor|\\rowcolor|\\definecolor', 'colour')

C = {
 '02E25487': [DISPLAY, FRAC, SQRT, INT],
 '04BDDF5C': [rx(r'\\textsc|\\scshape|\\sc\b', 'small caps')],
 '07163C33': [rx(r'\\citeauthor', 'author-only citation'), rx(r'\\citeyear', 'year-only citation'), rx(r'\\[a-z]*cite[a-zA-Z]*\[[^\]]*\d[^\]]*\]\{|\\[a-z]*cite[a-zA-Z]*\[[^\]]*\]\[[^\]]*\d', 'citation with page number'), BIB,
              rx(r'\\begin\{multicols\}|twocolumn|\\twocolumn', 'two columns')],
 '12F18D3F': [TITLEPAGE, TOC, SECTION, IMAGE, TAB],
 '27266646': [rx(r'\\subset(eq)?|\\supset(eq)?|\\subsetneq', 'subset'), rx(r'\\cup|\\bigcup', 'union'), rx(r'\\neg|\\lnot|\\setminus|\\overline|\\complement|\^\{?c\}?|\\not', 'negation')],
 '36D10FB1': [TITLEPAGE, TOC, SECTION, rx(r'\\includemedia|\\movie|\\sound|\\media|\\href|\\url|\\attachfile|\\embedfile|\\textattachfile|multimedia', 'multimedia element')],
 '373C17CA': [TITLEPAGE, MULTIPAGE, rx(r'\\endhead|\\endfirsthead|rowhead', 'repeated table header'), FIG, CAPTION, BIB, CITE],
 '37C1D9C7': [TITLEPAGE, SECTION, SUBSECTION, BIB, rx(r'timeline|\\draw|\\node|chronology|\\event', 'timeline')],
 '3C101A15': [TITLE, rx(r'\\author|\\begin\{titlepage\}', 'author (\\author, or typed on a titlepage)'), rx(r'\\date|\\today|\\begin\{titlepage\}', 'date (\\date, or typed on a titlepage)'), rx(r'\\pagecolor|\\fill\[|\\AddToShipoutPicture|\\colorbox|background', 'page background colour')],
 '47FF305F': [FIG, SUBFIG, rx(r'xlabel|ylabel|\\begin\{(axis|tikzpicture|picture)\}|\\draw|\\put\(', 'graph with axes'), IMAGE, CAPTION, CENTER],
 '4B2FADD0': [ITEMIZE, anyof(BOLD, ITAL, rx(r'\\texttt|\\textsf|\\ttfamily|\\sffamily|\\fontfamily|\\textrm|\\rmfamily'), why='bold, italic or other font')],
 '4B8F02E3': [rx(r'\\appendix|\\begin\{appendices\}|\\section\*?\{Appendix', 'appendix'), BIB],
 '4BA73970': [FIG, IMAGE, CAPTION, LABEL, NEWPAGE],
 '563DB24B': [TITLEPAGE, ABSTRACT, TOC, LOF, TAB, FIG],
 '5670A521': [SECTION, MULTIPAGE, rx(r'\\item\b', 'lists in cells'), ROWCOLORS, ODD_EVEN],
 '642CDF1D': [MULTIPAGE, ROWCOLORS, IMAGE, rx(r'\\endhead|\\endfirsthead|rowhead', 'repeated header'), LINK],
 '669E061D': [INT, SQRT, rx(r'\^\{?3\}?', 'power of 3')],
 '68EB97F6': [rx(r'\\setstretch', 'setstretch (named in the instruction)')],
 '6BFC4E2F': [rx(r'\\appendix|\\section\*?\{[^}]*[Aa]ppendix', 'appendix'), INT, rx(r'matrix|\\begin\{array\}', 'matrix'), NUMBERED_EQ, LABEL],
 '6EC66C17': [ENUMERATE, ITEMIZE, BOLD, ITAL],
 '71DF7898': [rx(r'(\\begin\{(itemize|enumerate|description)\}[\s\S]*){3}', 'three nested lists'), BOLD, ITAL, IMAGE, CAPTION, rx(r'\\small|\\footnotesize|\\scriptsize|\\tiny', 'smaller font'), rx(r'\\section|\\subsection|\\title|\\textbf\{[^}]*\}\s*\\\\|\\Large|\\large|\\huge', 'heading')],
 '72BF5E73': [rx(r'\\citet|\\citeauthor|\\textcite|\\citealt|\\cite[a-zA-Z]*\{[^}]*\}\s*\(\d{4}|\\cite\{', 'in-sentence citation'), BIB],
 '73F383F8': [ITEMIZE, ENUMERATE],
 '75257FE7': [CITE, BIB, rx(r'@article|@book|\\emph\{|\\textit\{|Journal|journal|Press|Publisher', 'different types of works')],
 '7BE56753': [TITLEPAGE, rx(r'\\Huge|\\huge|\\LARGE|\\Large', 'large title'), rx(r'affil|\\thanks|\\\\\s*\{?\\small|\\and|\\textsuperscript|Department|University|Institute', 'author affiliations'), ABSTRACT, TOC, SECTION, SUBSECTION, FIG, CAPTION, CENTER],
 '7C1CE4D3': [TITLEPAGE, ABSTRACT, SECTION, SUBSECTION, SUBFIG, MULTICOL, DISPLAY, BIB],
 '7C48EB70': [TAB, ROWCOLORS, CAPTION],
 '7F3521B7': [rx(r'tikzcd|\\begin\{tikzpicture\}|\\xymatrix', 'category diagram'), rx(r'\\otimes', 'tensor'), rx(r'\\newtheorem|\\begin\{theorem\}', 'theorem environment'), rx(r'\\begin\{proof\}', 'proof'), rx(r'E[_^]', 'spectral sequence pages')],
 '900C0BFF': [rx(r'\\infty', 'infinity'), rx(r'<|>|\\leq?|\\geq?|\\le\b|\\ge\b|\\neq|\\lt|\\gt', 'inequality'), rx(r'\|[^|]+\||\\lvert|\\rvert|\\abs|\\left\|', 'absolute value')],
 '92B6A240': [HEADER, rx(r'\\leftmark|\\chaptermark|\\chaptername|\\thechapter', 'chapter title'), rx(r'\\rightmark|\\sectionmark|\\thesection', 'section title')],
 '9320BE29': [TAB, BOLD, CAPTION, LABEL],
 '936BFF43': [BIB, ITAL, rx(r'\\appendix|\\section\*?\{[^}]*[Aa]ppendix', 'appendix'), rx(r'\\hspace|\\leftskip|\\hangindent|\\setlength\{\\leftmargin|\\quad|\\indent|\\parindent', 'progressive indentation')],
 '937FEDC4': [LIM, rx(r'\\infty', 'infinity'), rx(r'\\propto|\\varpropto|\\sim', 'proportionality')],
 '99235149': [FIG, CAPTION, LABEL, REF],
 '9B08936B': [TITLEPAGE, rx(r'\\author|\\begin\{titlepage\}', 'author (\\author, or typed on a titlepage)'), ABSTRACT, TOC, MULTIPAGE, SUBSECTION, INT, SUM, LIM, rx(r'\\citep|\\parencite|\\cite', 'parenthetical citation'), FIG, rx(r'\\captionof\{table\}|\\captionsetup|\\caption\[|\\DeclareCaption|\\begin\{table\}', 'second caption style'), BIB],
 '9C26A4E8': [TAB, ROWCOLORS],
 '9F9EFC83': [SECTION, SUBSECTION, FIG, LABEL, REF, TAB, CITE, BIB],
 'A4ECEE25': [rx(r'\\ln\b|\\log', 'natural logarithm'), rx(r'\\exp|e\^', 'exponential'), rx(r'\\cdot|\\times|\\ast|\*', 'multiplication symbol')],
 'A6C221BD': [SUM, FRAC, rx(r'\\right\)\s*\^|\)\s*\^|\}\s*\^', 'exponent on a fraction')],
 'A8805A48': [TAB, MULTICOL, MULTIROW],
 'AD3376D2': [rx(r'\\framebox|\\fbox|\\fcolorbox|\\begin\{(mdframed|tcolorbox|framed|boxedminipage)\}|\\parbox|\\makebox', 'frame'), rx(r'\\framebox\[[^\]]+\]|\\parbox|\\begin\{minipage\}|width|\\makebox\[[^\]]+\]', 'defined width'), rx(r'\\centering|\\raggedright|\\raggedleft|\\begin\{(center|flushleft|flushright)\}|\[[clrs]\]|\\justifying|\\RaggedRight', 'alignment')],
 'AF927455': [rx(r'\\pagecolor|\\AddToShipoutPicture|\\fill\[', 'page background colour'), rx(r'gray|grey', 'gray')],
 'AFA632BB': [TAB, rx(r'\\textwidth|\\linewidth|tabularx|tabular\*|tblr|X\b', 'full page width'), BOLD, ITAL, CAPTION, LABEL],
 'B4F9089B': [rx(r'\\titleformat|\\sectionfont|\\allsectionsfont|\\renewcommand\{?\\section|\\setkomafont|\\addtokomafont|\\sffamily|\\fontfamily', 'custom heading font'), rx(r'\\ttfamily|\\texttt|courier|\\renewcommand\{?\\familydefault\}?\{?\\ttdefault|beramono|inconsolata|\\setmonofont', 'monospaced body')],
 'B82DC40B': [rx(r'\\underline|\\uline|\\ul\{', 'underline'), BOLD, ITAL],
 'BA574527': [rx(r'\\sin|\\cos|\\tan', 'trigonometric function'), FRAC, INT],
 'BC6BCE13': [TITLE, ABSTRACT, rx(r'twocolumn|\\begin\{multicols\}', 'two columns'), ALIGNED, MULTIROW, MULTICOL, rx(r'\\cellcolor|\\rowcolor|\\columncolor', 'coloured cells'), FOOTNOTE, CITE, BIB],
 'BD0AE14C': [FIG, LABEL, rx(r'(\\(ref|autoref|cref|Cref|pageref)\{[\s\S]*){2}', 'referenced at least twice')],
 'CA448641': [rx(r'\\begin\{proof\}', 'proof'), rx(r'\\begin\{tikzpicture\}|tikzcd|\\xymatrix|\\includegraphics', 'diagram'), rx(r'\\includegraphics\[[^\]]*width[^\]]*height|\\includegraphics\[[^\]]*height[^\]]*width', 'image width and height'), CENTER, CAPTION, LABEL, NEWPAGE, REF],
 'CC2B1065': [ITEMIZE, BOLD, rx(r'\\includegraphics|\\raisebox', 'inline image')],
 'DC4C4024': [rx(r'timeline|\\draw|\\node|chronology|\\item', 'timeline events'), HEADER, FOOTER, TITLEPAGE, TOC, SECTION, SUBSECTION],
 'DFE25E18': [rx(r'\\begin\{itemize\}[\s\S]*\\begin\{itemize\}', 'nested bulleted list')],
 'EB5256AD': [SECTION, MULTIPAGE, rx(r'\\item\b', 'lists in cells'), ROWCOLORS, ODD_EVEN],
 'EC6A5265': [rx(r'\\fcolorbox|\\begin\{(mdframed|tcolorbox)\}|colframe|linecolor|framecolor', 'framed box with custom colours'), rx(r'\\definecolor|!\d|\{rgb\}|\{RGB\}|\{HTML\}|colback|backgroundcolor', 'custom colour')],
 'EDCF9E23': [HEADER, FOOTER, ODD_EVEN, MULTIPAGE, ROWCOLORS, IMAGE, rx(r'\$|\\\(|\\\[', 'mathematics'), rx(r'Draft', 'Draft text in footer')],
}
ids = json.load(open('runs/pilot2/hard_ids.json'))
assert set(ids) == set(C), set(ids) ^ set(C)
with open('data/modified/checks_pilot2_v1.jsonl', 'w', encoding='utf-8', newline='\n') as f:
    for i in ids:
        f.write(json.dumps({'texpert_id': i, 'task_id': f'HARD_{i}', 'checks': C[i]}, ensure_ascii=False) + '\n')
print(len(ids), 'tasks;', sum(len(v) for v in C.values()), 'checks')
