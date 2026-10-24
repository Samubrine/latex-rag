import json,sys,collections
sys.path.insert(0,".")
import static_check_v2 as S
T="/tmp/claude-0/-home-claude/44c8b024-6e47-563b-b0e0-54710971b8c5/scratchpad/tx/"
R=json.load(open(T+"texpert_rows.json")); C={json.loads(l)["key"]:json.loads(l) for l in open(T+"compiled.jsonl")}
PR={json.loads(l)["key"]:json.loads(l) for l in open(T+"patch_results.jsonl")}
k=lambda r:f'{r["kind"]}|{r["model"]}|{r["cls"]}|{r["id"]}'
valid={r["id"] for r in R if r["kind"]=="reference" and C[k(r)]["status"]=="ok"}
rows=[]
for r in R:
    if r["kind"]!="model_output" or r["id"] not in valid: continue
    st=C[k(r)]["status"]
    if not r["code"]: continue
    fl=S.check(r["code"])
    rows.append(dict(key=k(r),status=st,kind=PR.get(k(r),{}).get("first_kind"),name=PR.get(k(r),{}).get("first_name"),flags=fl))
json.dump(rows,open("eval_rows_v2.json","w"))
ok=[x for x in rows if x["status"]=="ok"]; bad=[x for x in rows if x["status"]!="ok"]
print("outputs with code",len(rows),"ok",len(ok),"fail",len(bad))
fa=[x for x in ok if x["flags"]]; print("FALSE ALARMS on compiled-ok:",len(fa),"%.1f%%"%(100*len(fa)/len(ok)))
print(collections.Counter(f[0] for x in fa for f in x["flags"]))
print("by kind of failure: flagged / total")
by=collections.defaultdict(lambda:[0,0,0])
for x in bad:
    by[x["kind"]][1]+=1; by[x["kind"]][0]+=bool(x["flags"])
    # exact: flagged item equals compiler's first reported
    if x["flags"] and any(f[1]==x["name"] for f in x["flags"]): by[x["kind"]][2]+=1
for kk,v in sorted(by.items(),key=lambda a:-a[1][1]): print(" ",kk,v[0],"/",v[1],"exact-match",v[2])
