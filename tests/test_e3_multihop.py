#!/usr/bin/env python3
import collections
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
E3_DATA = ROOT / "data" / "e3_multihop_faults.jsonl"


class TestE3Multihop(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        with open(E3_DATA, encoding="utf-8") as fh:
            cls.rows = [json.loads(l) for l in fh]

    def test_count_and_balance(self) -> None:
        self.assertEqual(len(self.rows), 40)
        cats = collections.Counter(r["category"] for r in self.rows)
        self.assertEqual(cats, {"option_dep": 10, "conflicts_with": 10, "load_before": 10, "class_only": 10})

    def test_all_broken_fail_and_all_golden_compile(self) -> None:
        for r in self.rows:
            self.assertFalse(r["tl2023_broken_ok"], f"{r['key']} compiled when broken on TL2023")
            self.assertTrue(r["tl2023_golden_ok"], f"{r['key']} failed golden fix on TL2023")
            self.assertFalse(r["tl2026_broken_ok"], f"{r['key']} compiled when broken on TL2026")
            self.assertTrue(r["tl2026_golden_ok"], f"{r['key']} failed golden fix on TL2026")

    def test_every_item_has_graph_facts(self) -> None:
        for r in self.rows:
            self.assertTrue(len(r["facts"]) >= 1, f"{r['key']} missing graph facts")


if __name__ == "__main__":
    unittest.main()
