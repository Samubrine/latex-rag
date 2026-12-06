#!/usr/bin/env python3
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "e1"))
from error_guidance import GraphKnowledge, format_prompt_guidance


class TestErrorGuidance(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.gk = GraphKnowledge()

    def test_option_dependent_xcolor_table(self) -> None:
        code = "\\documentclass{article}\n\\usepackage{xcolor}\n\\begin{document}\n\\rowcolor{gray} a & b\n\\end{document}"
        res = self.gk.retrieve(code, "Undefined control sequence.", "l.4 \\rowcolor\n")
        self.assertEqual(res["texfix_category"], "UndefinedControlSequence")
        self.assertTrue(any("xcolor" in f and "[table]" in f and "colortbl" in f for f in res["facts"]))

    def test_conflicts_with(self) -> None:
        code = "\\documentclass{article}\n\\usepackage{algorithm}\n\\usepackage{algorithm2e}\n\\begin{document}x\\end{document}"
        res = self.gk.retrieve(code, "LaTeX Error: Command \\algorithm already defined.", "")
        self.assertEqual(res["texfix_category"], "PackageOptionClash")
        self.assertTrue(any("CONFLICTS_WITH" in f and "algorithm2e" in f for f in res["facts"]))

    def test_load_before(self) -> None:
        code = "\\documentclass{article}\n\\usepackage{cleveref}\n\\usepackage{hyperref}\n\\begin{document}x\\end{document}"
        res = self.gk.retrieve(code, "Package cleveref Error: cleveref must be loaded after hyperref.", "")
        self.assertEqual(res["texfix_category"], "PreambleMisuse")
        self.assertTrue(any("LOAD_BEFORE" in f and "hyperref" in f and "cleveref" in f for f in res["facts"]))

    def test_chapter_v3_fix(self) -> None:
        code = "\\documentclass{article}\n\\begin{document}\n\\chapter{Intro}\n\\end{document}"
        res = self.gk.retrieve(code, "Undefined control sequence.", "l.3 \\chapter\n")
        joined = "\n".join(res["facts"])
        self.assertIn("book", joined)
        self.assertNotIn("LATEX_CORE", joined)

    def test_edge_dropout_reduces_edges(self) -> None:
        gk_drop = GraphKnowledge(drop_edge_fraction=0.3, seed=42)
        full_count = sum(len(v) for v in self.gk.cmd_pkg.values())
        drop_count = sum(len(v) for v in gk_drop.cmd_pkg.values())
        self.assertLess(drop_count, full_count)

    def test_format_prompt_guidance(self) -> None:
        code = "\\documentclass{article}\n\\begin{document}\n\\captionof{figure}{hi}\n\\end{document}"
        res = self.gk.retrieve(code, "Undefined control sequence.", "l.3 \\captionof\n")
        txt = format_prompt_guidance(res)
        self.assertIn("UndefinedControlSequence", txt)
        self.assertIn("caption", txt)

    def test_xcolor_dvipsnames_and_svgnames(self) -> None:
        code = "\\documentclass{article}\n\\usepackage{xcolor}\n\\begin{document}\n\\textcolor{RoyalBlue}{Hi}\n\\end{document}"
        res = self.gk.retrieve(code, "Package xcolor Error: Undefined color `RoyalBlue'.", "")
        self.assertTrue(any("dvipsnames" in f for f in res["facts"]))

    def test_multiline_undefined_cmd(self) -> None:
        code = "\\documentclass{article}\n\\begin{document}\n\\chapter{Intro}\n\\end{document}"
        log = "! Undefined control sequence.\nl.3 \\chapter\n            {Intro}\n"
        res = self.gk.retrieve(code, "Undefined control sequence.", log)
        self.assertTrue(any("book" in f for f in res["facts"]))


if __name__ == "__main__":
    unittest.main()
