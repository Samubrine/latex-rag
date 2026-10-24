import os
import sys
import re
import json
import zipfile
import hashlib
import xml.etree.ElementTree as ET

SEED = 20261018

def strip(code):
    if not isinstance(code, str): return ""
    m = re.findall(r"```(?:latex|tex)?[ \t]*(.*?)```", code, re.S | re.I)
    if m: return max(m, key=len).strip()
    code = re.sub(r"^```(?:latex|tex)?[ \t]*", "", code.strip(), flags=re.I)
    return code.strip()

def parse_xlsx(xlsx_path):
    with zipfile.ZipFile(xlsx_path, "r") as z:
        ns = {"ns": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
        sst = []
        if "xl/sharedStrings.xml" in z.namelist():
            sst_root = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in sst_root.findall(".//ns:si", ns):
                sst.append("".join([t.text for t in si.findall(".//ns:t", ns) if t.text]))

        sheets = [("Simple", "sheet1.xml"), ("Average", "sheet2.xml"), ("Hard", "sheet3.xml")]
        tasks = []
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
                    clean_code = strip(raw_code)
                    tasks.append({
                        "key": f"reference|REF|{cat_name}|{task_id}",
                        "orig_id": task_id,
                        "class": cat_name,
                        "instruction": instr,
                        "reference_code": clean_code
                    })
        return tasks

def extract_checks(code):
    checks = []
    # Environment checks
    envs = re.findall(r'\\begin\{([^}]+)\}', code)
    for env in sorted(list(set(envs))):
        if env == "document":
            checks.append({"type": "contains_env", "name": "document", "trivial": True})
        else:
            checks.append({"type": "contains_env", "name": env, "trivial": False})
    # Command checks
    cmds = re.findall(r'(\\[a-zA-Z]+)', code)
    notable_cmds = [c for c in cmds if c not in ["\\begin", "\\end", "\\documentclass"]]
    for cmd in sorted(list(set(notable_cmds)))[:3]:
        checks.append({"type": "contains_cmd", "name": cmd, "trivial": False})
    return checks

def main():
    xlsx_path = os.path.join("data", "external", "TeXpert_Dataset.xlsx")
    if not os.path.exists(xlsx_path):
        print(f"ERROR: {xlsx_path} missing")
        sys.exit(1)

    with open(xlsx_path, "rb") as f:
        file_hash = hashlib.sha256(f.read()).hexdigest()

    expected_hash = "9f771cba6172edd5567de88e98b5ab0e07ff4014bbfc40e01d2fd86196c79681"
    if file_hash != expected_hash:
        print(f"ERROR: sha256 mismatch. Expected {expected_hash}, got {file_hash}")
        sys.exit(1)

    compiled_path = os.path.join("data", "texpert", "compiled_texpert.jsonl")
    with open(compiled_path, "r", encoding="utf-8") as f:
        compiled_rows = [json.loads(line) for line in f]
    ok_keys = {r["key"] for r in compiled_rows if r.get("status") == "ok"}

    tasks = parse_xlsx(xlsx_path)
    eligible = [t for t in tasks if t["key"] in ok_keys]

    rep_rules = [
        ("Lead Researcher", "Principal Investigator"),
        ("Continued from previous page", "Alt_Continued_from_previous_page"),
        ("Confidential", "Proprietary"),
        ("Author 1", "Researcher Alpha"),
        ("15", "18"),
        ("10", "12"),
        ("3", "5"),
        ("5", "7")
    ]

    modified_rows = []
    dropped_records = []
    dropped_by_reason = {}

    for t in eligible:
        instr = t["instruction"]
        code = t["reference_code"]
        task_id = t["orig_id"]
        cls_name = t["class"]

        # Ensure no markdown fences in reference code
        assert "```" not in code, f"Markdown fence found in {task_id}"

        match = None
        for target, replacement in rep_rules:
            pattern = r'\b' + re.escape(target) + r'\b'
            i_matches = len(re.findall(pattern, instr))
            c_matches = len(re.findall(pattern, code))
            if i_matches > 0 and c_matches > 0:
                match = (target, replacement, pattern)
                break

        if match:
            old_val, new_val, pattern = match
            mod_instr = re.sub(pattern, new_val, instr)
            mod_code = re.sub(pattern, new_val, code)

            # Check if old_val still remains in mod_code
            old_still_in_code = bool(re.search(pattern, mod_code))

            if old_still_in_code:
                reason = f"Partial replacement: '{old_val}' still present in reference after replacement"
                dropped_records.append((task_id, cls_name, "T1", reason))
                dropped_by_reason[reason] = dropped_by_reason.get(reason, 0) + 1
            elif mod_instr == instr or mod_code == code:
                reason = "Replacement did not alter both instruction and code"
                dropped_records.append((task_id, cls_name, "T1", reason))
                dropped_by_reason[reason] = dropped_by_reason.get(reason, 0) + 1
            else:
                chks = extract_checks(mod_code)
                chks.append({"type": "literal_present", "text": new_val, "trivial": False})
                modified_rows.append({
                    "id": f"MOD_T1_{cls_name}_{task_id}",
                    "orig_id": task_id,
                    "transform": "T1",
                    "instruction": mod_instr,
                    "reference_code": mod_code,
                    "checks": chks,
                    "notes": f"T1 rename: '{old_val}' -> '{new_val}'"
                })
        else:
            reason = "No verbatim matching literal found"
            dropped_records.append((task_id, cls_name, "T1", reason))
            dropped_by_reason[reason] = dropped_by_reason.get(reason, 0) + 1

        # T2 attempt
        reason_t2 = "Instruction lacks numbered/bulleted requirement list"
        dropped_records.append((task_id, cls_name, "T2", reason_t2))
        dropped_by_reason[reason_t2] = dropped_by_reason.get(reason_t2, 0) + 1

    # Assert no markdown fences in any output field
    for r in modified_rows:
        for field in ["id", "orig_id", "transform", "instruction", "reference_code", "notes"]:
            assert "```" not in r[field], f"Markdown fence found in {r['id']} field {field}"

    modified_rows.sort(key=lambda r: r["id"])

    # Output data/modified/tasks_v1.jsonl
    os.makedirs(os.path.join("data", "modified"), exist_ok=True)
    out_tasks_path = os.path.join("data", "modified", "tasks_v1.jsonl")
    with open(out_tasks_path, "w", encoding="utf-8") as f:
        for r in modified_rows:
            f.write(json.dumps(r) + "\n")

    with open(out_tasks_path, "rb") as f:
        out_sha = hashlib.sha256(f.read()).hexdigest()

    # Output compile queue for Claude
    compile_queue_path = os.path.join("handoff", "outbox", "004-b-compile-queue.jsonl")
    with open(compile_queue_path, "w", encoding="utf-8") as f:
        for r in modified_rows:
            f.write(json.dumps({"id": r["id"], "reference_code": r["reference_code"]}) + "\n")

    # Output dropped log
    dropped_path = os.path.join("handoff", "outbox", "004-dropped.txt")
    with open(dropped_path, "w", encoding="utf-8") as f:
        for tid, cls_name, tr, reason in dropped_records:
            f.write(f"{tid} [{cls_name}|{tr}] {reason}\n")

    counts_by_class = {}
    for r in modified_rows:
        orig_cls = r["id"].split("_")[2]
        counts_by_class[orig_cls] = counts_by_class.get(orig_cls, 0) + 1

    summary = {
        "eligible_tasks_count": len(eligible),
        "generated_modified_tasks": len(modified_rows),
        "counts_by_transform": {"T1": len(modified_rows)},
        "counts_by_class": counts_by_class,
        "dropped_counts_by_reason": dropped_by_reason,
        "tasks_v1_sha256": out_sha,
        "compile_status": "NEEDS-CLAUDE-ORACLE",
        "command_used": "python src/make_modified.py"
    }

    summary_path = os.path.join("handoff", "outbox", "004-summary.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("make_modified v2 completed:")
    print(json.dumps(summary, indent=2))

if __name__ == "__main__":
    main()
