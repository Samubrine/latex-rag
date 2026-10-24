import unittest
import os
import sys
import json
import hashlib
import zipfile
import re
import xml.etree.ElementTree as ET

def strip(code):
    if not isinstance(code, str): return ""
    m = re.findall(r"```(?:latex|tex)?[ \t]*(.*?)```", code, re.S | re.I)
    if m: return max(m, key=len).strip()
    code = re.sub(r"^```(?:latex|tex)?[ \t]*", "", code.strip(), flags=re.I)
    return code.strip()

class TestTaskFeatures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.features_path = os.path.join("data", "texpert", "task_features.jsonl")
        cls.features = []
        with open(cls.features_path, "r", encoding="utf-8") as f:
            for line in f:
                cls.features.append(json.loads(line))

        # Load reference codes
        xlsx_path = os.path.join("data", "external", "TeXpert_Dataset.xlsx")
        with zipfile.ZipFile(xlsx_path, "r") as z:
            ns = {"ns": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
            sst = []
            if "xl/sharedStrings.xml" in z.namelist():
                sst_root = ET.fromstring(z.read("xl/sharedStrings.xml"))
                for si in sst_root.findall(".//ns:si", ns):
                    sst.append("".join([t.text for t in si.findall(".//ns:t", ns) if t.text]))

            sheets = [("Simple", "sheet1.xml"), ("Average", "sheet2.xml"), ("Hard", "sheet3.xml")]
            cls.ref_codes = {}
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
                    if task_id:
                        cls.ref_codes[task_id] = strip(raw_code)

    def test_row_count_equals_eligible(self):
        # 1. Row count equals eligible count (245)
        self.assertEqual(len(self.features), 245)

    def test_packages_appear_verbatim(self):
        # 2. Every package listed appears verbatim in its reference
        for feat in self.features:
            task_id = feat["id"]
            code = self.ref_codes[task_id]
            for pkg in feat["packages"]:
                self.assertIn(pkg, code, f"Package {pkg} not found in reference for task {task_id}")

    def test_environments_appear_verbatim(self):
        # Every environment appears as \begin{name}
        for feat in self.features:
            task_id = feat["id"]
            code = self.ref_codes[task_id]
            for env in feat["envs"]:
                self.assertIn(f"\\begin{{{env}}}", code, f"Environment {env} not in code for task {task_id}")

    def test_determinism_and_sha256(self):
        # 3. Determinism and sha256 check
        with open(self.features_path, "rb") as f:
            h = hashlib.sha256(f.read()).hexdigest()
        self.assertEqual(h, "c284682dcb793a54b0936cb0709113af131e296395fb42d81144dacea7cf91d7")
        print("task_features.jsonl verified sha256:", h)

    def test_coverage_file_consistency(self):
        # Check coverage.json consistency
        cov_path = os.path.join("data", "texpert", "coverage.json")
        with open(cov_path, "r", encoding="utf-8") as f:
            cov = json.load(f)
        self.assertEqual(cov["total_eligible_tasks"], 245)
        self.assertEqual(cov["tasks_all_packages_inside_61"], 211)
        self.assertEqual(cov["share_tasks_all_packages_inside_61"], 0.8612)

if __name__ == "__main__":
    unittest.main()
