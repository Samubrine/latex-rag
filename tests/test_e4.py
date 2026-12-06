import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "e1"))
sys.path.insert(0, str(ROOT / "src" / "e4"))

from build_e4 import build_p3_facts, extract_log_excerpt, replace_facts_block  # noqa: E402
from error_guidance import GraphKnowledge  # noqa: E402
import json  # noqa: E402


class TestE4Build(unittest.TestCase):
    def test_zero_drop_matches_pilot3_prompts_exactly(self):
        items = json.loads((ROOT / "runs" / "pilot3" / "items.json").read_text(encoding="utf-8"))
        item_by_id = {f"P3_{it['model']}_{it['cls']}_{it['id']}": it for it in items}
        prompts = [
            json.loads(l)
            for l in (ROOT / "runs" / "pilot3" / "prompts.jsonl").read_text(encoding="utf-8").splitlines()
            if l.strip()
        ]
        r2_inf = [p for p in prompts if p["arm"] == "R2_ERR_GRAPH" and p.get("informative")]
        self.assertEqual(len(r2_inf), 89)
        gk = GraphKnowledge(drop_edge_fraction=0.0, seed=0)
        for p in r2_inf:
            it = item_by_id[p["task_id"]]
            log = extract_log_excerpt(p["prompt"])
            facts = build_p3_facts(gk, it["code"], log, it["err"])
            rebuilt = replace_facts_block(p["prompt"], facts)
            self.assertEqual(rebuilt, p["prompt"], msg=f"Mismatch on {p['task_id']}")

    def test_replace_facts_empty_uses_canonical_header(self):
        sample = (
            "Task:\nCode:\n"
            "Verified facts from a LaTeX knowledge graph (package/class definitions and compile-tested load rules) "
            "that are relevant to this code:\n"
            "- `\\captionof` is provided by package(s): caption (none of these is loaded)"
            "\n\nFix the code so that it compiles with pdflatex and still does the task."
        )
        out = replace_facts_block(sample, [])
        self.assertIn("none of the names in this code or error match a known fact.", out)
        self.assertNotIn("\\captionof", out)

    def test_monotonic_drop_edge_counts(self):
        prompts = [
            json.loads(l)
            for l in (ROOT / "runs" / "e4" / "prompts_meta.jsonl").read_text(encoding="utf-8").splitlines()
            if l.strip()
        ]
        self.assertEqual(len(prompts), 89 * 9)
        changed_by_frac = {0.1: 0, 0.2: 0, 0.3: 0}
        for r in prompts:
            if r["changed_from_full"]:
                changed_by_frac[r["drop_edge_fraction"]] += 1
        self.assertLess(changed_by_frac[0.1], changed_by_frac[0.2])
        self.assertLessEqual(changed_by_frac[0.2], changed_by_frac[0.3])


if __name__ == "__main__":
    unittest.main()
