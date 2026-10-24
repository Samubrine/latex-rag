
import os

files = ["class-beamer.cwl", "class-book.cwl", "class-letter.cwl", "class-report.cwl", "latex-document.cwl"]
for fn in files:
    path = os.path.join("data", "cwl_cls", fn)
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        lines = f.readlines()
    print(f"=== {fn} (lines: {len(lines)}) ===")
    # Look for section, chapter, table, figure
    for kw in ["section", "chapter", "table", "figure"]:
        matches = [l.strip() for l in lines if kw in l.lower()]
        print(f"  kw '{kw}': {len(matches)} lines")
        if matches:
            print(f"    sample: {matches[0]}")
