#!/usr/bin/env python3
"""Graph-based static LaTeX checker (no compiler). Rules fixed before evaluation:
 R1 command used, defined by no loaded package/class/base, but graph lists providers -> flag
 R2 environment used, same logic. R3 no \\documentclass. R4 \\usepackage before \\documentclass."""
import json,re,collections
B="/mnt/user-data/uploads/LaTeX RAG/data/graph_candidates_v3.jsonl"
G=[json.loads(l) for l in open(B)]
BASE={k:set(v) for k,v in json.load(open("base_cmds.json")).items()}
BASE.pop("beamer",None)
BENV={k:set(v) for k,v in json.load(open("base_envs.json")).items()}
CMD_PKG=collections.defaultdict(set); CMD_CLS=collections.defaultdict(set); ENV_PKG=collections.defaultdict(set)
DEP=collections.defaultdict(set); ENVS=set(); PKGS=set()
for g in G:
    if g["type"]=="NODE":
        if g["node_type"]=="ENV": ENVS.add(g["id"])
        if g["node_type"]=="PKG": PKGS.add(g["id"])
    else:
        t=g["edge_type"]
        if g.get("condition") is not None: continue
        if t=="REQUIRES_PKG":
            (ENV_PKG if g["src"] in ENVS else CMD_PKG)[g["src"]].add(g["dst"])
        elif t=="REQUIRES_CLS": CMD_CLS[g["src"]].add(g["dst"])
        elif t=="REQUIRES_DEP": DEP[g["src"]].add(g["dst"])
def closure(pk):
    seen=set(pk); st=list(pk)
    while st:
        p=st.pop()
        for d in DEP.get(p,()):
            if d not in seen: seen.add(d); st.append(d)
    return seen
DEFRE=re.compile(r"\\(?:re)?newcommand\*?\s*\{?\s*\\([A-Za-z]+)|\\providecommand\*?\s*\{?\s*\\([A-Za-z]+)|\\def\s*\\([A-Za-z]+)|\\let\s*\\([A-Za-z]+)|\\DeclareMathOperator\*?\s*\{?\s*\\([A-Za-z]+)|\\(?:New|Renew|Provide|Declare)(?:Document)?Command\s*\{?\s*\\([A-Za-z]+)|\\newcounter\{([A-Za-z]+)\}|\\newif\s*\\([A-Za-z]+)|\\DeclarePairedDelimiter\s*\{?\s*\\([A-Za-z]+)")
ENVDEF=re.compile(r"\\(?:re)?newenvironment\*?\{([A-Za-z*]+)\}|\\newtheorem\*?\{([A-Za-z*]+)\}|\\NewDocumentEnvironment\{([A-Za-z*]+)\}|\\lstnewenvironment\{([A-Za-z*]+)\}|\\newmdenv|\\surroundwithmdframed")
def clean(code):
    code=re.sub(r"(?<!\\)%.*","",code)
    code=re.sub(r"\\begin\{(verbatim|lstlisting|minted)\*?\}.*?\\end\{\1\*?\}","",code,flags=re.S)
    return code
def check(code):
    c=clean(code); flags=[]
    m=re.search(r"\\documentclass(?:\[[^\]]*\])?\{([^}]*)\}",c)
    if not m: return [("no_documentclass","")]
    if re.search(r"\\usepackage",c[:m.start()]): flags.append(("pkg_before_class",""))
    cls=m.group(1).strip()
    pk=set()
    for u in re.finditer(r"\\(?:usepackage|RequirePackage)(?:\[([^\]]*)\])?\{([^}]*)\}",c):
        names=[x.strip() for x in u.group(2).split(",")]; pk.update(names)
        if "xcolor" in names and "table" in (u.group(1) or ""): pk.update({"colortbl","array"})
    # class-loaded packages are unknown: stay conservative for beamer/amsart etc.
    loaded=closure(pk)|{cls}
    base=set(BASE.get(cls,BASE["article"]))
    local=set(x for t in DEFRE.findall(c) for x in t if x)
    body=c[m.end():]
    for cmd in sorted(set(re.findall(r"\\([A-Za-z]+)",body))):
        if cmd in base or cmd in local: continue
        full="\\"+cmd
        prov=CMD_PKG.get(full,set()); cl=CMD_CLS.get(full,set())
        if not prov and not cl: continue
        if prov&loaded or cl&loaded: continue
        # a class we do not model may provide it: skip when class unknown to graph/base
        if cls not in BASE: continue
        flags.append(("cmd",full))
    envl=set(x for t in ENVDEF.findall(c) if isinstance(t,tuple) for x in t if x)
    for e in sorted(set(re.findall(r"\\begin\{([A-Za-z*]+)\}",body))):
        if e in envl or e in ("document",) or e in BENV.get(cls,BENV["article"]): continue
        prov=ENV_PKG.get(e,set())
        if not prov or prov&loaded: continue
        if cls not in BASE: continue
        flags.append(("env",e))
    return flags
