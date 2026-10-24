import unittest
import os
import json

class TestClsFast(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        v3_path = os.path.join("data", "graph_candidates_v3.jsonl")
        cls.nodes = []
        cls.edges = []
        with open(v3_path, "r", encoding="utf-8") as f:
            for line in f:
                rec = json.loads(line)
                if rec.get("type") == "NODE":
                    cls.nodes.append(rec)
                elif rec.get("type") == "EDGE":
                    cls.edges.append(rec)

    def test_zero_duplicate_nodes(self):
        keys = set()
        for n in self.nodes:
            k = (n["node_type"], n["id"])
            self.assertNotIn(k, keys)
            keys.add(k)

    def test_section_resolution(self):
        sec_edges = [e for e in self.edges if e.get("src") == "\\section" and e.get("edge_type") == "REQUIRES_CLS"]
        self.assertTrue(len(sec_edges) >= 1)
        dests = [e["dst"] for e in sec_edges]
        print("section destinations:", dests)
        self.assertIn("LATEX_CORE", dests)

    def test_chapter_resolution(self):
        chap_edges = [e for e in self.edges if e.get("src") == "\\chapter" and e.get("edge_type") == "REQUIRES_CLS"]
        dests = [e["dst"] for e in chap_edges]
        print("chapter destinations:", dests)
        self.assertNotIn("article", dests)

    def test_table_figure_resolution(self):
        tab_edges = [e for e in self.edges if e.get("src") in ["table", "figure"] and e.get("edge_type") == "REQUIRES_CLS"]
        self.assertTrue(len(tab_edges) >= 2)
        print("table/figure destinations:", [(e["src"], e["dst"]) for e in tab_edges])

if __name__ == "__main__":
    unittest.main()
