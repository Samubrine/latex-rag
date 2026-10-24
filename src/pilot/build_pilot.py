#!/usr/bin/env python3
"""Build frozen prompts for pilot1: 40 tasks x 3 arms. Deterministic. No model calls.
Arms: B1 zero-shot | RULES (generic compile-safety rules only, length control) | CARD (rules + graph-derived constraint card)
Seeds come ONLY from the instruction text (never from the reference)."""
import json,re,hashlib,collections,sys,os
GRAPH,MINE,TASKS,TX,OUT=sys.argv[1:6]
G=[json.loads(l) for l in open(GRAPH)]
PK={r["id"] for r in G if r["type"]=="NODE" and r["node_type"]=="PKG"}
req_pkg=collections.defaultdict(set); args=collections.defaultdict(list); deps=collections.defaultdict(set); cls_only=collections.defaultdict(set)
for r in G:
    if r["type"]!="EDGE": continue
    if r["edge_type"]=="REQUIRES_PKG": req_pkg[r["dst"]].add(r["src"])
    elif r["edge_type"]=="ARG_SCHEMA": args[r["src"]].append(r["args"])
    elif r["edge_type"]=="REQUIRES_DEP": deps[r["src"]].add(r["dst"])
    elif r["edge_type"]=="REQUIRES_CLS" and r["dst"] in("book","report"): cls_only[r["src"]].add(r["dst"])
mine={}
for l in open(MINE):
    d=json.loads(l); mine[tuple(d["order"])]=d
CONCEPT=[(r"(?<!table )(?<!first )\bheaders?\b(?! row)|\bfooters?\b|fancyhdr","fancyhdr"),(r"\bmargin|geometry package|\\geometry","geometry"),(r"hyperlink|hyperref|clickable","hyperref"),
 (r"colou?r|xcolor","xcolor"),(r"\bfigure|image|graphic","graphicx"),(r"\balign\b|equation|amsmath|matrix","amsmath"),
 (r"dummy text|lorem|placeholder text|lipsum","lipsum"),(r"natbib|\\cite[pt]|author-year","natbib"),(r"cite package|\\cite\b","cite"),
 (r"\bcaptions?\b|captionsetup|labelfont","caption"),(r"code listing|listings|source code","listings"),(r"algorithm","algorithm2e"),(r"array package|\\tabcolsep|column type","array"),
 (r"ragged2e|\\RaggedRight|justif","ragged2e"),(r"multicol","multicol"),(r"tikz","tikz"),(r"booktabs","booktabs"),(r"enumitem","enumitem"),
 (r"\btocloft|list of figures","tocloft")]
def seeds(instr):
    s=[]
    low=instr.lower()
    for p in sorted(PK):
        if re.search(r"(?<![A-Za-z\\])"+re.escape(p.lower())+r"(?![A-Za-z])",low) and len(p)>3 and p not in('cite','array','caption','color','geometry','appendix'): s.append(p)
    for pat,p in CONCEPT:
        if p in PK and re.search(pat,instr,re.I) and p not in s: s.append(p)
    # cite and natbib are alternatives: keep only what the instruction names if both triggered
    return s
RULES="""Rules for the output:
1. Return ONE complete document: \\documentclass ... \\begin{document} ... \\end{document}, in a single ```latex block, nothing else.
2. It must compile with plain pdflatex (no shell-escape, no XeLaTeX/LuaLaTeX, no fontspec) and without any external file: no .bib, .png, .jpg or \\input files. For images use the built-in `example-image`, `example-image-a` or `example-image-b` with the graphicx package. For references write them inline with the thebibliography environment, not a .bib file.
3. Every package you use must be loaded with \\usepackage in the preamble. Only use commands and environments that exist in the document class and packages you load.
4. If the task needs a numbered or specific item count, produce exactly that count."""
def cmd_names(instr): return sorted(set(re.findall(r"\\[A-Za-z]+",instr)))
def fmt_args(c):
    a=args.get(c)
    if not a: return ""
    s=a[0]; out=""
    for x in s:
        n=x["name"].split("%")[0] or x["type"]
        out+= f"[{n}]" if x["type"]=="opt" else f"{{{n}}}"
    return out
def card(instr):
    S=seeds(instr)
    lines=[]
    for p in S:
        cmds=sorted(c for c in req_pkg.get(p,()) if re.fullmatch(r"\\[A-Za-z]+\*?",c))
        mention=[c for c in cmds if re.search(re.escape(c)+r"(?![A-Za-z])",instr)]
        show=mention if (len(cmds)>45 or not cmds) else cmds
        show=show[:30]
        d=sorted(deps.get(p,()))
        l=f"- package `{p}`: load with \\usepackage{{{p}}}"
        if d: l+=f" (it itself loads {', '.join(d[:4])})"
        if show: l+="; provides "+", ".join(c+fmt_args(c) for c in show)
        lines.append(l)
    # load-order / conflict facts from compile-mined pairs among seeds
    facts=[]
    for a in S:
        if mine.get((a,)) and mine[(a,)]["status"]!="ok": facts.append(f"- `{a}` alone fails to load under pdflatex ({mine[(a,)]['error'][:80]})")
        for b in S:
            if a==b: continue
            ab=mine.get((a,b)); ba=mine.get((b,a))
            if ab and ab["status"]!="ok" and (a,)in mine and mine[(a,)]["status"]=="ok" and mine[(b,)]["status"]=="ok":
                facts.append(f"- loading `{a}` before `{b}` fails ({ab['error'][:80]}); "+("load `{b}` first".format(b=b) if ba and ba["status"]=="ok" else "avoid combining"))
    clsn=sorted({c for c in cmd_names(instr)+["\\"+w for w in re.findall(r"\b(chapters?|frontmatter|mainmatter)\b(?!\s*\d)",instr)] if c.lower().rstrip("s") in {k.lower() for k in cls_only}})
    for c in clsn:
        k=[x for x in cls_only if x.lower()==c.lower().rstrip('s')][0]
        facts.append(f"- `{k}` exists only in the {'/'.join(sorted(cls_only[k]))} class(es), not in article")
    if not lines and not facts: return "(no graph facts matched this task)"
    out="Constraint specification card (verified facts from the package/class graph):\n"+"\n".join(lines)
    if facts: out+="\nKnown problems:\n"+"\n".join(facts)
    return out
tasks=[json.loads(l) for l in open(TASKS)]
tx={r["id"]:r for r in json.load(open(TX)) if r["kind"]=="reference"}
rows=[]
for t in tasks:
    oid=t["orig_id"]
    rows.append(dict(task_id=t["id"],version="modified",orig_id=oid,instruction=t["instruction"],checks=t["checks"]))
    rows.append(dict(task_id="ORIG_"+oid,version="original",orig_id=oid,instruction=tx[oid]["instr"].strip(),checks=[]))
P=[]
for r in rows:
    ins=r["instruction"]
    b1=f"You are a LaTeX expert. Generate complete, compilation-safe LaTeX code for the following task:\n\nTask: {ins}\n\nReturn ONLY the LaTeX code block."
    ru=f"You are a LaTeX expert. Generate LaTeX code for the following task.\n\nTask: {ins}\n\n{RULES}"
    cd=f"You are a LaTeX expert. Generate LaTeX code for the following task.\n\nTask: {ins}\n\n{card(ins)}\n\n{RULES}"
    for arm,pr in(("B1",b1),("RULES",ru),("CARD",cd)):
        P.append(dict(task_id=r["task_id"],version=r["version"],orig_id=r["orig_id"],arm=arm,prompt=pr,checks=r["checks"],seeds=seeds(ins)))
os.makedirs(os.path.dirname(OUT),exist_ok=True)
s="\n".join(json.dumps(p,sort_keys=True,ensure_ascii=False) for p in P)+"\n"
open(OUT,"w").write(s)
print(len(P),"prompts; sha256",hashlib.sha256(s.encode()).hexdigest())
print("seeds per task:",collections.Counter(len(p["seeds"]) for p in P if p["arm"]=="CARD"))
