"""Instruction-derived requirement checklist for TeXpert-style tasks.
Each concept: (instruction trigger regex, list of implementation regexes on the LaTeX source).
A task's requirement set = concepts whose trigger matches the instruction.
Requirement coverage = share of those concepts implemented in the candidate source."""
import re
I=re.I
C={
 'table':        (r'\btables?\b(?! of contents)|\btabular', [r'\\begin\{(tabular\*?|tabularx|tabulary|longtable|tblr|longtblr|supertabular|xltabular|array)\}']),
 'longtable':    (r'span(s|ning)? (across )?(multiple|several|two) pages|multi-?page table|longtable', [r'\\begin\{(longtable|longtblr|supertabular|xltabular)\}']),
 'row_color':    (r'alternat\w* row colou?r|row colou?r|colou?red rows?', [r'\\rowcolors?\b',r'\\rowcolor\b',r'row\{(odd|even)\}',r'\\cellcolor']),
 'cell_color':   (r'cell (background )?colou?r|colou?red cells?', [r'\\cellcolor',r'\\rowcolor',r'cell\{']),
 'multicol_cell':(r'span(s|ning)? (across )?(two|multiple|several|\d+) columns|merged? cells?|multi-?column cell', [r'\\multicolumn',r'\\SetCell',r'\\multicol\b',r'\\multirow']),
 'multirow':     (r'span(s|ning)? (across )?(two|multiple|several|\d+) rows|multi-?row', [r'\\multirow',r'\\SetCell\[r=',r'\\SetRow']),
 'caption':      (r'\bcaption', [r'\\caption\b',r'\\captionof\b',r'caption\s*=']),
 'label_ref':    (r'cross-?referenc|\breferenc\w* (the|it|this|using)|\blabel\b|refer(s|red)? to (the )?(table|figure|section|equation)', [r'\\(c|C|auto|v|eq|page|name)?ref\{',r'\\label\{',r'\\see(also)?\b',r'\\index\{[^}]*\|see',r'\\appendix']),
 'figure':       (r'\bimages?\b|\bfigures?\b|\bpicture|\bphoto|\bgraphic', [r'\\includegraphics',r'\\begin\{(figure|tikzpicture|picture|subfigure)\}',r'\\rule\{']),
 'subfigure':    (r'side[- ]by[- ]side|subfigure|two images|multiple images', [r'\\begin\{(subfigure|minipage)\}',r'\\subfloat',r'\\subcaptionbox',r'\\includegraphics.*\n?.*\\includegraphics']),
 'section':      (r'\bsections?\b', [r'\\section\*?\{',r'\\chapter\*?\{',r'\\(sub)*section',r'\\begin\{(thebibliography|landscape|flushleft|flushright|justify|sloppypar|multicols)\}',r'\\(printbibliography|bibliography|appendix|tableofcontents)\b']),
 'subsection':   (r'\bsub-?sections?\b', [r'\\subsection\*?\{']),
 'subsubsection':(r'subsub-?section', [r'\\subsubsection\*?\{']),
 'title':        (r'title page|document title|\btitle, (author|abstract|and)|(with|include|includes|add|adding|has|have|contain\w*) (a |an |the )?(centered |bold |main |large |custom |big )?title\b(?! (in|of|for))', [r'\\maketitle',r'\\title\{',r'\\begin\{titlepage\}',r'\\(Huge|huge|LARGE)']),
 'titlepage':    (r'title page|cover page', [r'\\begin\{titlepage\}',r'\\maketitle',r'titlepage']),
 'author':       (r'\bauthors?\b', [r'\\author\{',r'\\textsc\{|\\large']),
 'date':         (r'\bdate\b', [r'\\date\{',r'\\today',r'\\DTM']),
 'abstract':     (r'\babstract\b', [r'\\begin\{abstract\}',r'\\abstract\b',r'Abstract']),
 'toc':          (r'table of contents|\btoc\b', [r'\\tableofcontents']),
 'lof':          (r'list of figures', [r'\\listoffigures']),
 'lot':          (r'list of tables', [r'\\listoftables']),
 'footnote':     (r'footnote', [r'\\footnote\b',r'\\footnotemark',r'\\tablefootnote',r'\\tnote']),
 'cite':         (r'\bcit(e|ation|ing)s?\b|in-?text citation', [r'\\(cite|citep|citet|parencite|textcite|autocite|footcite|nocite|citeauthor|citeyear|citealp)\w*(\[[^\]]*\])*\{',r'\\bibitem',r'[A-Z][a-z]+( et al\.?)? \(\d{4}\)',r'\([A-Z][a-z]+,? \d{4}\)']),
 'bibliography': (r'bibliograph|reference list|list of references|references (section|at the end|page)|(add|include|with|create) (a list of |some |the |two |three )?references\b', [r'\\begin\{thebibliography\}',r'\\bibliography\{',r'\\printbibliography',r'\\section\*?\{(References|Bibliography)']),
 'equation':     (r'\bequations?\b|\bformulas?\b|mathematical (expression|symbol|notation)', [r'\\begin\{(equation|align|gather|multline|eqnarray|displaymath|math|flalign)\*?\}',r'\\\[',r'\$[^$]+\$',r'\\(frac|sum|int|prod|sqrt|partial|lim|alpha|beta|gamma|delta|Delta|sigma|pi|theta|infty)\b',r'[\^_]\{']),
 'numbered_eq':  (r'numbered equations?|equation numbers?', [r'\\begin\{(equation|align|gather|multline|eqnarray)\}']),
 'matrix':       (r'\bmatri(x|ces)\b', [r'\\begin\{[pbvBV]?matrix\}',r'\\begin\{array\}']),
 'itemize':      (r'bullet(ed)? (point|list)|unordered list|itemi[sz]ed?|\bbullets?\b', [r'\\begin\{itemize\}']),
 'enumerate':    (r'numbered list|ordered list|enumerat', [r'\\begin\{enumerate\}']),
 'description':  (r'description list', [r'\\begin\{description\}']),
 'list':         (r'\b(a|bulleted|bullet|numbered|ordered|unordered|itemized|nested|custom|simple|the) lists?\b(?! (of|environment|appearing))|\blist (of items|with \w+ items)', [r'\\begin\{(itemize|enumerate|description)\}',r'\\item\b']),
 'header_footer':(r'\bfooters?\b|page headers?|running (head|title)|header (and|&) footer|headers? (should|on (each|every|odd|even|all)|displays?|shows?|contains?|includes?)|(set up|custom|fancy|create) (a |the )?headers?\b(?! (row|for))|(odd|even)-numbered pages (display|show)', [r'\\fancyhead',r'\\fancyfoot',r'\\lhead|\\rhead|\\chead|\\lfoot|\\rfoot|\\cfoot',r'\\pagestyle\{fancy\}',r'\\markboth|\\markright',r'\\ps@',r'\\(ihead|ohead|chead|ifoot|ofoot|cfoot)\b']),
 'page_number':  (r'page numbers?|pagination|number(ed|ing)? (the )?pages', [r'\\thepage',r'\\pagenumbering',r'\\pagestyle\{(plain|fancy|headings)\}',r'\\fancy(foot|head)']),
 'hyperlink':    (r'hyperlink|\burls?\b|web ?link|\blinks?\b|clickable', [r'\\href\{',r'\\url\{',r'\\hyperref',r'\\hyperlink',r'\\usepackage(\[[^\]]*\])?\{hyperref\}']),
 'bold':         (r'\bbold', [r'\\textbf',r'\\bfseries',r'\\bf\b',r'\\mathbf',r'\\boldsymbol',r'font=\\?bf']),
 'italic':       (r'\bitalic', [r'\\textit',r'\\emph',r'\\itshape',r'\\it\b',r'\\textsl',r'font=\\?it']),
 'underline':    (r'underlin', [r'\\underline',r'\\uline',r'\\ul\b',r'\\uwave']),
 'color_text':   (r'colou?red text|text colou?r|font colou?r|\bin (red|blue|green|purple|orange|gray|grey)\b', [r'\\textcolor',r'\\color\{',r'\\color\[',r'fg=']),
 'color':        (r'\bcolou?r', [r'\\(text|page|cell|row)?colou?r',r'\\definecolor',r'\\colorbox',r'\\fcolorbox',r'colback|colframe',r'\\rowcolors']),
 'box':          (r'\bbox(ed)?\b|\bframed?\b|\bframe around', [r'\\fbox',r'\\framebox',r'\\colorbox',r'\\fcolorbox',r'\\begin\{(framed|mdframed|tcolorbox|boxedminipage|shaded)\}',r'\\tcbox']),
 'font_size':    (r'font size|\b\d+\s?pt\b|\bpoint size', [r'\\fontsize',r'\\documentclass\[[^\]]*\d+pt',r'\\(tiny|scriptsize|footnotesize|small|normalsize|large|Large|LARGE|huge|Huge)\b']),
 'font_family':  (r'sans[- ]serif|\bserif\b|monospace|typewriter|typeface|font family|times new roman|helvetica|arial|calibri|palatino|courier|garamond|roboto', [r'\\usepackage(\[[^\]]*\])?\{(times|mathptmx|helvet|lmodern|fontspec|palatino|mathpazo|courier|newtxtext|tgheros|arev|libertine|charter|bookman|avant|kpfonts|cmbright|sourcesanspro|roboto|opensans|carlito|inconsolata|beramono|fouriernc|fourier)\}',r'\\setmainfont',r'\\(sffamily|ttfamily|rmfamily|textsf|texttt|fontfamily)\b',r'\\renewcommand\{?\\familydefault']),
 'margins':      (r'\bmargins?\b', [r'\\usepackage(\[[^\]]*\])?\{geometry\}',r'\\geometry\{',r'\\(oddsidemargin|evensidemargin|textwidth|topmargin|marginparwidth)']),
 'landscape':    (r'landscape', [r'landscape',r'\\begin\{(landscape|sidewaystable|sidewaysfigure)\}',r'\\rotatebox']),
 'two_column':   (r'(two|three|2|3)[- ]column (layout|document|format|page|text|style|article)|(text|document|page|layout|content) (in|into|with|across) (two|three|multiple) columns|multi-?column (layout|text|document)|\bmulticols?\b', [r'\\begin\{multicols\*?\}',r'twocolumn',r'\\twocolumn',r'\\begin\{(paracol|minipage)\}',r'\\columnbreak']),
 'line_spacing': (r'line spacing|double[- ]spac|one and a half|1\.5 spacing|single[- ]spac', [r'\\(doublespacing|onehalfspacing|singlespacing|linespread|setstretch|baselinestretch)',r'\\begin\{(spacing|doublespace)\}']),
 'center':       (r'\bcent(er|re)(ed)?\b', [r'\\centering',r'\\begin\{center\}',r'\\centerline',r'\\hfill.*\\hfill',r'\\c(head|foot)|\[C\]',r'\\maketitle',r'halign=c|\bc\b']),
 'right_align':  (r'right[- ]align|flush right|align(ed)? (to the )?right', [r'\\raggedleft',r'\\begin\{flushright\}',r'\\hfill',r'\[(R|RO|RE|LE,RO|RO,LE|LO,RE|RE,LO)\]',r'\\rhead|\\rfoot',r'\bright\b']),
 'quote':        (r'\bquot(e|ation)s?\b(?! mark)|block ?quote|epigraph', [r'\\begin\{(quote|quotation|displayquote|verse|epigraphs?)\}',r'\\epigraph',r'\\enquote',r'``']),
 'code_listing': (r'(?<!latex )\bcode (block|listing)s?|source code|\blistings?\b|verbatim|syntax highlight|pseudo-?code|\balgorithms?\b', [r'\\begin\{(lstlisting|verbatim|minted|Verbatim|algorithm|algorithmic|algorithm2e|code)\}',r'\\lstinputlisting',r'\\verb',r'\\begin\{algorithmic\}',r'\\lst(set|definestyle|newenvironment)',r'\\(newtcblisting|DefineVerbatimEnvironment)']),
 'tikz':         (r'\btikz\b|diagram|flowchart|\bdraw\b|\bplot\b|\bgraph\b|\bchart\b|\bshapes?\b|\bcircle\b|\barrow', [r'\\begin\{(tikzpicture|axis|picture|pgfpicture|forest|circuitikz)\}',r'\\draw\b',r'\\includegraphics',r'\\(put|circle|line)\b']),
 'appendix':     (r'appendix|appendices', [r'\\appendix\b',r'\\begin\{appendices\}',r'\\section\*?\{Appendix']),
 'newpage':      (r'new page|page break|separate page|next page|on (a|its) (own|new) page', [r'\\(newpage|clearpage|pagebreak|cleardoublepage)\b',r'titlepage',r'\\twocolumn\[']),
 'theorem':      (r'theorem|lemma|corollary|proof|definition environment', [r'\\newtheorem',r'\\begin\{(theorem|lemma|proof|definition|corollary|proposition)\}',r'\\declaretheorem']),
 'custom_command':(r'custom (command|macro)|new command|define (a )?(command|macro)|macro', [r'\\(re)?newcommand',r'\\def\\',r'\\DeclareRobustCommand',r'\\NewDocumentCommand',r'\\newenvironment']),
 'watermark':    (r'watermark', [r'\\usepackage(\[[^\]]*\])?\{(draftwatermark|background|xwatermark|eso-pic|watermark)\}',r'\\SetWatermark',r'\\backgroundsetup',r'\\AddToShipoutPicture',r'\\newwatermark']),
 'units':        (r'\bunits?\b|scientific notation|\bsi units|siunitx', [r'\\(SI|si|num|qty|unit|SIrange|numrange)\{',r'\\times\s*10\^',r'e[+-]?\d|\\usepackage\{siunitx\}',r'S\[table-format']),
 'chemistry':    (r'chemical|chemistry|molecul', [r'\\ce\{',r'\\chemfig',r'\\usepackage\{(mhchem|chemfig|chemformula)\}']),
 'glossary':     (r'glossar|acronym|nomenclature', [r'\\newglossaryentry|\\newacronym|\\printglossar|\\gls|\\begin\{acronym\}|\\nomenclature|\\printnomenclature|\\ac\{']),
 'index':        (r'\bindex\b', [r'\\makeindex|\\printindex|\\index\{']),
 'horizontal_rule':(r'horizontal (line|rule)', [r'\\(hline|toprule|midrule|bottomrule|hrule|rule|hrulefill|cline|specialrule|noindent\\rule)\b',r'\\rule\{',r'headrulewidth|footrulewidth']),
 'vertical_lines':(r'vertical (line|rule)s?|grid lines|borders? (around|between)', [r'\{[^}]*\|[^}]*\}',r'\\vline',r'vlines|hlines']),
 'no_hlines':    (r'no horizontal lines?', [r'.']),
}
def requirements(instr):
    r=[k for k,(t,_) in C.items() if re.search(t,instr,I)]
    if re.search(r'\bcit|\breference',instr,I): r=[k for k in r if k not in ('author','date','title','page_number')]
    return r
def satisfied(k,src):
    return any(re.search(p,src) for p in C[k][1])
def quoted(instr):
    qs=re.findall(r'["“]([^"”]{3,60})["”]',instr)+re.findall(r"'([^']{4,60})'",instr)
    return [q.strip() for q in qs if q.strip()]
def norm(s): return re.sub(r'\s+',' ',re.sub(r'[\\{}~]',' ',s)).lower()
def coverage(instr,src):
    src=src or ''
    req=requirements(instr); sat=[k for k in req if satisfied(k,src)]
    qs=quoted(instr); ns=norm(src); qsat=[q for q in qs if norm(q).strip() in ns]
    n=len(req)+len(qs)
    cov=(len(sat)+len(qsat))/n if n else 1.0
    return dict(req=req,missing=[k for k in req if k not in sat],quotes=qs,qmissing=[q for q in qs if q not in qsat],cov=cov,n=n)
