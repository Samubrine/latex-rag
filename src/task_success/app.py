"""Task Success Console: a local browser interface for the TeXpert-protocol judge.
Double-click "Task Success Console.bat" in the project folder (or run: python src/task_success/app.py).
Standard library only. Listens on 127.0.0.1; every API call needs the per-launch token in the URL it opens.
The API key is read from NANOGPT_API_KEY / OPENAI_API_KEY or ..\\nanogpt.env / ..\\openai.env, or pasted for this
session only. It is never shown, logged or written to disk by this app."""
import json, os, sys, time, threading, secrets, webbrowser, collections, random, math, csv, io, urllib.request, urllib.error
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import judge_texpert as J

DATA = os.path.join(ROOT, 'runs', 'task_success')
QUEUE = os.path.join(DATA, 'judge_inputs.jsonl')
PROVIDERS = {
    'nanogpt': dict(label='NanoGPT', base='https://nano-gpt.com/api/v1', env='NANOGPT_API_KEY', envfile=os.path.join(ROOT, '..', 'nanogpt.env')),
    'openai': dict(label='OpenAI', base='https://api.openai.com/v1', env='OPENAI_API_KEY', envfile=os.path.join(ROOT, '..', 'openai.env')),
}
PRESETS = {  # NanoGPT list prices per 1M tokens (input, output) as listed Dec 2026; check before running
    'deepseek-v3-0324': (0.25, 0.70), 'azure-gpt-4o-mini': (0.15, 0.59), 'gpt-4o-mini': (0.15, 0.60), 'gpt-4o': (2.50, 10.00)}
def slug(m): return ''.join(c if c.isalnum() else '-' for c in m.lower()).strip('-')
def out_path(model=None):
    m = model or STATE['model']
    return os.path.join(DATA, 'judge_gpt4o.jsonl' if m == 'gpt-4o' else f'judge_{slug(m)}.jsonl')
FLAGS = os.path.join(DATA, 'compile_flags.json')
REVIEW = os.path.join(DATA, 'human_review.jsonl')
TOKEN = secrets.token_urlsafe(24)
EXP_ORDER = ['calibration', 'pilot3', 'e1', 'e4']
EXP_LABEL = {'calibration': 'Judge check (published TeXpert outputs)', 'pilot3': 'Pilot 3 repair (qwen + Hydrogen)',
             'e1': 'E1 multi-round repair (qwen)', 'e4': 'E4 edge dropout (qwen)'}

# ---------------- data ----------------
def load_queue():
    return [json.loads(l) for l in open(QUEUE, encoding='utf-8') if l.strip()]
Q = load_queue(); QI = {q['qid']: q for q in Q}
FILE_LOCK = threading.Lock()

def read_jsonl(path):
    if not os.path.exists(path): return []
    rows = []
    with open(path, encoding='utf-8') as f:
        for l in f:
            if l.strip():
                try: rows.append(json.loads(l))
                except Exception: pass
    return rows

def judgments():
    j = {}
    for r in read_jsonl(out_path()): j[r['qid']] = r      # later rows win; one file per judge model
    return j

def reviews():
    rv = {}
    for r in read_jsonl(REVIEW): rv[r['qid']] = r
    return {k: v for k, v in rv.items() if v['verdict'] != 'clear'}

def prov(): return PROVIDERS[STATE['provider']]
def envfile(): return os.environ.get('TS_ENV_FILE', prov()['envfile'])
def _from_file():
    p = envfile()
    if os.path.exists(p):
        for line in open(p, encoding='utf-8'):
            if line.strip().startswith(prov()['env']) and '=' in line:
                return line.split('=', 1)[1].strip().strip('"').strip("'")
    return None
def key_source():
    if STATE['session_key']: return 'pasted for this session'
    if os.environ.get(prov()['env']): return prov()['env'] + ' environment variable'
    if _from_file(): return os.path.abspath(envfile())
    return None
def get_key():
    return STATE['session_key'] or os.environ.get(prov()['env']) or _from_file()

# ---------------- run state ----------------
STATE = dict(running=False, stop=threading.Event(), done=0, total=0, failed=0, started=None, log=collections.deque(maxlen=200),
             session_key=None, tokens_in=0, tokens_out=0, model=os.environ.get('TS_MODEL', 'deepseek-v3-0324'), provider=os.environ.get('TS_PROVIDER', 'nanogpt'))

def log(msg):
    STATE['log'].appendleft(time.strftime('%H:%M:%S ') + msg)

def todo_items(experiments, limit=None, retry_parse=True):
    j = judgments()
    def finished(q):
        r = j.get(q['qid'])
        return r is not None and (r.get('success') is not None or not retry_parse)
    items = [q for q in Q if q['experiment'] in experiments and not finished(q)]
    items.sort(key=lambda q: EXP_ORDER.index(q['experiment']))
    return items[:limit] if limit else items

def estimate(items):
    tin = sum((len(J.build(q)[0]) + len(J.build(q)[1])) / 4 for q in items if q['code'])
    return int(tin), 90 * sum(1 for q in items if q['code'])

def run_worker(items, model, workers):
    k = get_key(); outp = out_path(model)
    J.API_BASE = os.environ.get('TS_API_BASE', prov()['base'])
    STATE.update(running=True, done=0, total=len(items), failed=0, started=time.time(), model=model)
    STATE['stop'].clear()
    log(f'started: {len(items)} items, judge {model} via {prov()["label"]}, {workers} workers')
    def work(q):
        if STATE['stop'].is_set(): return
        row = dict(qid=q['qid'], judge_model=model, ts=time.strftime('%Y-%m-%dT%H:%M:%S'), source='console')
        if not q['code']:
            row.update(success=False, error_types=['Capability Error'], description='no LaTeX code in response', raw='', usage={})
        else:
            sysp, userp = J.build(q)
            try:
                r = J.call(k, model, sysp, userp, stop=STATE['stop'])
                txt = r['choices'][0]['message']['content']; d = J.parse(txt); u = r.get('usage', {}) or {}
                row.update(raw=txt, usage=u, served_model=r.get('model'))
                STATE['tokens_in'] += u.get('prompt_tokens', 0); STATE['tokens_out'] += u.get('completion_tokens', 0)
                if d is None: row.update(success=None, parse_error=True); log('could not parse judge reply: ' + q['qid'])
                else: row.update(success=str(d.get('error', '')).strip().lower() == 'no', error_types=d.get('error_types', []), description=d.get('description', ''))
            except Exception as e:
                STATE['failed'] += 1; log(f'FAILED {q["qid"]}: {str(e)[:160]}')
                if 'HTTP 401' in str(e) or 'HTTP 403' in str(e):
                    STATE['stop'].set(); log('stopping: the API key was rejected')
                return
        with FILE_LOCK:
            os.makedirs(DATA, exist_ok=True)
            with open(outp, 'a', encoding='utf-8') as f: f.write(json.dumps(row, ensure_ascii=False) + '\n')
        STATE['done'] += 1
    try:
        with ThreadPoolExecutor(workers) as ex: list(ex.map(work, items))
    finally:
        STATE['running'] = False
        log(('stopped' if STATE['stop'].is_set() else 'finished') + f': {STATE["done"]} judged, {STATE["failed"]} failed')

# ---------------- statistics ----------------
def _bcdf(k, n, p):
    if p <= 0: return 1.0
    if p >= 1: return 0.0 if k < n else 1.0
    s = 0.0
    for i in range(k + 1):
        s += math.exp(math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * math.log(p) + (n - i) * math.log(1 - p))
    return min(1.0, s)
def clopper(k, n, a=0.05):
    if n == 0: return (0, 1)
    def solve(f):
        lo, hi = 0.0, 1.0
        for _ in range(60):
            mid = (lo + hi) / 2
            if f(mid): lo = mid
            else: hi = mid
        return (lo + hi) / 2
    lo = 0.0 if k == 0 else solve(lambda p: 1 - _bcdf(k - 1, n, p) < a / 2)
    hi = 1.0 if k == n else solve(lambda p: _bcdf(k, n, p) > a / 2)
    return lo, hi
def mcnemar(b, c):
    n = b + c
    return 1.0 if n == 0 else min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)
def kappa(y, p):
    n = len(y); po = sum(a == b for a, b in zip(y, p)) / n; py = sum(y) / n; pp = sum(p) / n
    pe = py * pp + (1 - py) * (1 - pp); return ((po - pe) / (1 - pe) if pe < 1 else 1.0), po
def boot(a, b, B=4000, seed=1):
    r = random.Random(seed); n = len(a); d = []
    for _ in range(B):
        idx = [r.randrange(n) for _ in range(n)]; d.append(sum(a[i] - b[i] for i in idx) / n)
    d.sort(); return d[int(.025 * B)], d[int(.975 * B)]

def verdicts(use_review):
    j = judgments(); rv = reviews() if use_review else {}
    v = {}
    for qid, r in j.items():
        if r.get('success') is not None: v[qid] = r['success']
    for qid, r in rv.items():
        if r['verdict'] in ('success', 'fail'): v[qid] = r['verdict'] == 'success'
    return v

TASKSETS = {'all': lambda q: True, 'verified': lambda q: q.get('ref_verdict') == 'OK', 'problem': lambda q: q.get('ref_verdict') in ('Problem', 'Unsure'),
            'facts_ok': lambda q: q.get('facts_verdict') == 'OK', 'facts_problem': lambda q: q.get('facts_verdict') == 'Problem'}

def analyze(use_review=True, taskset='all'):
    keep = TASKSETS.get(taskset, TASKSETS['all'])
    v = verdicts(use_review); comp = json.load(open(FLAGS)) if os.path.exists(FLAGS) else {}
    vj = verdicts(False)   # judge validity always uses the judge's own verdicts: overrides would make it circular
    res = dict(judged=sum(1 for q in Q if q['qid'] in v), total=len(Q), validity=[], arms=[], pairs=[])
    cal = [q for q in Q if q['experiment'] == 'calibration' and q['qid'] in vj and keep(q)]
    subsets = [('All checked items', cal),
               ('Excluding GPT-4o / 4o-mini outputs', [q for q in cal if q['gen_model'] not in ('GPT-4o', 'GPT-4o-mini')]),
               ('Pilot-3 inputs only', [q for q in cal if '|P3_' in q['qid']])] + [(c, [q for q in cal if q['cls'] == c]) for c in ('Simple', 'Average', 'Hard')]
    for name, sub in subsets:
        if len(sub) < 2: continue
        y = [q['texpert_label'] == 'Success' for q in sub]; p = [vj[q['qid']] for q in sub]; k, a = kappa(y, p)
        res['validity'].append(dict(subset=name, n=len(sub), kappa=round(k, 3), agreement=round(a, 3),
                                    texpert_rate=round(sum(y) / len(y), 3), judge_rate=round(sum(p) / len(p), 3)))
    groups = collections.defaultdict(dict)
    for q in Q:
        if q['experiment'] == 'calibration' or q['qid'] not in v or not keep(q): continue
        groups[(q['experiment'], q['gen_model'])].setdefault(q['arm'], {})[q['qid'].split('|')[-1]] = (v[q['qid']], comp.get(q['qid']))
    for (exp, m), arms in sorted(groups.items(), key=lambda x: (EXP_ORDER.index(x[0][0]), x[0][1])):
        for a, d in sorted(arms.items()):
            k = sum(s for s, _ in d.values()); n = len(d); lo, hi = clopper(k, n)
            st = [s and c for s, c in d.values() if c is not None]
            res['arms'].append(dict(experiment=exp, model=m, arm=a, n=n, success=round(k / n, 4), ci_lo=round(lo, 4), ci_hi=round(hi, 4),
                                    strict=(round(sum(st) / len(st), 4) if st else None), expected=sum(1 for q in Q if q['experiment'] == exp and q['gen_model'] == m and q['arm'] == a and keep(q))))
        for ga in [a for a in arms if 'GRAPH' in a]:
            for ba in [a for a in arms if a != ga and not a.startswith('E4')]:
                common = sorted(set(arms[ga]) & set(arms[ba]))
                if len(common) < 5: continue
                x = [int(arms[ga][t][0]) for t in common]; y = [int(arms[ba][t][0]) for t in common]
                b = sum(1 for i, jj in zip(x, y) if i > jj); c = sum(1 for i, jj in zip(x, y) if i < jj); lo, hi = boot(x, y)
                res['pairs'].append(dict(experiment=exp, model=m, graph_arm=ga, baseline=ba, n=len(common),
                                         diff_pp=round((sum(x) - sum(y)) / len(common) * 100, 1), ci=[round(lo * 100, 1), round(hi * 100, 1)],
                                         discordant=[b, c], p=round(mcnemar(b, c), 4)))
    return res

def export():
    os.makedirs(DATA, exist_ok=True)
    stamp = slug(STATE['model']) + '_' + time.strftime('%Y%m%d-%H%M')
    out = {}
    for tag, use, ts in (('judge_only', False, 'all'), ('with_human_review', True, 'all'), ('verified_tasks_with_review', True, 'verified')):
        r = analyze(use, ts); path = os.path.join(DATA, f'task_success_{tag}_{stamp}.csv')
        with open(path, 'w', newline='', encoding='utf-8') as f:
            w = csv.writer(f); w.writerow(['table', 'experiment', 'model', 'arm/subset', 'n', 'value', 'ci_lo', 'ci_hi', 'strict', 'extra'])
            for x in r['validity']: w.writerow(['judge_validity', '', '', x['subset'], x['n'], x['kappa'], '', '', '', f"agreement={x['agreement']}"])
            for x in r['arms']: w.writerow(['task_success', x['experiment'], x['model'], x['arm'], x['n'], x['success'], x['ci_lo'], x['ci_hi'], x['strict'], ''])
            for x in r['pairs']: w.writerow(['paired', x['experiment'], x['model'], f"{x['graph_arm']} vs {x['baseline']}", x['n'], x['diff_pp'], x['ci'][0], x['ci'][1], '', f"discordant={x['discordant']} p={x['p']}"])
        out[tag] = path
    return out

# ---------------- items for review ----------------
def item_rows(exp, arm, flt, offset, limit=50):
    j = judgments(); rv = reviews(); rows = []
    for q in Q:
        if exp and q['experiment'] != exp: continue
        if arm and q['arm'] != arm: continue
        r = j.get(q['qid']); s = r.get('success') if r else None; h = rv.get(q['qid'])
        lab = q.get('texpert_label')
        dis = lab is not None and s is not None and (lab == 'Success') != s
        if flt == 'disagree' and not dis: continue
        if flt == 'fail' and s is not False: continue
        if flt == 'success' and s is not True: continue
        if flt == 'unjudged' and r is not None and s is not None: continue
        if flt == 'reviewed' and not h: continue
        if flt == 'unreviewed' and (h or s is None): continue
        rows.append(dict(qid=q['qid'], experiment=q['experiment'], model=q['gen_model'], arm=q['arm'], task=q['task'], cls=q['cls'],
                         judge=('—' if r is None else 'parse error' if s is None else 'success' if s else 'fail'), ref=q.get('ref_verdict'),
                         texpert=lab, disagree=dis, review=(h['verdict'] if h else None)))
    return dict(total=len(rows), rows=rows[offset:offset + limit])

def item_detail(qid):
    q = QI[qid]; r = judgments().get(qid); h = reviews().get(qid)
    return dict(item=q, judgment=({k: r.get(k) for k in ('success', 'error_types', 'description', 'raw', 'served_model', 'ts')} if r else None), review=h)

def add_review(qid, verdict, note, reviewer):
    if qid not in QI or verdict not in ('success', 'fail', 'agree', 'clear'): raise ValueError('bad review')
    row = dict(qid=qid, verdict=verdict, note=note[:2000], reviewer=reviewer[:80], ts=time.strftime('%Y-%m-%dT%H:%M:%S'))
    with FILE_LOCK:
        os.makedirs(DATA, exist_ok=True)
        with open(REVIEW, 'a', encoding='utf-8') as f: f.write(json.dumps(row, ensure_ascii=False) + '\n')
    return row

# ---------------- HTTP ----------------
def status():
    j = judgments(); per = collections.OrderedDict()
    for e in EXP_ORDER:
        items = [q for q in Q if q['experiment'] == e]
        d = sum(1 for q in items if q['qid'] in j and j[q['qid']].get('success') is not None)
        per[e] = dict(label=EXP_LABEL[e], total=len(items), done=d)
    used_in = sum((r.get('usage') or {}).get('prompt_tokens', 0) for r in j.values())
    used_out = sum((r.get('usage') or {}).get('completion_tokens', 0) for r in j.values())
    el = (time.time() - STATE['started']) if STATE['started'] else 0
    return dict(key=key_source(), envfile=os.path.abspath(envfile()), keyvar=prov()['env'], provider=STATE['provider'], providers={k: v['label'] for k, v in PROVIDERS.items()},
                model=STATE['model'], judge_file=os.path.relpath(out_path(), ROOT), presets=PRESETS, project=ROOT, experiments=per, running=STATE['running'],
                stopping=STATE['stop'].is_set() and STATE['running'], done=STATE['done'], total=STATE['total'], failed=STATE['failed'],
                elapsed=int(el), log=list(STATE['log'])[:60], used_in=used_in, used_out=used_out, reviews=len(reviews()),
                parse_errors=sum(1 for r in j.values() if r.get('success') is None))

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, code, body, ctype='application/json'):
        b = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code); self.send_header('Content-Type', ctype); self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def _ok_host(self):
        h = (self.headers.get('Host') or '').split(':')[0]
        return h in ('127.0.0.1', 'localhost')
    def _auth(self):
        return self._ok_host() and secrets.compare_digest(self.headers.get('X-Token', ''), TOKEN)
    def do_GET(self):
        u = urlparse(self.path); qs = {k: v[0] for k, v in parse_qs(u.query).items()}
        if not self._ok_host(): return self._send(403, {'error': 'bad host'})
        if u.path == '/':
            return self._send(200, PAGE.encode(), 'text/html; charset=utf-8')
        if not self._auth(): return self._send(403, {'error': 'missing token: open the console from the link it printed'})
        try:
            if u.path == '/api/status': return self._send(200, status())
            if u.path == '/api/results': return self._send(200, analyze(qs.get('review', '1') == '1', qs.get('taskset', 'all')))
            if u.path == '/api/items': return self._send(200, item_rows(qs.get('experiment'), qs.get('arm'), qs.get('filter', 'all'), int(qs.get('offset', 0))))
            if u.path == '/api/item': return self._send(200, item_detail(qs['qid']))
            if u.path == '/api/arms': return self._send(200, sorted({q['arm'] for q in Q if not qs.get('experiment') or q['experiment'] == qs['experiment']}))
        except Exception as e:
            return self._send(500, {'error': str(e)})
        self._send(404, {'error': 'not found'})
    def do_POST(self):
        if not self._auth(): return self._send(403, {'error': 'missing token'})
        n = int(self.headers.get('Content-Length', 0)); body = json.loads(self.rfile.read(n) or b'{}')
        p = urlparse(self.path).path
        try:
            if p == '/api/key':
                k = (body.get('key') or '').strip(); STATE['session_key'] = k or None
                return self._send(200, {'key': key_source()})
            if p == '/api/settings':
                if STATE['running']: return self._send(409, {'error': 'stop the run before changing the judge'})
                if body.get('provider') in PROVIDERS and body['provider'] != STATE['provider']:
                    STATE['provider'] = body['provider']; STATE['session_key'] = None
                if body.get('model'): STATE['model'] = body['model'].strip()
                return self._send(200, status())
            if p == '/api/check':
                k = get_key()
                if not k: return self._send(400, {'error': 'No API key found yet.'})
                base = os.environ.get('TS_API_BASE', prov()['base'])
                try:
                    req = urllib.request.Request(base + '/models', headers={'Authorization': 'Bearer ' + k})
                    with urllib.request.urlopen(req, timeout=30) as r: data = json.load(r)
                    ids = [m.get('id') for m in data.get('data', [])]
                    found = STATE['model'] in ids
                    near = [i for i in ids if STATE['model'].split('-')[0].lower() in (i or '').lower()][:12]
                    return self._send(200, {'ok': True, 'models': len(ids), 'found': found, 'similar': near})
                except urllib.error.HTTPError as e:
                    return self._send(200, {'ok': False, 'error': f'HTTP {e.code} from {base}/models' + (' (key rejected)' if e.code in (401, 403) else '')})
                except Exception as e:
                    return self._send(200, {'ok': False, 'error': str(e)[:200]})
            if p == '/api/estimate':
                items = todo_items(body.get('experiments') or [], body.get('limit') or None)
                tin, tout = estimate(items)
                cost = tin / 1e6 * float(body.get('price_in', 2.5)) + tout / 1e6 * float(body.get('price_out', 10))
                return self._send(200, dict(n=len(items), no_code=sum(1 for q in items if not q['code']), tokens_in=tin, tokens_out=tout, cost=round(cost, 2)))
            if p == '/api/run':
                if STATE['running']: return self._send(409, {'error': 'a run is already going'})
                if not get_key(): return self._send(400, {'error': 'No API key found. Paste one in Setup, or add ' + prov()['env'] + ' to ' + os.path.abspath(envfile())})
                if not body.get('confirmed'): return self._send(400, {'error': 'confirm the estimate first'})
                items = todo_items(body.get('experiments') or [], body.get('limit') or None)
                if not items: return self._send(400, {'error': 'nothing left to judge in the selected experiments'})
                model = STATE['model']; workers = max(1, min(8, int(body.get('workers', 4))))
                threading.Thread(target=run_worker, args=(items, model, workers), daemon=True).start()
                return self._send(200, {'started': len(items)})
            if p == '/api/stop':
                STATE['stop'].set(); log('stop requested: finishing calls already in flight'); return self._send(200, {'ok': True})
            if p == '/api/review':
                return self._send(200, add_review(body['qid'], body['verdict'], body.get('note', ''), body.get('reviewer', '')))
            if p == '/api/export':
                return self._send(200, export())
        except Exception as e:
            return self._send(500, {'error': str(e)})
        self._send(404, {'error': 'not found'})

PAGE = r'''<!doctype html><html><head><meta charset="utf-8"><title>Task Success Console</title>
<style>
:root{--ink:#1d2433;--mut:#5b6478;--line:#d9dde5;--bg:#f6f7f9;--acc:#2456c9;--ok:#1f7a3f;--bad:#b3261e;--warn:#8a5a00}
*{box-sizing:border-box}body{margin:0;font:14px/1.45 system-ui,Segoe UI,Arial,sans-serif;color:var(--ink);background:var(--bg)}
header{background:#fff;border-bottom:1px solid var(--line);padding:14px 24px;display:flex;align-items:baseline;gap:16px}
header h1{font-size:18px;margin:0}header span{color:var(--mut)}
nav{display:flex;gap:4px;padding:0 24px;background:#fff;border-bottom:1px solid var(--line)}
nav button{border:0;background:none;padding:10px 14px;font:inherit;color:var(--mut);border-bottom:2px solid transparent;cursor:pointer}
nav button.on{color:var(--ink);border-color:var(--acc);font-weight:600}
main{padding:20px 24px;max-width:1200px}section{display:none}section.on{display:block}
.card{background:#fff;border:1px solid var(--line);border-radius:8px;padding:16px;margin-bottom:16px}
.card h2{font-size:15px;margin:0 0 10px}p.help{color:var(--mut);margin:4px 0 12px}
label{display:inline-flex;align-items:center;gap:6px;margin-right:14px}
input[type=text],input[type=password],input[type=number],select,textarea{font:inherit;padding:6px 8px;border:1px solid var(--line);border-radius:6px;background:#fff}
button.b{font:inherit;padding:7px 14px;border-radius:6px;border:1px solid var(--acc);background:var(--acc);color:#fff;cursor:pointer}
button.s{font:inherit;padding:7px 14px;border-radius:6px;border:1px solid var(--line);background:#fff;color:var(--ink);cursor:pointer}
button:disabled{opacity:.5;cursor:default}
table{border-collapse:collapse;width:100%}th,td{text-align:left;padding:6px 8px;border-bottom:1px solid var(--line);vertical-align:top}
th{font-weight:600;color:var(--mut);font-size:12px;text-transform:uppercase;letter-spacing:.03em}td.n{text-align:right;font-variant-numeric:tabular-nums}
.pill{display:inline-block;padding:1px 8px;border-radius:10px;font-size:12px;background:#eef1f6}.ok{color:var(--ok)}.bad{color:var(--bad)}.warn{color:var(--warn)}
.bar{height:10px;background:#e6e9ef;border-radius:5px;overflow:hidden}.bar>div{height:100%;background:var(--acc)}
pre{background:#f3f4f7;border:1px solid var(--line);border-radius:6px;padding:10px;white-space:pre-wrap;max-height:380px;overflow:auto;font:12px/1.4 Consolas,monospace;margin:4px 0 10px}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:16px}.log{font:12px/1.5 Consolas,monospace;max-height:220px;overflow:auto;color:var(--mut)}
tr.click{cursor:pointer}tr.click:hover{background:#f3f6fd}tr.sel{background:#e8eefc}
.note{background:#fff8e6;border:1px solid #f0d9a0;border-radius:6px;padding:8px 10px;margin:8px 0}
</style></head><body>
<header><h1>Task Success Console</h1><span>TeXpert-protocol judge</span></header>
<nav><button data-t="setup" class="on">1 · Setup</button><button data-t="run">2 · Run judge</button><button data-t="results">3 · Results</button><button data-t="review">4 · Review</button></nav>
<main>
<section id="setup" class="on">
 <div class="card"><h2>What this does</h2>
 <p class="help">Each output is checked against its original TeXpert instruction by an LLM judge using TeXpert's own judge prompts (copied exactly from their code), at temperature 0. An output counts as a success when the judge finds no error. "Strict" success also requires the code to compile under pdflatex (TeX Live 2023).</p>
 <p class="help">Work is saved after every judged item, so you can stop and come back at any time. Each judge model keeps its own results file, so verdicts from different judges never mix. Your review decisions are kept in a separate file.</p></div>
 <div class="card"><h2>Judge</h2>
 <label>Provider <select id="prov" onchange="saveSettings()"></select></label>
 <label>Model <input type="text" id="model" style="width:200px" onchange="saveSettings()"></label>
 <button class="s" onclick="checkKey()">Check key and model (free)</button> <span id="chk"></span>
 <p class="help">Suggested on a small budget: <a href="#" onclick="pick('deepseek-v3-0324');return false">deepseek-v3-0324</a> (TeXpert used DeepSeek V3 as judge for the GPT-4o outputs) or <a href="#" onclick="pick('azure-gpt-4o-mini');return false">azure-gpt-4o-mini</a>. Run the judge check with each and keep the one that agrees more with TeXpert, deciding before you look at any experiment results. Results file for this judge: <code id="jfile"></code></p>
 <label>Parallel calls <input type="number" id="workers" value="4" min="1" max="8" style="width:70px"></label>
 <label>Price per 1M input tokens ($) <input type="number" id="pin" step="0.01" style="width:90px"></label>
 <label>Price per 1M output tokens ($) <input type="number" id="pout" step="0.01" style="width:90px"></label>
 <p class="help">Prices fill in from NanoGPT's list for known models; check them on NanoGPT before a big run. They're only used for the cost estimate.</p></div>
 <div class="card"><h2>API key</h2><div id="keystat"></div>
 <p class="help">The key is read from the <code id="keyvar"></code> environment variable or from <code id="envf"></code> (one line: <code id="keyline"></code>). You can also paste one here: it is kept in memory for this session only, and never shown or saved.</p>
 <input type="password" id="key" placeholder="paste API key" style="width:360px"> <button class="s" onclick="setKey()">Use for this session</button></div>
</section>
<section id="run">
 <div class="card"><h2>Progress</h2><table id="exptab"></table></div>
 <div class="card"><h2>Start a run</h2>
 <p class="help">Recommended order: run <b>Judge check</b> first and look at its agreement in Results before spending on the rest.</p>
 <div id="expchecks"></div>
 <p><label>Only the first <input type="number" id="limit" min="1" placeholder="all" style="width:80px"> items (for a trial run)</label></p>
 <button class="s" onclick="doEstimate()">Estimate cost</button>
 <div id="est"></div>
 <div id="runctl" style="margin-top:10px"></div></div>
 <div class="grid"><div class="card"><h2>Current run</h2><div id="live"></div></div>
 <div class="card"><h2>Activity log</h2><div class="log" id="log"></div></div></div>
</section>
<section id="results">
 <div class="card"><label>Tasks <select id="tset" onchange="loadResults()"><option value="all">All tasks</option><option value="verified">Verified tasks only (reference checked OK, 163 tasks)</option><option value="problem">Tasks with a problem reference</option><option value="facts_ok">Pilot 3: graph facts checked OK</option><option value="facts_problem">Pilot 3: graph facts with a problem</option></select></label> <label><input type="checkbox" id="userev" checked onchange="loadResults()"> Include my review decisions</label>
 <button class="s" onclick="loadResults()">Refresh</button> <button class="s" onclick="doExport()">Save results as CSV</button> <span id="expmsg" class="help"></span></div>
 <div class="card"><h2>Can the judge be trusted? (agreement with TeXpert's published labels)</h2>
 <p class="help">The test-set check (Adi, 11 Dec) found problems in 81 of TeXpert's 245 reference solutions. For Hard tasks the judge is shown the reference and told it meets every requirement, so <b>Verified tasks only</b> is the cleanest view.</p><p class="help">Cohen's kappa between our judge and TeXpert's labels on the same outputs. This table always uses the judge's own verdicts; your review decisions don't change it. Above 0.6 is usually read as substantial agreement. If it's low, the judge has drifted from TeXpert's and our numbers shouldn't be compared with TeXpert's tables.</p>
 <table id="valtab"></table></div>
 <div class="card"><h2>Task success by method</h2><table id="armtab"></table></div>
 <div class="card"><h2>TeXGraph-RAG vs each baseline (same tasks, paired)</h2>
 <p class="help">Difference in task success in percentage points, with a paired bootstrap 95% interval. Discordant = tasks only the graph arm got right : tasks only the baseline got right. p is the exact McNemar test.</p><table id="pairtab"></table></div>
</section>
<section id="review">
 <div class="card"><h2>Check the judge's decisions</h2>
 <p class="help">Open any item to see the instruction, the code and the judge's reasoning, then agree or overrule it. Start with <b>Judge vs TeXpert disagree</b> to see where and why the judge differs from TeXpert. Decisions on judge-check items are recorded but don't change the agreement score; decisions on experiment items change the results when "Include my review decisions" is ticked.</p>
 <label>Experiment <select id="fexp" onchange="loadArms();loadItems(0)"><option value="">all</option></select></label>
 <label>Method <select id="farm" onchange="loadItems(0)"><option value="">all</option></select></label>
 <label>Show <select id="fflt" onchange="loadItems(0)"><option value="all">all</option><option value="disagree">Judge vs TeXpert disagree</option><option value="unreviewed">not yet reviewed</option><option value="reviewed">reviewed</option><option value="fail">judged fail</option><option value="success">judged success</option><option value="unjudged">not judged yet</option></select></label>
 <label>Reviewer <input type="text" id="reviewer" placeholder="your name" style="width:130px"></label></div>
 <div class="grid"><div class="card"><div id="ilist"></div></div><div class="card"><div id="idetail"><p class="help">Pick an item on the left.</p></div></div></div>
</section>
</main>
<script>
const T=new URLSearchParams(location.search).get('t')||'';
async function api(p,b){const o={headers:{'X-Token':T}};if(b!==undefined){o.method='POST';o.headers['Content-Type']='application/json';o.body=JSON.stringify(b)}
 const r=await fetch(p,o);const j=await r.json();if(!r.ok)throw new Error(j.error||r.status);return j}
const $=id=>document.getElementById(id);const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const pct=x=>x==null?'—':(x*100).toFixed(1)+'%';
document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>{document.querySelectorAll('nav button,section').forEach(e=>e.classList.remove('on'));b.classList.add('on');$(b.dataset.t).classList.add('on');if(b.dataset.t=='results')loadResults();if(b.dataset.t=='review')loadItems(0)});
let S=null,estOK=false;
async function refresh(){try{S=await api('/api/status')}catch(e){document.body.innerHTML='<main><div class="card"><h2>Not connected</h2><p>'+esc(e.message)+'</p></div></main>';return}
 $('keystat').innerHTML=S.key?'<p class="ok">Key found: '+esc(S.key)+'</p>':'<p class="bad">No API key found yet.</p>';$('envf').textContent=S.envfile;$('keyvar').textContent=S.keyvar;$('keyline').textContent=S.keyvar+'=...';$('jfile').textContent=S.judge_file;
 if(!$('prov').dataset.built){$('prov').dataset.built=1;$('prov').innerHTML=Object.entries(S.providers).map(([k,v])=>`<option value="${k}">${esc(v)}</option>`).join('');}
 if(document.activeElement!==$('prov'))$('prov').value=S.provider; if(document.activeElement!==$('model'))$('model').value=S.model;
 if(!$('pin').value&&S.presets[S.model]){$('pin').value=S.presets[S.model][0];$('pout').value=S.presets[S.model][1]}
 document.querySelector('header span').textContent='TeXpert-protocol judge · current judge: '+S.model+' via '+S.providers[S.provider];
 let h='<tr><th>Experiment</th><th>Judged</th><th style="width:40%"></th></tr>';
 for(const[k,e]of Object.entries(S.experiments))h+=`<tr><td>${esc(e.label)}</td><td class="n">${e.done} / ${e.total}</td><td><div class="bar"><div style="width:${e.total?e.done/e.total*100:0}%"></div></div></td></tr>`;
 h+=`<tr><td colspan=3 class="help">Tokens used so far: ${S.used_in.toLocaleString()} in / ${S.used_out.toLocaleString()} out · reviews saved: ${S.reviews}${S.parse_errors?` · <span class="warn">${S.parse_errors} judge replies couldn't be read (they'll be retried)</span>`:''}</td></tr>`;$('exptab').innerHTML=h;
 if(!$('expchecks').dataset.built){$('expchecks').dataset.built=1;$('expchecks').innerHTML=Object.entries(S.experiments).map(([k,e])=>`<label><input type="checkbox" class="ex" value="${k}" ${k=='calibration'?'checked':''} onchange="estOK=false;$('est').innerHTML='';drawCtl()"> ${esc(e.label)}</label>`).join('<br>');
  const f=$('fexp');for(const[k,e]of Object.entries(S.experiments))f.innerHTML+=`<option value="${k}">${esc(e.label)}</option>`;loadArms()}
 $('live').innerHTML=S.running?`<p>${S.stopping?'<span class="warn">Stopping…</span>':'Running'} · ${S.done} / ${S.total} judged · ${S.failed} failed · ${Math.floor(S.elapsed/60)} min ${S.elapsed%60} s</p><div class="bar"><div style="width:${S.total?S.done/S.total*100:0}%"></div></div>`:'<p class="help">No run in progress.</p>';
 $('log').innerHTML=S.log.map(esc).join('<br>')||'<span class="help">Nothing yet.</span>';drawCtl()}
function sel(){return[...document.querySelectorAll('.ex:checked')].map(x=>x.value)}
function drawCtl(){if(!S)return;$('runctl').innerHTML=S.running?'<button class="s" onclick="stopRun()">Stop</button>':
 `<button class="b" ${estOK?'':'disabled'} onclick="startRun()">Start judging</button> <span class="help">${estOK?'':'Estimate the cost first.'}</span>`}
async function saveSettings(){try{const m=$('model').value.trim();await api('/api/settings',{provider:$('prov').value,model:m});if(S&&S.presets[m]){$('pin').value=S.presets[m][0];$('pout').value=S.presets[m][1]}else{$('pin').value='';$('pout').value=''}$('chk').textContent='';estOK=false;$('est').innerHTML='';refresh()}catch(e){alert(e.message)}}
function pick(m){$('model').value=m;saveSettings()}
async function checkKey(){$('chk').textContent='checking…';try{const r=await api('/api/check',{});$('chk').innerHTML=!r.ok?'<span class="bad">'+esc(r.error)+'</span>':r.found?'<span class="ok">Key works; model found.</span>':'<span class="warn">Key works, but no model named "'+esc($('model').value)+'" in the provider list.'+(r.similar.length?' Similar: '+r.similar.map(esc).join(', '):'')+'</span>'}catch(e){$('chk').innerHTML='<span class="bad">'+esc(e.message)+'</span>'}}
async function setKey(){await api('/api/key',{key:$('key').value});$('key').value='';refresh()}
async function doEstimate(){const ex=sel();if(!ex.length){$('est').innerHTML='<p class="bad">Pick at least one experiment.</p>';return}
 const e=await api('/api/estimate',{experiments:ex,limit:+$('limit').value||null,price_in:+$('pin').value,price_out:+$('pout').value});
 estOK=e.n>0;$('est').innerHTML=e.n?`<div class="note">${e.n} items to judge (${e.no_code} have no code and are marked fail without a call). About ${(e.tokens_in/1e6).toFixed(2)}M input and ${(e.tokens_out/1e6).toFixed(2)}M output tokens: roughly <b>$${e.cost.toFixed(2)}</b> at the prices in Setup. Items already judged are skipped.</div>`:'<p class="help">Everything selected is already judged.</p>';drawCtl()}
async function startRun(){const ex=sel();if(!confirm('Start judging with '+S.model+' via '+S.providers[S.provider]+'? This is billed to your key.'))return;
 try{await api('/api/run',{experiments:ex,limit:+$('limit').value||null,workers:+$('workers').value,confirmed:true});estOK=false;$('est').innerHTML=''}catch(e){alert(e.message)}refresh()}
async function stopRun(){await api('/api/stop',{});refresh()}
async function loadResults(){['valtab','armtab','pairtab'].forEach(i=>$(i).innerHTML='<tr><td class="help">Calculating…</td></tr>');const r=await api('/api/results?review='+($('userev').checked?1:0)+'&taskset='+$('tset').value);
 $('valtab').innerHTML='<tr><th>Items</th><th>n</th><th>Kappa</th><th>Agreement</th><th>TeXpert success</th><th>Our judge success</th></tr>'+(r.validity.map(v=>`<tr><td>${esc(v.subset)}</td><td class="n">${v.n}</td><td class="n ${v.kappa>=.6?'ok':v.kappa>=.4?'warn':'bad'}"><b>${v.kappa.toFixed(2)}</b></td><td class="n">${pct(v.agreement)}</td><td class="n">${pct(v.texpert_rate)}</td><td class="n">${pct(v.judge_rate)}</td></tr>`).join('')||'<tr><td colspan=6 class="help">Run the judge check first.</td></tr>');
 $('armtab').innerHTML='<tr><th>Experiment</th><th>Generator</th><th>Method</th><th>Judged</th><th>Task success</th><th>95% CI</th><th>Strict (also compiles)</th></tr>'+(r.arms.map(a=>`<tr><td>${esc(a.experiment)}</td><td>${esc(a.model)}</td><td>${esc(a.arm)}</td><td class="n">${a.n}${a.n<a.expected?` <span class="warn">of ${a.expected}</span>`:''}</td><td class="n"><b>${pct(a.success)}</b></td><td class="n">${pct(a.ci_lo)} – ${pct(a.ci_hi)}</td><td class="n">${pct(a.strict)}</td></tr>`).join('')||'<tr><td colspan=7 class="help">Nothing judged yet.</td></tr>');
 $('pairtab').innerHTML='<tr><th>Experiment</th><th>Generator</th><th>Comparison</th><th>n</th><th>Difference</th><th>95% CI</th><th>Discordant</th><th>p</th></tr>'+(r.pairs.map(p=>`<tr><td>${esc(p.experiment)}</td><td>${esc(p.model)}</td><td>${esc(p.graph_arm)} vs ${esc(p.baseline)}</td><td class="n">${p.n}</td><td class="n ${p.diff_pp>0?'ok':p.diff_pp<0?'bad':''}"><b>${p.diff_pp>0?'+':''}${p.diff_pp} pp</b></td><td class="n">${p.ci[0]} to ${p.ci[1]}</td><td class="n">${p.discordant[0]} : ${p.discordant[1]}</td><td class="n">${p.p}</td></tr>`).join('')||'<tr><td colspan=8 class="help">Needs judged items from both arms.</td></tr>')}
async function doExport(){const r=await api('/api/export',{});$('expmsg').textContent='Saved: '+Object.values(r).join(' and ')}
async function loadArms(){const a=await api('/api/arms?experiment='+$('fexp').value);$('farm').innerHTML='<option value="">all</option>'+a.map(x=>`<option>${esc(x)}</option>`).join('')}
let OFF=0,CUR=null;
async function loadItems(off){OFF=off;const r=await api(`/api/items?experiment=${$('fexp').value}&arm=${encodeURIComponent($('farm').value)}&filter=${$('fflt').value}&offset=${off}`);
 let h=`<p class="help">${r.total} items</p><table><tr><th>Task</th><th>Method</th><th>Judge</th><th>TeXpert</th><th>Reference</th><th>You</th></tr>`;
 for(const x of r.rows)h+=`<tr class="click ${x.qid==CUR?'sel':''}" onclick="openItem('${encodeURIComponent(x.qid)}')"><td>${esc(x.task)} <span class="pill">${esc(x.cls)}</span><br><span class="help">${esc(x.model)}</span></td><td>${esc(x.arm)}</td><td class="${x.judge=='success'?'ok':x.judge=='fail'?'bad':''}">${esc(x.judge)}</td><td>${x.texpert?esc(x.texpert):'—'}${x.disagree?' <span class="warn">≠</span>':''}</td><td class="${x.ref=='OK'?'ok':x.ref=='Problem'?'warn':''}">${esc(x.ref||'')}</td><td>${x.review?esc(x.review):''}</td></tr>`;
 h+='</table><p>'+(off>0?`<button class="s" onclick="loadItems(${off-50})">Previous</button> `:'')+(off+50<r.total?`<button class="s" onclick="loadItems(${off+50})">Next</button>`:'')+'</p>';$('ilist').innerHTML=h}
async function openItem(q){q=decodeURIComponent(q);CUR=q;const d=await api('/api/item?qid='+encodeURIComponent(q));const i=d.item,j=d.judgment,rv=d.review;
 let h=`<h2>${esc(i.task)} · ${esc(i.cls)} · ${esc(i.arm)}</h2><p class="help">${esc(i.experiment)} · generated by ${esc(i.gen_model)}${i.texpert_label?` · TeXpert label: <b>${esc(i.texpert_label)}</b>`:''}</p>
 ${i.ref_verdict&&i.ref_verdict!='OK'?`<div class="note"><b>Reference check: ${esc(i.ref_verdict)}${i.ref_category?' ('+esc(i.ref_category)+')':''}.</b> ${esc(i.ref_reason||'')}${i.cls=='Hard'?' The judge was shown this reference as if it met every requirement.':''}</div>`:''}${i.facts_verdict?`<p class="help">Graph facts for this item were checked: <b>${esc(i.facts_verdict)}</b></p>`:''}<b>Instruction</b><pre>${esc(i.instruction)}</pre><b>Code being judged</b><pre>${esc(i.code)||'(no code)'}</pre>`;
 if(i.reference)h+=`<details><summary>TeXpert's verified reference (given to the judge for Hard tasks)</summary><pre>${esc(i.reference)}</pre></details>`;
 h+=j?`<b>Judge: <span class="${j.success?'ok':'bad'}">${j.success===null?'reply could not be read':j.success?'success':'fail'}</span></b>${j.error_types&&j.error_types.length?' · '+esc(j.error_types.join(', ')):''}<pre>${esc(j.description||j.raw||'')}</pre>`:'<p class="help">Not judged yet.</p>';
 h+=`<div class="note"><b>Your decision</b>${rv?` (current: <b>${esc(rv.verdict)}</b> by ${esc(rv.reviewer||'?')} at ${esc(rv.ts)}${rv.note?': '+esc(rv.note):''})`:''}<br>
 <textarea id="rnote" rows="2" style="width:100%;margin:6px 0" placeholder="Why? (optional but recommended)"></textarea>
 <button class="s" onclick="rev('agree')">Agree with judge</button> <button class="s" onclick="rev('success')">Overrule: success</button> <button class="s" onclick="rev('fail')">Overrule: fail</button> <button class="s" onclick="rev('clear')">Clear my decision</button></div>`;
 $('idetail').innerHTML=h;loadItems(OFF)}
async function rev(v){await api('/api/review',{qid:CUR,verdict:v,note:$('rnote').value,reviewer:$('reviewer').value});openItem(encodeURIComponent(CUR))}
refresh();setInterval(()=>{if(document.querySelector('nav .on').dataset.t=='run'||(S&&S.running))refresh()},2000);
</script></body></html>'''

def main():
    port = int(os.environ.get('TS_PORT', '8765'))
    for p in range(port, port + 20):
        try: srv = ThreadingHTTPServer(('127.0.0.1', p), H); break
        except OSError: continue
    else: sys.exit('No free port between %d and %d' % (port, port + 19))
    url = f'http://127.0.0.1:{srv.server_address[1]}/?t={TOKEN}'
    print('Task Success Console is running.')
    print('If your browser did not open, paste this link into it:\n  ' + url)
    print('Close this window to stop the console.')
    if os.environ.get('TS_NO_BROWSER') != '1': webbrowser.open(url)
    try: srv.serve_forever()
    except KeyboardInterrupt: pass

if __name__ == '__main__': main()
