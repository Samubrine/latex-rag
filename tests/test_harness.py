import unittest
import os
import sys
import json
import hashlib
import shutil

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from harness.tasks import load_jsonl_tasks, load_texpert_xlsx, strip_code
from harness.manifest import build_manifest, ensure_freeze_gate, FREEZE_FILE
from harness.model_adapter import MockModel, CliModel
from harness.extract import extract_latex
from harness.log import RunLogger
from harness.score import clopper_pearson, evaluate_checks, calculate_metrics, write_compile_queue
from harness.arms import build_prompt_B1, build_prompt_B2

class TestHarness(unittest.TestCase):
    def test_clopper_pearson_intervals(self):
        # Interval function checked against known values:
        # 0/10 -> [0, 0.308], 10/10 -> [0.692, 1], 5/10 -> [0.187, 0.813], to 3 decimals
        self.assertEqual(clopper_pearson(0, 10), (0.0, 0.308))
        self.assertEqual(clopper_pearson(10, 10), (0.692, 1.0))
        self.assertEqual(clopper_pearson(5, 10), (0.187, 0.813))

    def test_extract_latex_fences(self):
        # 1. Fence without newline
        t1 = "```latex\\documentclass{article}\\begin{document}Hi\\end{document}```"
        self.assertEqual(extract_latex(t1), "\\documentclass{article}\\begin{document}Hi\\end{document}")
        # 2. Two fenced blocks (should take longest)
        t2 = "Intro\n```latex\n\\short\n```\nMore\n```latex\n\\documentclass{article}\\begin{document}Long block\\end{document}\n```"
        self.assertIn("Long block", extract_latex(t2))
        # 3. No fence
        t3 = "\\documentclass{article}\\begin{document}Clean\\end{document}"
        self.assertEqual(extract_latex(t3), t3)
        # 4. Unterminated fence
        t4 = "```latex\n\\documentclass{article}\n\\begin{document}Unterminated"
        self.assertEqual(extract_latex(t4), "\\documentclass{article}\n\\begin{document}Unterminated")

    def test_mock_model_and_cli_stub(self):
        tasks = [
            {"id": "T1", "instruction": "Task 1", "reference_code": "\\documentclass{article}\\begin{document}Ref1\\end{document}"}
        ]
        lookup = {t["id"]: t for t in tasks}
        mock = MockModel(lookup)
        res_ref = mock.generate("prompt", "mock", {"task_id": "T1", "mode": "reference"})
        self.assertIn("Ref1", res_ref["text"])
        res_broken = mock.generate("prompt", "mock", {"task_id": "T1", "mode": "broken"})
        self.assertIn("undefined_broken_env", res_broken["text"])

        cli = CliModel()
        with self.assertRaises(NotImplementedError):
            cli.generate("prompt", "cli")

    def test_end_to_end_dry_run_and_determinism(self):
        # End-to-end dry run on 10 tasks with MockModel
        tasks_raw = load_jsonl_tasks("data/modified/tasks_handwritten_v1.jsonl")[:10]
        lookup = {t["id"]: t for t in tasks_raw}
        mock = MockModel(lookup)

        # 1. Run 1
        manifest1 = build_manifest(tasks_raw, "B1", "mock_v1", 20261019, build_prompt_B1)
        m1_hash = hashlib.sha256(json.dumps(manifest1).encode("utf-8")).hexdigest()

        # Run 2
        manifest2 = build_manifest(tasks_raw, "B1", "mock_v1", 20261019, build_prompt_B1)
        m2_hash = hashlib.sha256(json.dumps(manifest2).encode("utf-8")).hexdigest()
        self.assertEqual(m1_hash, m2_hash, "Manifest generation not deterministic")

        # Test logger with run_id
        run_id_ref = "dry_run_ref_001"
        if os.path.exists(os.path.join("runs", run_id_ref)):
            shutil.rmtree(os.path.join("runs", run_id_ref))

        logger = RunLogger(run_id_ref)
        outputs_ref = {}
        for m in manifest1:
            t = lookup[m["task_id"]]
            gen = mock.generate(m["prompt"], m["model_id"], {"task_id": m["task_id"], "mode": "reference"})
            clean = extract_latex(gen["text"])
            outputs_ref[m["task_id"]] = clean
            logger.log(m["task_id"], m["model_id"], "mock", m["arm"], m["prompt_sha256"], clean)

        # Refusal to overwrite run_id
        with self.assertRaises(FileExistsError):
            RunLogger(run_id_ref)

        # Queue writing
        queue_path = write_compile_queue(run_id_ref, outputs_ref)
        self.assertTrue(os.path.exists(queue_path))

        # Checks evaluation
        checks_pass_count = 0
        for t in tasks_raw:
            all_pass, details = evaluate_checks(outputs_ref[t["id"]], t.get("checks", []))
            if all_pass:
                checks_pass_count += 1
        self.assertEqual(checks_pass_count, 10, "All reference checks should pass on reference output")

        metrics = calculate_metrics(10, checks_pass_count, 10)
        self.assertEqual(metrics["compile_ci_95"], (0.692, 1.0))
        self.assertEqual(metrics["check_ci_95"], (0.692, 1.0))

    def test_freeze_gate(self):
        # Freeze gate refuses on a modified task file
        test_task_file = "config/test_task_temp.jsonl"
        with open(test_task_file, "w", encoding="utf-8") as f:
            f.write("content 1\n")

        # Freeze it
        if os.path.exists(FREEZE_FILE):
            os.remove(FREEZE_FILE)
        ensure_freeze_gate([test_task_file])

        # Verify passes when unmodified
        ensure_freeze_gate([test_task_file])

        # Modify file
        with open(test_task_file, "w", encoding="utf-8") as f:
            f.write("content 2 modified\n")

        # Verify raises ValueError
        with self.assertRaises(ValueError):
            ensure_freeze_gate([test_task_file])

        os.remove(test_task_file)

if __name__ == "__main__":
    unittest.main()
