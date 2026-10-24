import unittest
import os
import sys
import json

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

class TestCwlParseV2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Load records from data/graph_candidates_v2.jsonl
        graph_path = os.path.join("data", "graph_candidates_v2.jsonl")
        cls.nodes = []
        cls.edges = []
        with open(graph_path, "r", encoding="utf-8") as f:
            for line in f:
                rec = json.loads(line)
                if rec.get("type") == "NODE":
                    cls.nodes.append(rec)
                elif rec.get("type") == "EDGE":
                    cls.edges.append(rec)

    def test_no_duplicate_nodes(self):
        # 1. No duplicate (node_type, id) rows
        keys = set()
        duplicates = []
        for n in self.nodes:
            k = (n["node_type"], n["id"])
            if k in keys:
                duplicates.append(k)
            keys.add(k)
        self.assertEqual(len(duplicates), 0, f"Found duplicate nodes: {duplicates[:10]}")

    def test_state_algorithmic_resolution(self):
        # 2. (\State, algorithmic) resolves to package algpseudocode via include closure (via_include = algorithmicx)
        state_edges = [
            e for e in self.edges 
            if e.get("edge_type") == "REQUIRES_PKG" and e.get("src") == "\\State" and e.get("dst") == "algorithmicx"
        ]
        self.assertTrue(len(state_edges) >= 1)
        self.assertEqual(state_edges[0].get("via_include"), "algpseudocode")

        scoped_state = [
            e for e in self.edges
            if e.get("edge_type") == "SCOPED_TO" and e.get("src") == "\\State" and e.get("dst") == "algorithmic"
        ]
        self.assertTrue(len(scoped_state) >= 1)

    def test_forbidden_commands_not_in_algpseudocode(self):
        # 3. \STATE, \RETURN, \KwData, \KwResult have NO REQUIRES_PKG edge to algpseudocode
        forbidden = ["\\STATE", "\\RETURN", "\\KwData", "\\KwResult"]
        clashes = [
            e for e in self.edges
            if e.get("edge_type") == "REQUIRES_PKG" and e.get("src") in forbidden and e.get("dst") == "algpseudocode"
        ]
        self.assertEqual(len(clashes), 0, f"Unexpected commands under algpseudocode: {clashes}")

    def test_kwdata_kwresult_in_algorithm2e(self):
        # 4. \KwData and \KwResult have REQUIRES_PKG to algorithm2e
        kwdata = [e for e in self.edges if e.get("edge_type") == "REQUIRES_PKG" and e.get("src") == "\\KwData" and e.get("dst") == "algorithm2e"]
        kwresult = [e for e in self.edges if e.get("edge_type") == "REQUIRES_PKG" and e.get("src") == "\\KwResult" and e.get("dst") == "algorithm2e"]
        self.assertTrue(len(kwdata) >= 1)
        self.assertTrue(len(kwresult) >= 1)

    def test_hyperref_backref_conditional(self):
        # 5. (hyperref -> backref) has condition "backref"
        backref = [e for e in self.edges if e.get("edge_type") == "REQUIRES_DEP" and e.get("src") == "hyperref" and e.get("dst") == "backref"]
        self.assertTrue(len(backref) >= 1)
        self.assertEqual(backref[0].get("condition"), "backref")

    def test_hyperref_url_unconditional(self):
        # 6. (hyperref -> url) has condition null
        url_dep = [e for e in self.edges if e.get("edge_type") == "REQUIRES_DEP" and e.get("src") == "hyperref" and e.get("dst") == "url"]
        self.assertTrue(len(url_dep) >= 1)
        self.assertIsNone(url_dep[0].get("condition"))

    def test_evidence_on_every_record(self):
        # 7. Every record has evidence with file and line, and source == 'cwl'
        for rec in self.nodes + self.edges:
            ev = rec.get("evidence")
            self.assertIsNotNone(ev)
            self.assertIn("file", ev)
            self.assertIn("line", ev)
            self.assertEqual(rec.get("source"), "cwl")

    def test_no_forbidden_edge_types(self):
        # 8. Still NO CONFLICTS_WITH / LOAD_BEFORE
        forbidden_types = {"CONFLICTS_WITH", "LOAD_BEFORE"}
        for e in self.edges:
            self.assertNotIn(e.get("edge_type"), forbidden_types)

if __name__ == "__main__":
    unittest.main()
