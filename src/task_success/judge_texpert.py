"""TeXpert-protocol task-success judge (replicates knowledge-verse-ai/TeXpert core/result_parser.py).
Same system prompts, same user-prompt construction (including TeXpert's literal '\\SAMPLE' quirk), temperature 0.
Judge: TeXpert used gpt-4o; on a small budget use NanoGPT with deepseek-v3-0324 (default) or azure-gpt-4o-mini,
and report agreement with TeXpert's labels (calibration set) for whichever judge is used.
Usage (from the project folder):
  python src/task_success/judge_texpert.py --dry-run              # counts and token estimate, no API calls
  python src/task_success/judge_texpert.py --only calibration --limit 20   # smoke test
  python src/task_success/judge_texpert.py                        # full queue, resumable
Key: OPENAI_API_KEY env var, or --env-file (default ..\\openai.env) containing OPENAI_API_KEY=... . The key is never printed.
Output: runs/task_success/judge_gpt4o.jsonl (one row per qid; re-running skips finished qids)."""
import argparse,ast,json,os,re,sys,time,threading,urllib.request,urllib.error
API_BASE=os.environ.get('TS_API_BASE','https://api.openai.com/v1')
from concurrent.futures import ThreadPoolExecutor
ERRS=r'''Check each and every line and command with utmost care for the following types of errors:
1. Capability Error: The LLM fails or denies to provide a valid response or says the task is out of its capability.
Examples:
LLM responds with: "Sorry, I cannot…"
LLM does not include any code in response at all.

2. Syntax Error: The code does not follow valid LaTeX syntax.
Examples:
Missing closing braces.
Unescaped special characters.

3. Logical Error: The code does not fulfill all requirements as given in the task instructions.
Examples:
Table headers omitted when explicitly requested.
Missing components or incorrect logic in the code.

4. Package Error: Necessary LaTeX packages for the code are missing, or commands used are incompatible with the document type.
Examples:
Using \includegraphics without importing the graphicx package.
Using \chapter in a document class that does not support chapters.

5. Formatting Errors: Errors in layout, alignment, spacing, or referencing. But, make sure to ignore errors where the LaTeX code is missing the 'references.bib' file, it is not needed anywhere!
Examples:
Misaligned tables with inconsistent column widths.
Using custom references like \ref{sec:1} without defining \label{sec:1}.

'''
TAIL=r'''YOUR TASK:
Evaluate the %s for errors of the above types. If no errors are present, return 'error' as 'No' in below format.
Provide your evaluation only and only in the following Python dictionary format:
```
{
    "error": "Yes" or "No",
    "error_types": list of error types if error is 'Yes', else empty list,
    "description": "description of error(s) encountered if error is 'Yes', else empty string"
}
```
Return only this dictionary as the output. Make sure the output is parseable using Python's ast.literal_eval function.
'''
SYS_HARD=r'''You are a judge tasked with evaluating the given GENERATED LATEX CODE against the TASK INSTRUCTIONS. 
You are also provided a SAMPLE LATEX CODE that has been verified to meet each and every requirement from TASK INSTRUCTIONS for your reference.
Analyze the GENERATED LATEX CODE thoroughly to determine if it satisfies the instructions completely and without errors. Use the SAMPLE LATEX CODE only as a reference to identify any discrepancies, as there can be multiple ways to achieve TASK INSTRUCTIONS.
'''+ERRS+TAIL%'GENERATED LATEX CODE'
SYS_SA=r'''You are a judge tasked with evaluating the given LATEX CODE against the TASK INSTRUCTIONS. 
Analyze the LaTeX code thoroughly to determine if it satisfies the instructions completely and without errors. 
'''+ERRS+TAIL%'LATEX CODE'
def build(q):
    task="TASK INSTRUCTIONS: "+q['instruction']
    if q['cls']=='Hard':
        return SYS_HARD, task+"\\SAMPLE LATEX CODE: \n"+q['reference']+"\nGENERATED LATEX CODE: \n"+q['code']
    return SYS_SA, task+"\nLATEX CODE: \n"+q['code']
def parse(txt):
    t=txt.strip()
    if t.startswith('```'): t=re.sub(r'^```(python)?','',t).replace('```','').strip()
    try: d=ast.literal_eval(t)
    except Exception:
        try: d=json.loads(t)
        except Exception:
            m=re.search(r'"error"\s*:\s*"(Yes|No)"',t); d={'error':m.group(1)} if m else None
    return d
def key(path,var='OPENAI_API_KEY'):
    k=os.environ.get(var)
    if k: return k
    if os.path.exists(path):
        for line in open(path,encoding='utf-8'):
            if line.strip().startswith(var):
                return line.split('=',1)[1].strip().strip('"').strip("'")
    sys.exit('No '+var+' in environment or '+path)
def call(k,model,sysp,userp,stop=None):
    body=json.dumps({'model':model,'temperature':0.0,'messages':[{'role':'system','content':sysp},{'role':'user','content':userp}]}).encode()
    for attempt in range(6):
        req=urllib.request.Request(API_BASE+'/chat/completions',data=body,headers={'Authorization':'Bearer '+k,'Content-Type':'application/json'})
        try:
            with urllib.request.urlopen(req,timeout=120) as r: return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (429,500,502,503,504):
                if stop is not None and stop.is_set(): raise RuntimeError('stopped')
                time.sleep(2**attempt*3); continue
            raise RuntimeError(f'HTTP {e.code}: {e.read()[:300]!r}')
        except (urllib.error.URLError,TimeoutError): time.sleep(2**attempt*3)
    raise RuntimeError('gave up after retries')
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--queue',default='runs/task_success/judge_inputs.jsonl')
    ap.add_argument('--out',default='runs/task_success/judge_gpt4o.jsonl')
    ap.add_argument('--provider',choices=['nanogpt','openai'],default='nanogpt')
    ap.add_argument('--env-file',default=None,help='default ..\\nanogpt.env or ..\\openai.env')
    ap.add_argument('--model',default='deepseek-v3-0324'); ap.add_argument('--workers',type=int,default=4)
    ap.add_argument('--only',default=None,help='experiment to run: calibration, pilot3, e1, e4')
    ap.add_argument('--limit',type=int,default=None); ap.add_argument('--dry-run',action='store_true')
    a=ap.parse_args()
    global API_BASE
    var='NANOGPT_API_KEY' if a.provider=='nanogpt' else 'OPENAI_API_KEY'
    if a.env_file is None: a.env_file=os.path.join('..',a.provider+'.env')
    if 'TS_API_BASE' not in os.environ: API_BASE='https://nano-gpt.com/api/v1' if a.provider=='nanogpt' else 'https://api.openai.com/v1'
    if a.out=='runs/task_success/judge_gpt4o.jsonl' and a.model!='gpt-4o':
        a.out='runs/task_success/judge_'+''.join(c if c.isalnum() else '-' for c in a.model.lower()).strip('-')+'.jsonl'
    Q=[json.loads(l) for l in open(a.queue,encoding='utf-8')]
    if a.only: Q=[q for q in Q if q['experiment']==a.only]
    done=set()
    if os.path.exists(a.out): done={json.loads(l)['qid'] for l in open(a.out,encoding='utf-8') if l.strip()}
    todo=[q for q in Q if q['qid'] not in done][:a.limit]
    est=sum(len(build(q)[0])+len(build(q)[1]) for q in todo)/4
    print(f'{len(Q)} in queue, {len(done & {q["qid"] for q in Q})} done, {len(todo)} to run, ~{est/1e6:.2f}M input tokens')
    if a.dry_run or not todo: return
    k=key(a.env_file,var); os.makedirs(os.path.dirname(a.out),exist_ok=True); lock=threading.Lock(); n=[0]
    def work(q):
        row=dict(qid=q['qid'],judge_model=a.model,ts=time.strftime('%Y-%m-%dT%H:%M:%S'))
        if not q['code']:
            row.update(success=False,error_types=['Capability Error'],description='no LaTeX code in response',raw='',usage={})
        else:
            sysp,userp=build(q)
            try:
                r=call(k,a.model,sysp,userp); txt=r['choices'][0]['message']['content']; d=parse(txt)
                row.update(raw=txt,usage=r.get('usage',{}),served_model=r.get('model'))
                if d is None: row.update(success=None,parse_error=True)
                else: row.update(success=str(d.get('error','')).strip().lower()=='no',error_types=d.get('error_types',[]),description=d.get('description',''))
            except Exception as e:
                print('FAILED',q['qid'],str(e)[:200]); return
        with lock:
            with open(a.out,'a',encoding='utf-8') as f: f.write(json.dumps(row,ensure_ascii=False)+'\n')
            n[0]+=1
            if n[0]%50==0: print(n[0],'/',len(todo))
    with ThreadPoolExecutor(a.workers) as ex: list(ex.map(work,todo))
    print('finished',n[0])
if __name__=='__main__': main()
