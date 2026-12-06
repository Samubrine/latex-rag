#!/usr/bin/env python3
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "e1"))
from error_guidance import GraphKnowledge
from run_loop import parse_opencode_events, parse_sse_stream, run_pair_for_item
from score_loop import summarize_runs


class TestLoopHarness(unittest.TestCase):
    def test_mock_multi_round_loop_and_scorer(self) -> None:
        gk = GraphKnowledge()
        items = [
            dict(
                key="MOCK_1",
                task="Colored table",
                broken_code="\\documentclass{article}\n\\usepackage{xcolor}\n\\begin{document}\n\\rowcolor{gray} a\\\\\n\\end{document}",
                golden_code="\\documentclass{article}\n\\usepackage[table]{xcolor}\n\\begin{document}\n\\rowcolor{gray} a\\\\\n\\end{document}",
                err="Undefined control sequence.",
                log="! Undefined control sequence.\nl.4 \\rowcolor\n",
            ),
            dict(
                key="MOCK_2",
                task="Chapter in report",
                broken_code="\\documentclass{article}\n\\begin{document}\n\\chapter{Intro}\nHello\n\\end{document}",
                golden_code="\\documentclass{report}\n\\begin{document}\n\\chapter{Intro}\nHello\n\\end{document}",
                err="Undefined control sequence.",
                log="! Undefined control sequence.\nl.3 \\chapter\n",
            ),
        ]

        def mock_call(prompt: str) -> dict:
            # Succeeds on round 1 only when TeXGraph facts are present; SELF_DEBUG needs round 2
            if "Verified TeXGraph facts:" in prompt and ("colortbl" in prompt or "book, report" in prompt):
                if "MOCK_1" in prompt or "rowcolor" in prompt:
                    code = items[0]["golden_code"]
                else:
                    code = items[1]["golden_code"]
                return dict(ok=True, text=f"```latex\n{code}\n```", usage={"total_tokens": 100}, finish="stop")
            if "repair round 2" in prompt and "Chapter in report" in prompt:
                return dict(ok=True, text=f"```latex\n{items[1]['golden_code']}\n```", usage={"total_tokens": 120}, finish="stop")
            broken = items[0]["broken_code"] if "Colored table" in prompt else items[1]["broken_code"]
            return dict(ok=True, text=f"```latex\n{broken}\n```", usage={"total_tokens": 100}, finish="stop")

        def mock_compile(code: str):
            ok = ("[table]{xcolor}" in code) or ("\\documentclass{report}" in code)
            return (ok, "" if ok else "Undefined control sequence.", "" if ok else "! Undefined control sequence.\n")

        all_rows = []
        for it in items:
            rows = run_pair_for_item(it, ["SELF_DEBUG", "SELF_DEBUG_GRAPH"], 3, gk, mock_call, mock_compile, {}, "mock")
            all_rows.extend(rows)

        summary = summarize_runs(items, all_rows)
        self.assertEqual(summary["arms"]["SELF_DEBUG_GRAPH"]["compiled"], 2)
        self.assertEqual(summary["arms"]["SELF_DEBUG_GRAPH"]["mean_rounds_when_compiled"], 1.0)
        self.assertEqual(summary["arms"]["SELF_DEBUG"]["compiled"], 1)
        self.assertEqual(summary["paired"]["SELF_DEBUG_vs_SELF_DEBUG_GRAPH"]["b_only"], 1)
        self.assertEqual(summary["paired"]["SELF_DEBUG_vs_SELF_DEBUG_GRAPH"]["a_only"], 0)

    def test_parse_opencode_events(self) -> None:
        sample = "\n".join([
            '{"type":"step_start","part":{"type":"step-start"}}',
            '{"type":"text","part":{"type":"text","text":"```latex\\n\\\\documentclass{article}\\n```"}}',
            '{"type":"step_finish","part":{"type":"step-finish","reason":"stop","tokens":{"total":30100,"input":29000,"output":40,"reasoning":60}}}',
        ])
        text, usage, finish = parse_opencode_events(sample)
        self.assertIn("documentclass", text)
        self.assertEqual(finish, "stop")
        self.assertEqual(usage["completion_tokens"], 100)
        self.assertEqual(usage["total_tokens"], 30100)

    def test_parse_sse_stream(self) -> None:
        chunks = [
            b'data: {"choices":[{"delta":{"content":"```latex\\n"}}]}\n',
            b'data: {"choices":[{"delta":{"content":"\\\\documentclass{article}\\n```"},"finish_reason":"stop"}],"usage":{"prompt_tokens":10,"completion_tokens":5,"total_tokens":15}}\n',
            b"data: [DONE]\n",
        ]
        res = parse_sse_stream(chunks)
        self.assertTrue(res["ok"])
        self.assertIn("documentclass", res["text"])
        self.assertEqual(res["finish"], "stop")
        self.assertEqual(res["usage"]["total_tokens"], 15)


if __name__ == "__main__":
    unittest.main()
