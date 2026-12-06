import json,glob,re,subprocess,tempfile,collections,shutil
from concurrent.futures import ThreadPoolExecutor
B='/mnt/user-data/uploads/LaTeX RAG/'
ids={json.loads(l)['id'] for l in open(B+'data/texpert/task_features.jsonl')}
st={}
for l in open(B+'data/texpert/compiled_texpert.jsonl'):
    d=json.loads(l); k=d['key'].split('|')
    if k[0]=='model_output': st[(k[1].lower(),k[3])]=d
rows=[]
for f in glob.glob(B+'data/texpert/extracted/texpert_results_*_part*.jsonl'):
    for l in open(f):
        d=json.loads(l)
        if d['id'] not in ids: continue
        s=st.get((d['model'].lower(),d['id']))
        if not s or s['status']=='ok': continue
        rows.append(d)
print('failing outputs on 245 tasks:',len(rows))
def comp(r):
    code=r['llm_latex_code']
    if not code or not code.strip(): return dict(r,ok=None,log='',err='empty')
    d=tempfile.mkdtemp(); open(d+'/t.tex','w').write(code)
    try:
        p=subprocess.run(['pdflatex','-interaction=nonstopmode','-halt-on-error','-no-shell-escape','t.tex'],cwd=d,capture_output=True,text=True,timeout=60,errors='replace'); out=p.stdout; ok=p.returncode==0
    except subprocess.TimeoutExpired: out='timeout';ok=False
    shutil.rmtree(d,ignore_errors=True)
    i=out.find('\n! ')
    excerpt=out[i+1:i+1+700] if i>=0 else out[-700:]
    m=re.search(r'^! (.*)$',out,re.M)
    env=bool(re.search(r"File `[^']+' not found|Unknown graphics extension|I can't find file",out))
    return dict(r,ok=ok,log=excerpt,err=(m.group(1) if m else ''),envmissing=env)
with ThreadPoolExecutor(8) as ex: res=list(ex.map(comp,rows))
json.dump(res,open('pop_all.json','w'))
c=collections.Counter('empty' if r['err']=='empty' else 'compiles_now' if r['ok'] else 'envmissing' if r['envmissing'] else 'eligible' for r in res)
print(c)
