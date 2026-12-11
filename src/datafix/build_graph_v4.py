"""Build data/graph_candidates_v4.jsonl from v3 (test-set verification, 2026-12-11).

Fix 1, kernel redefinitions: a command that the LaTeX kernel or the standard classes define
(REQUIRES_CLS LATEX_CORE) is not "provided by" a package that only redefines it, e.g.
\\appendix -> appendix. Those REQUIRES_PKG edges get condition "kernel_redefinition", so tools
that skip conditioned edges (static_check_v2, pilot3/hints) no longer emit them as facts.
Only commands are touched (environments such as pmatrix keep their package edges).

Fix 2, scoped commands: a REQUIRES_PKG edge whose command is SCOPED_TO a context in the same
package gets condition "scoped:<context>". \\degree from siunitx works only inside \\unit/\\qty,
so a plain $\\degree$ is not fixed by loading siunitx (checked under TL2023).

Fix 3: add gensymb as the provider of text/math \\degree (checked: gensymb.sty defines it and
$20\\degree$C compiles under TL2023). gensymb.cwl is not in data/cwl, so the evidence is the .sty.
usage: python3 src/datafix/build_graph_v4.py
"""
import json
from collections import Counter
SRC, DST = 'data/graph_candidates_v3.jsonl', 'data/graph_candidates_v4.jsonl'
G = [json.loads(l) for l in open(SRC, encoding='utf-8')]
core = {g['src'] for g in G if g['type'] == 'EDGE' and g['edge_type'] == 'REQUIRES_CLS' and g['dst'] == 'LATEX_CORE'}
scoped = {}
for g in G:
    if g['type'] == 'EDGE' and g['edge_type'] == 'SCOPED_TO':
        scoped.setdefault((g['src'], g['evidence']['file']), g['dst'])
n = Counter()
for g in G:
    if g['type'] != 'EDGE' or g['edge_type'] != 'REQUIRES_PKG' or g.get('condition') is not None:
        continue
    s = g['src']
    if s.startswith('\\') and s in core and s != '\\end':
        g['condition'] = 'kernel_redefinition'; g['v4_note'] = 'defined by the kernel/standard classes; the package only redefines it'; n['kernel_redefinition'] += 1
    elif s == '\\degree' and (s, g['evidence']['file']) in scoped:
        ctx = scoped[(s, g['evidence']['file'])]
        g['condition'] = f'scoped:{ctx}'; g['v4_note'] = f'only defined inside the {ctx} context of this package'; n['scoped'] += 1
G.append({'type': 'NODE', 'node_type': 'PKG', 'id': 'gensymb', 'condition': None, 'evidence': {'file': 'gensymb.sty (TeX Live 2023)', 'line': 62}, 'source': 'sty-manual', 'v4_note': 'added in v4'})
G.append({'type': 'EDGE', 'edge_type': 'REQUIRES_PKG', 'src': '\\degree', 'src_type': 'CMD', 'dst': 'gensymb', 'condition': None, 'evidence': {'file': 'gensymb.sty (TeX Live 2023)', 'line': 62}, 'source': 'sty-manual', 'v4_note': 'added in v4; compile-checked'})
with open(DST, 'w', encoding='utf-8', newline='\n') as f:
    for g in G: f.write(json.dumps(g, ensure_ascii=False) + '\n')
print(dict(n), '+1 node, +1 edge ->', DST, len(G), 'records')
