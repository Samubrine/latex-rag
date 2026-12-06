import re,json,collections
import static_check_v2 as S
CONFLICT=[('algorithm','algorithm2e'),('algorithmic','algpseudocode')]
ORDER=[('amsmath','cleveref'),('hyperref','cleveref')]
def loaded_pk(code):
    pk=[]
    for u in re.finditer(r"\\(?:usepackage|RequirePackage)(?:\[[^\]]*\])?\{([^}]*)\}",S.clean(code)):
        pk+= [x.strip() for x in u.group(1).split(',')]
    return pk
def undefined_name(log,err):
    if 'Undefined control sequence' in err:
        m=re.search(r'^l\.\d+ .*?(\\[A-Za-z@]+)\s*$',log,re.M)
        if m: return ('cmd',m.group(1))
    m=re.search(r"Environment (\S+) undefined",err)
    if m: return ('env',m.group(1))
    return None
def facts(code,log,err):
    F=[]
    pk=loaded_pk(code); pkset=set(pk)
    names=set()
    u=undefined_name(log,err)
    if u: names.add(u)
    try: fl=S.check(code)
    except Exception: fl=[]
    for t,n in fl:
        if t in('cmd','env'): names.add((t,n))
    for t,n in sorted(names):
        if t=='cmd':
            p=sorted(S.CMD_PKG.get(n,())); c=sorted(S.CMD_CLS.get(n,()))
            if p: F.append(f"`{n}` is provided by package(s): {', '.join(p[:4])}" + (" (none of these is loaded)" if not (set(p)&S.closure(pkset)) else ""))
            c=[x for x in c if x!='LATEX_CORE'] if n!='\\chapter' else [x for x in c if x in ('book','report')]
            if n=='\\theHchapter': c=[]
            if c: F.append(f"`{n}` exists only in document class(es): {', '.join(c[:4])}")
        else:
            p=sorted(S.ENV_PKG.get(n,()))
            if p: F.append(f"environment `{n}` is provided by package(s): {', '.join(p[:4])}" + (" (none of these is loaded)" if not (set(p)&S.closure(pkset)) else ""))
    for a,b in CONFLICT:
        if a in pkset and b in pkset: F.append(f"packages `{a}` and `{b}` conflict when loaded together (compile-tested)")
    for a,b in ORDER:
        if a in pk and b in pk and pk.index(b)<pk.index(a): F.append(f"`{a}` must be loaded before `{b}` (compile-tested)")
    if not re.search(r'\\documentclass',code): F.append("the code has no \\documentclass; a complete document needs \\documentclass ... \\begin{document} ... \\end{document}")
    return F
