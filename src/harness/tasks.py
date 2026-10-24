import os
import re
import json
import zipfile
import hashlib
import xml.etree.ElementTree as ET

EXPECTED_XLSX_SHA256 = "9f771cba6172edd5567de88e98b5ab0e07ff4014bbfc40e01d2fd86196c79681"

def strip_code(code):
    if not isinstance(code, str):
        return ""
    m = re.findall(r"```(?:latex|tex)?[ \t]*(.*?)```", code, re.S | re.I)
    if m:
        return max(m, key=len).strip()
    code = re.sub(r"^```(?:latex|tex)?[ \t]*", "", code.strip(), flags=re.I)
    return code.strip()

def load_jsonl_tasks(path):
    tasks = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                tasks.append(json.loads(line))
    return tasks

def load_texpert_xlsx(xlsx_path="data/external/TeXpert_Dataset.xlsx", default_features_path="data/texpert/task_features.jsonl"):
    if not os.path.exists(xlsx_path):
        raise FileNotFoundError(f"Missing {xlsx_path}")

    with open(xlsx_path, "rb") as f:
        file_hash = hashlib.sha256(f.read()).hexdigest()

    if file_hash != EXPECTED_XLSX_SHA256:
        raise ValueError(f"sha256 mismatch for {xlsx_path}: expected {EXPECTED_XLSX_SHA256}, got {file_hash}")

    eligible_ids = set()
    if os.path.exists(default_features_path):
        with open(default_features_path, "r", encoding="utf-8") as f:
            for line in f:
                rec = json.loads(line)
                eligible_ids.add(rec["id"])

    tasks = []
    with zipfile.ZipFile(xlsx_path, "r") as z:
        ns = {"ns": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
        sst = []
        if "xl/sharedStrings.xml" in z.namelist():
            sst_root = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in sst_root.findall(".//ns:si", ns):
                sst.append("".join([t.text for t in si.findall(".//ns:t", ns) if t.text]))

        sheets = [("Simple", "sheet1.xml"), ("Average", "sheet2.xml"), ("Hard", "sheet3.xml")]
        for cat_name, sheet_file in sheets:
            sheet_root = ET.fromstring(z.read("xl/worksheets/" + sheet_file))
            for row in sheet_root.findall(".//ns:row", ns)[1:]:
                cells = {}
                for c in row.findall(".//ns:c", ns):
                    r_ref = c.attrib.get("r")
                    col_letter = re.match(r"([A-Z]+)", r_ref).group(1)
                    t = c.attrib.get("t")
                    v = c.find(".//ns:v", ns)
                    val = v.text if v is not None else ""
                    if t == "s" and val.isdigit():
                        val = sst[int(val)]
                    cells[col_letter] = val
                task_id = cells.get("A", "").strip()
                instr = cells.get("B", "").strip()
                raw_code = cells.get("C", "").strip()
                if task_id:
                    if not eligible_ids or task_id in eligible_ids:
                        tasks.append({
                            "id": task_id,
                            "class": cat_name,
                            "instruction": instr,
                            "reference_code": strip_code(raw_code)
                        })
    return tasks
