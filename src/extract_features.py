import os
import sys
import re
import json
import zipfile
import hashlib
import collections
import xml.etree.ElementTree as ET

def strip(code):
    if not isinstance(code, str): return ""
    m = re.findall(r"```(?:latex|tex)?[ \t]*(.*?)```", code, re.S | re.I)
    if m: return max(m, key=len).strip()
    code = re.sub(r"^```(?:latex|tex)?[ \t]*", "", code.strip(), flags=re.I)
    return code.strip()

# Documented stoplist of standard LaTeX structural delimiters and control primitives
STOPLIST_CMDS = {
    "\\begin",
    "\\end",
    "\\documentclass",
    "\\usepackage"
}

def parse_reference_features(task_id, cls_name, code):
    # 1. documentclass and documentclass_options
    doc_cls = None
    doc_opts = []
    m_cls = re.search(r'\\documentclass(?:\[([^\]]*)\])?\{([^}]+)\}', code)
    if m_cls:
        raw_opts, raw_cls = m_cls.groups()
        doc_cls = raw_cls.strip()
        if raw_opts:
            doc_opts = [o.strip() for o in raw_opts.split(",") if o.strip()]

    # 2. packages and package_options
    packages = []
    package_options = {}
    pkg_matches = re.findall(r'\\usepackage(?:\[([^\]]*)\])?\{([^}]+)\}', code)
    for raw_opts, raw_names in pkg_matches:
        opts_list = [o.strip() for o in raw_opts.split(",") if o.strip()] if raw_opts else []
        for name in raw_names.split(","):
            name = name.strip()
            if name:
                if name not in packages:
                    packages.append(name)
                if opts_list:
                    if name not in package_options:
                        package_options[name] = []
                    for opt in opts_list:
                        if opt not in package_options[name]:
                            package_options[name].append(opt)

    # 3. environments: from \begin{name}
    envs = []
    env_matches = re.findall(r'\\begin\{([^}]+)\}', code)
    for e in env_matches:
        e = e.strip()
        if e and e not in envs:
            envs.append(e)

    # 4. commands: from \name tokens excluding stoplist
    cmds = []
    # Match \ followed by letters or single non-letter
    cmd_matches = re.findall(r'(\\[a-zA-Z]+|\\[^a-zA-Z\s])', code)
    for c in cmd_matches:
        if c not in STOPLIST_CMDS and c not in cmds:
            cmds.append(c)

    return {
        "id": task_id,
        "cls": cls_name,
        "packages": packages,
        "package_options": package_options,
        "envs": envs,
        "cmds": cmds,
        "n_packages": len(packages),
        "documentclass": doc_cls,
        "documentclass_options": doc_opts
    }

def main():
    xlsx_path = os.path.join("data", "external", "TeXpert_Dataset.xlsx")
    with open(xlsx_path, "rb") as f:
        file_hash = hashlib.sha256(f.read()).hexdigest()
    assert file_hash == "9f771cba6172edd5567de88e98b5ab0e07ff4014bbfc40e01d2fd86196c79681", "SHA256 mismatch"

    compiled_path = os.path.join("data", "texpert", "compiled_texpert.jsonl")
    with open(compiled_path, "r", encoding="utf-8") as f:
        compiled_rows = [json.loads(line) for line in f]
    ok_keys = {r["key"] for r in compiled_rows if r.get("status") == "ok"}

    with open(os.path.join("data", "packages.txt"), "r", encoding="utf-8") as f:
        p61_list = [line.strip() for line in f if line.strip()]
        p61 = set(p61_list)

    # Read xlsx
    with zipfile.ZipFile(xlsx_path, "r") as z:
        ns = {"ns": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
        sst = []
        if "xl/sharedStrings.xml" in z.namelist():
            sst_root = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in sst_root.findall(".//ns:si", ns):
                sst.append("".join([t.text for t in si.findall(".//ns:t", ns) if t.text]))

        sheets = [("Simple", "sheet1.xml"), ("Average", "sheet2.xml"), ("Hard", "sheet3.xml")]
        eligible_tasks = []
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
                raw_code = cells.get("C", "").strip()
                key = f"reference|REF|{cat_name}|{task_id}"
                if task_id and key in ok_keys:
                    clean_code = strip(raw_code)
                    eligible_tasks.append((task_id, cat_name, clean_code))

    assert len(eligible_tasks) == 245, f"Expected 245 eligible tasks, got {len(eligible_tasks)}"

    features_list = []
    p61_counts = {p: 0 for p in p61_list}
    outside_counts = collections.defaultdict(int)
    tasks_all_in_61 = 0

    for task_id, cls_name, code in eligible_tasks:
        feat = parse_reference_features(task_id, cls_name, code)
        features_list.append(feat)

        task_pkgs = set(feat["packages"])
        for p in task_pkgs:
            if p in p61:
                p61_counts[p] += 1
            else:
                outside_counts[p] += 1

        if task_pkgs.issubset(p61):
            tasks_all_in_61 += 1

    # Output data/texpert/task_features.jsonl
    out_features_path = os.path.join("data", "texpert", "task_features.jsonl")
    with open(out_features_path, "w", encoding="utf-8") as f:
        for feat in features_list:
            f.write(json.dumps(feat) + "\n")

    with open(out_features_path, "rb") as f:
        features_sha = hashlib.sha256(f.read()).hexdigest()

    # Output data/texpert/coverage.json
    coverage_data = {
        "packages_61_usage_counts": p61_counts,
        "packages_outside_61": dict(sorted(outside_counts.items(), key=lambda x: -x[1])),
        "total_eligible_tasks": len(eligible_tasks),
        "tasks_all_packages_inside_61": tasks_all_in_61,
        "share_tasks_all_packages_inside_61": round(tasks_all_in_61 / len(eligible_tasks), 4),
        "task_features_sha256": features_sha
    }

    out_coverage_path = os.path.join("data", "texpert", "coverage.json")
    with open(out_coverage_path, "w", encoding="utf-8") as f:
        json.dump(coverage_data, f, indent=2)

    print("Task 005 completed successfully:")
    print("  task_features.jsonl row count:", len(features_list))
    print("  task_features.jsonl sha256:", features_sha)
    print("  tasks with packages all inside 61:", f"{tasks_all_in_61}/{len(eligible_tasks)} ({tasks_all_in_61/len(eligible_tasks):.1%})")
    print("  packages outside 61 found:", dict(outside_counts))

if __name__ == "__main__":
    main()
