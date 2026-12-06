"""Download and extract the TeXpert benchmark dataset and model evaluation outputs.

Outputs separate JSONL files per split (Simple, Average, Hard) for both the
440 benchmark tasks and the 27 model evaluation files, keeping every output
file under 1 MB.
"""

import csv
import hashlib
import json
import os
import re
import urllib.parse
import urllib.request

import openpyxl

REPO_API_TREE = (
    "https://api.github.com/repos/knowledge-verse-ai/TeXpert/git/trees/main?recursive=1"
)
RAW_BASE = "https://raw.githubusercontent.com/knowledge-verse-ai/TeXpert/main/"
HF_JSON_URL = (
    "https://huggingface.co/datasets/knowledge-verse-ai/TeXpert/resolve/main/TeXpert_Dataset.json"
)
XLSX_PATH = os.path.join("data", "external", "TeXpert_Dataset.xlsx")
HF_JSON_PATH = os.path.join("data", "external", "TeXpert_Dataset.json")
RESULTS_DIR = os.path.join("data", "external", "texpert_results")
OUT_DIR = os.path.join("data", "texpert", "extracted")
MAX_BYTES = 950_000


def strip_code(code):
    """Strip surrounding markdown code fences from a LaTeX snippet."""
    if not isinstance(code, str):
        return ""
    matches = re.findall(r"```(?:latex|tex)?[ \t]*\n?(.*?)```", code, re.S | re.I)
    if matches:
        return max(matches, key=len).strip()
    cleaned = re.sub(r"^```(?:latex|tex)?[ \t]*\n?", "", code.strip(), flags=re.I)
    return cleaned.strip()


def fetch_hf_json():
    """Download TeXpert_Dataset.json from HuggingFace if not already present."""
    if os.path.exists(HF_JSON_PATH):
        return os.path.getsize(HF_JSON_PATH)
    os.makedirs(os.path.dirname(HF_JSON_PATH), exist_ok=True)
    req = urllib.request.urlopen(HF_JSON_URL)
    data = req.read()
    with open(HF_JSON_PATH, "wb") as f:
        f.write(data)
    return len(data)


def download_github_results():
    """Download all 27 model evaluation .xlsx files from GitHub results/."""
    tree = json.loads(urllib.request.urlopen(REPO_API_TREE).read().decode("utf-8"))
    files = [
        item["path"]
        for item in tree.get("tree", [])
        if item["type"] == "blob" and item["path"].startswith("results/") and item["path"].endswith(".xlsx")
    ]
    downloaded = []
    for rel_path in sorted(files):
        parts = rel_path.split("/")
        split_folder = parts[1]  # e.g. 'Simple Set'
        filename = parts[2]
        dest_dir = os.path.join(RESULTS_DIR, split_folder)
        os.makedirs(dest_dir, exist_ok=True)
        dest_path = os.path.join(dest_dir, filename)
        if not os.path.exists(dest_path):
            url = RAW_BASE + urllib.parse.quote(rel_path)
            raw = urllib.request.urlopen(url).read()
            with open(dest_path, "wb") as f:
                f.write(raw)
        downloaded.append((rel_path, dest_path, os.path.getsize(dest_path)))
    return downloaded


def extract_tasks_per_split():
    """Extract Simple, Average, and Hard splits from TeXpert_Dataset.xlsx into JSONL and CSV."""
    os.makedirs(OUT_DIR, exist_ok=True)
    wb = openpyxl.load_workbook(XLSX_PATH, read_only=True)
    counts = {}
    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        rows = list(ws.iter_rows(values_only=True))
        header = [str(h).strip() if h is not None else "" for h in rows[0]]
        col_idx = {h.lower(): i for i, h in enumerate(header)}

        records = []
        for row in rows[1:]:
            task_id = str(row[col_idx["id"]]).strip() if row[col_idx["id"]] is not None else ""
            if not task_id:
                continue
            instr = str(row[col_idx["task instructions"]] or "").strip()
            raw_code = row[col_idx["verified latex code"]]
            source_llm = str(row[col_idx["verified latex source llm"]] or "").strip()
            cls_val = str(row[col_idx["class"]] or sheet_name).strip()
            records.append(
                {
                    "id": task_id,
                    "class": cls_val,
                    "instruction": instr,
                    "verified_latex_code": strip_code(raw_code),
                    "verified_latex_code_raw": raw_code if isinstance(raw_code, str) else "",
                    "verified_latex_source_llm": source_llm,
                }
            )

        slug = sheet_name.lower()
        jsonl_path = os.path.join(OUT_DIR, f"texpert_tasks_{slug}.jsonl")
        with open(jsonl_path, "w", encoding="utf-8", newline="\n") as f:
            for rec in records:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")

        csv_path = os.path.join(OUT_DIR, f"texpert_tasks_{slug}.csv")
        with open(csv_path, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=[
                    "id",
                    "class",
                    "instruction",
                    "verified_latex_code",
                    "verified_latex_source_llm",
                ],
            )
            writer.writeheader()
            for rec in records:
                writer.writerow({k: rec[k] for k in writer.fieldnames})

        counts[sheet_name] = {
            "rows": len(records),
            "jsonl_bytes": os.path.getsize(jsonl_path),
            "csv_bytes": os.path.getsize(csv_path),
        }
    return counts


def write_jsonl_chunked(records, base_path):
    """Write records to JSONL, splitting into part files only if needed to stay under MAX_BYTES."""
    lines = [json.dumps(r, ensure_ascii=False) + "\n" for r in records]
    total_bytes = sum(len(line.encode("utf-8")) for line in lines)
    if total_bytes < MAX_BYTES:
        with open(base_path, "w", encoding="utf-8", newline="\n") as f:
            f.writelines(lines)
        return [(base_path, len(records), os.path.getsize(base_path))]

    stem, ext = os.path.splitext(base_path)
    parts = []
    part_idx = 1
    buf = []
    buf_bytes = 0
    for line in lines:
        b = len(line.encode("utf-8"))
        if buf and buf_bytes + b >= MAX_BYTES:
            part_path = f"{stem}_part{part_idx}{ext}"
            with open(part_path, "w", encoding="utf-8", newline="\n") as f:
                f.writelines(buf)
            parts.append((part_path, len(buf), os.path.getsize(part_path)))
            part_idx += 1
            buf = []
            buf_bytes = 0
        buf.append(line)
        buf_bytes += b
    if buf:
        part_path = f"{stem}_part{part_idx}{ext}"
        with open(part_path, "w", encoding="utf-8", newline="\n") as f:
            f.writelines(buf)
        parts.append((part_path, len(buf), os.path.getsize(part_path)))
    return parts


def extract_model_results_per_split():
    """Extract all 27 model evaluation .xlsx files into per-split JSONL files (<1 MB each)."""
    split_dirs = [("Simple", "Simple Set"), ("Average", "Average Set"), ("Hard", "Hard Set")]
    summary = {}
    for split_name, folder in split_dirs:
        folder_path = os.path.join(RESULTS_DIR, folder)
        records = []
        for fname in sorted(os.listdir(folder_path)):
            if not fname.endswith(".xlsx"):
                continue
            model_name = fname[:-5]
            fpath = os.path.join(folder_path, fname)
            wb = openpyxl.load_workbook(fpath, read_only=True)
            ws = wb[wb.sheetnames[0]]
            rows = list(ws.iter_rows(values_only=True))
            header = [str(h).strip() if h is not None else "" for h in rows[0]]
            col_idx = {h.lower(): i for i, h in enumerate(header)}

            for row in rows[1:]:
                tid = row[col_idx["id"]]
                if tid is None or not str(tid).strip():
                    continue
                if "llm latex code" in col_idx:
                    raw_llm = row[col_idx["llm latex code"]]
                else:
                    raw_llm = row[col_idx["latex code"]]
                records.append(
                    {
                        "id": str(tid).strip(),
                        "class": str(row[col_idx["class"]] or split_name).strip(),
                        "model": model_name,
                        "instruction": str(row[col_idx["task instructions"]] or "").strip(),
                        "llm_latex_code": strip_code(raw_llm),
                        "llm_latex_code_raw": raw_llm if isinstance(raw_llm, str) else "",
                        "result": str(row[col_idx["result"]] or "").strip(),
                        "error_type": str(row[col_idx["error type"]] or "").strip()
                        if row[col_idx["error type"]] is not None
                        else None,
                        "error_description": str(row[col_idx["error description"]] or "").strip()
                        if row[col_idx["error description"]] is not None
                        else None,
                    }
                )

        out_path = os.path.join(OUT_DIR, f"texpert_results_{split_name.lower()}.jsonl")
        written = write_jsonl_chunked(records, out_path)
        summary[split_name] = {
            "total_rows": len(records),
            "files": [{"path": p, "rows": n, "bytes": b} for p, n, b in written],
        }
    return summary


def main():
    hf_bytes = fetch_hf_json()
    downloaded = download_github_results()
    task_counts = extract_tasks_per_split()
    result_summary = extract_model_results_per_split()

    with open(HF_JSON_PATH, "r", encoding="utf-8") as f:
        hf_obj = json.load(f)

    report = {
        "hf_json_bytes": hf_bytes,
        "hf_json_type": type(hf_obj).__name__,
        "hf_json_len": len(hf_obj),
        "downloaded_xlsx_count": len(downloaded),
        "downloaded_xlsx_total_bytes": sum(b for _, _, b in downloaded),
        "downloaded_xlsx_max_bytes": max(b for _, _, b in downloaded),
        "tasks_per_split": task_counts,
        "results_per_split": result_summary,
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
