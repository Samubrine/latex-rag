import pandas as pd, glob, json, re, os, hashlib, sys
B="/home/claude/knowledge-verse-ai/texpert/"
def strip(code):
    if not isinstance(code,str): return None
    m=re.findall(r"```(?:latex|tex)?[ \t]*(.*?)```",code,re.S|re.I)
    if m: return max(m,key=len).strip()
    code=re.sub(r"^```(?:latex|tex)?[ \t]*","",code.strip(),flags=re.I)
    return code.strip()
rows=[]
x=pd.ExcelFile(B+"data/TeXpert_Dataset.xlsx")
for s in x.sheet_names:
    d=x.parse(s)
    for _,r in d.iterrows():
        rows.append(dict(kind="reference",model="REF",cls=s,id=r["ID"],instr=r["Task Instructions"],code=strip(r["Verified LaTeX Code"]),paper_result=None))
for f in sorted(glob.glob(B+"results/*/*.xlsx")):
    cls=f.split("/")[-2].split()[0]; model=os.path.basename(f)[:-5]
    d=pd.read_excel(f)
    cols=list(d.columns)
    for _,r in d.iterrows():
        raw=r["LLM LaTeX Code"] if "LLM LaTeX Code" in cols else r["LaTeX Code"]
        rows.append(dict(kind="model_output",model=model,cls=cls,id=r["ID"],instr=r["TASK INSTRUCTIONS"],code=strip(raw),paper_result=r["Result"]))
json.dump(rows,open("texpert_rows.json","w"))
import collections
print(len(rows),collections.Counter((r["kind"],r["cls"]) for r in rows))
print("null code:",sum(r["code"] is None for r in rows))
