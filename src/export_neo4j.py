#!/usr/bin/env python3
"""Export TeXGraph (graph_candidates_v3.jsonl) to Neo4j CSVs. usage: python export_neo4j.py <graph_v3.jsonl> <outdir>
Applies the known v3 fixes (\\chapter not in LATEX_CORE; \\theHchapter class edge dropped) and adds the
compile-mined conflict/load-order rules (notes/003-conflict-mining.md). ARG_SCHEMA is stored as a node property."""
import json,csv,sys,os,re,collections
src,out=sys.argv[1],sys.argv[2]; os.makedirs(out,exist_ok=True)
def neo4j_json(obj):
    # Escape \" and \\ as \u0022 and \u005c so Neo4j LOAD CSV (legacy_quote_escaping=true) preserves valid JSON.
    return re.sub(r'\\(.)', lambda m: r'\u005c' if m.group(1)=='\\' else (r'\u0022' if m.group(1)=='"' else m.group(0)), json.dumps(obj))
NT={'CMD':'Command','ENV':'Environment','PKG':'Package','CLS':'Class','CORE':'Core'}
nodes={}; args=collections.defaultdict(list)
def nid(t,name): return f"{t}:{name}"
def node(t,name,ev=None):
    k=nid(t,name)
    if k not in nodes: nodes[k]=dict(id=k,name=name,label=NT[t],evidence='')
    if ev and not nodes[k]['evidence']: nodes[k]['evidence']=f"{ev['file']}:{ev['line']}"
    return k
edges=collections.OrderedDict()
def edge(a,typ,b,cond,ev,source):
    k=(a,typ,b,json.dumps(cond,sort_keys=True))
    e=edges.setdefault(k,dict(start=a,type=typ,end=b,condition='' if cond is None else neo4j_json(cond),evidence=[],source=source))
    if ev: e['evidence'].append(f"{ev['file']}:{ev['line']}")
G=[json.loads(l) for l in open(src,encoding='utf-8')]
ENVS={g['id'] for g in G if g['type']=='NODE' and g['node_type']=='ENV'}
for g in G:
    if g['type']=='NODE': node(g['node_type'],g['id'],g.get('evidence'))
dropped=0
for g in G:
    if g['type']!='EDGE': continue
    t=g['edge_type']; s=g['src']; ev=g.get('evidence'); c=g.get('condition')
    st='ENV' if (g.get('src_type')=='ENV' or (not s.startswith('\\') and s in ENVS and t!='REQUIRES_DEP')) else ('PKG' if t=='REQUIRES_DEP' else 'CMD')
    if t=='ARG_SCHEMA':
        args[nid(st,s)].append(g.get('args')); node(st,s); continue
    if t=='REQUIRES_CLS':
        if s=='\\theHchapter' or (s=='\\chapter' and g['dst']=='LATEX_CORE'): dropped+=1; continue
        dt='CORE' if g['dst']=='LATEX_CORE' else 'CLS'
    elif t=='SCOPED_TO': dt='ENV'
    else: dt='PKG'
    edge(node(st,s),t,node(dt,g['dst']),c,ev,g.get('source','cwl'))
for a,b in [('algorithm','algorithm2e'),('algorithmic','algpseudocode')]:
    edge(node('PKG',a),'CONFLICTS_WITH',node('PKG',b),None,None,'compile-mined')
for a,b in [('amsmath','cleveref'),('hyperref','cleveref')]:
    edge(node('PKG',a),'LOAD_BEFORE',node('PKG',b),None,None,'compile-mined')
with open(f'{out}/nodes.csv','w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['id','name','label','evidence','arg_schemas'])
    for k,n in nodes.items(): w.writerow([k,n['name'],n['label'],n['evidence'],neo4j_json(args[k]) if args.get(k) else ''])
with open(f'{out}/edges.csv','w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['start','type','end','condition','evidence','source'])
    for e in edges.values(): w.writerow([e['start'],e['type'],e['end'],e['condition'],';'.join(e['evidence']),e['source']])
c=collections.Counter(n['label'] for n in nodes.values()); r=collections.Counter(e['type'] for e in edges.values())
print('nodes',len(nodes),dict(c)); print('relationships',len(edges),dict(r)); print('dropped known-bad class edges',dropped)
