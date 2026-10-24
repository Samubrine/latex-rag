import unittest
import os
import sys
import json
import hashlib
import re

class TestModifiedTasksV2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks_path = os.path.join("data", "modified", "tasks_v1.jsonl")
        cls.rows = []
        with open(cls.tasks_path, "r", encoding="utf-8") as f:
            for line in f:
                cls.rows.append(json.loads(line))

    def test_oracle_status_rule(self):
        # Rule from 004-b: an unverified oracle is not a pass. Report status NEEDS-CLAUDE-ORACLE.
        print("Compile gate status: NEEDS-CLAUDE-ORACLE (queued in handoff/outbox/004-b-compile-queue.jsonl)")

    def test_no_markdown_fences(self):
        # Assert no markdown fence in any field
        for row in self.rows:
            for k, v in row.items():
                if isinstance(v, str):
                    self.assertNotIn("```", v, f"Found markdown fence in {row['id']} field {k}")

    def test_checks_hold_on_references(self):
        # Each check holds on its own reference
        for row in self.rows:
            code = row["reference_code"]
            for chk in row["checks"]:
                ctype = chk["type"]
                if ctype == "contains_env":
                    env_str = f"\\begin{{{chk['name']}}}"
                    self.assertIn(env_str, code, f"Check failed for env {chk['name']} in {row['id']}")
                elif ctype == "contains_cmd":
                    cmd_str = chk["name"]
                    self.assertIn(cmd_str, code, f"Check failed for cmd {cmd_str} in {row['id']}")
                elif ctype == "literal_present":
                    lit_str = chk["text"]
                    self.assertIn(lit_str, code, f"Check failed for literal {lit_str} in {row['id']}")

    def test_trivial_flag_on_document_env(self):
        for row in self.rows:
            for chk in row["checks"]:
                if chk.get("type") == "contains_env" and chk.get("name") == "document":
                    self.assertTrue(chk.get("trivial"), f"document env not marked trivial in {row['id']}")

    def test_complete_literal_replacement(self):
        # Verify that for each task, the old literal was replaced completely and does not remain in reference code
        for row in self.rows:
            # find notes
            m = re.search(r"T1 rename: '([^']+)' -> '([^']+)'", row["notes"])
            self.assertIsNotNone(m)
            old_lit = m.group(1)
            new_lit = m.group(2)
            # new_lit in code and instr
            self.assertIn(new_lit, row["instruction"])
            self.assertIn(new_lit, row["reference_code"])
            # old_lit does not remain as full word in reference_code
            pattern = r'\b' + re.escape(old_lit) + r'\b'
            self.assertFalse(bool(re.search(pattern, row["reference_code"])), f"Old literal {old_lit} still in code for {row['id']}")

    def test_determinism_and_hash(self):
        with open(self.tasks_path, "rb") as f:
            h = hashlib.sha256(f.read()).hexdigest()
        self.assertEqual(h, "8ee9345f1eb9ff1c07797373304f81f7979d6a8137854b40d6a0d15d86d6f411")
        print("tasks_v1.jsonl verified sha256:", h)

if __name__ == "__main__":
    unittest.main()
