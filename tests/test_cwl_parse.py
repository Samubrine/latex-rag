import unittest
import os
import sys

# Ensure src is on path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from cwl_parse import parse_cwl_file

class TestCwlParse(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cwl_path = os.path.join("data", "cwl", "algpseudocode.cwl")
        cls.nodes, cls.edges, cls.skipped = parse_cwl_file(cwl_path, "algpseudocode")

    def test_package_node(self):
        # 1. Package node for algpseudocode exists
        pkg_nodes = [n for n in self.nodes if n["node_type"] == "PKG" and n["id"] == "algpseudocode"]
        self.assertEqual(len(pkg_nodes), 1)
        self.assertEqual(pkg_nodes[0]["evidence"]["file"], "algpseudocode.cwl")

    def test_requires_dep_ifthen(self):
        # 2. Line 4: #include:ifthen yields REQUIRES_DEP to ifthen
        dep_edges = [e for e in self.edges if e["edge_type"] == "REQUIRES_DEP" and e["dst"] == "ifthen"]
        self.assertTrue(len(dep_edges) >= 1)
        self.assertEqual(dep_edges[0]["evidence"]["file"], "algpseudocode.cwl")
        self.assertEqual(dep_edges[0]["evidence"]["line"], 4)

    def test_requires_dep_algorithmicx(self):
        # 3. Line 5: #include:algorithmicx yields REQUIRES_DEP to algorithmicx
        dep_edges = [e for e in self.edges if e["edge_type"] == "REQUIRES_DEP" and e["dst"] == "algorithmicx"]
        self.assertTrue(len(dep_edges) >= 1)
        self.assertEqual(dep_edges[0]["evidence"]["file"], "algpseudocode.cwl")
        self.assertEqual(dep_edges[0]["evidence"]["line"], 5)

    def test_scoped_to_if_algorithmic(self):
        # 4. Line 28: \If{condition}#/algorithmic must yield SCOPED_TO to ENV algorithmic
        scoped = [e for e in self.edges if e["edge_type"] == "SCOPED_TO" and e["src"] == "\\If" and e["dst"] == "algorithmic"]
        self.assertTrue(len(scoped) >= 1)
        self.assertEqual(scoped[0]["evidence"]["file"], "algpseudocode.cwl")
        self.assertEqual(scoped[0]["evidence"]["line"], 28)

    def test_scoped_to_procedure_algorithmic(self):
        # 5. Line 33: \Procedure{name}{params}#/algorithmic must yield SCOPED_TO to algorithmic
        scoped = [e for e in self.edges if e["edge_type"] == "SCOPED_TO" and e["src"] == "\\Procedure" and e["dst"] == "algorithmic"]
        self.assertTrue(len(scoped) >= 1)
        self.assertEqual(scoped[0]["evidence"]["file"], "algpseudocode.cwl")
        self.assertEqual(scoped[0]["evidence"]["line"], 33)

    def test_requires_pkg_procedure(self):
        # 6. \Procedure command requires pkg algpseudocode
        req_pkg = [e for e in self.edges if e["edge_type"] == "REQUIRES_PKG" and e["src"] == "\\Procedure" and e["dst"] == "algpseudocode"]
        self.assertTrue(len(req_pkg) >= 1)
        self.assertEqual(req_pkg[0]["evidence"]["file"], "algpseudocode.cwl")

    def test_arg_schema_procedure(self):
        # 7. \Procedure signature {name}{params} yields ARG_SCHEMA with 2 required arguments
        arg_edges = [e for e in self.edges if e["edge_type"] == "ARG_SCHEMA" and e["src"] == "\\Procedure"]
        self.assertTrue(len(arg_edges) >= 1)
        args = arg_edges[0]["args"]
        self.assertEqual(len(args), 2)
        self.assertEqual(args[0], {"type": "req", "name": "name"})
        self.assertEqual(args[1], {"type": "req", "name": "params"})

    def test_arg_schema_for(self):
        # 8. \For signature {condition} yields ARG_SCHEMA with 1 required argument
        arg_edges = [e for e in self.edges if e["edge_type"] == "ARG_SCHEMA" and e["src"] == "\\For"]
        self.assertTrue(len(arg_edges) >= 1)
        args = arg_edges[0]["args"]
        self.assertEqual(len(args), 1)
        self.assertEqual(args[0], {"type": "req", "name": "condition"})

if __name__ == "__main__":
    unittest.main()
