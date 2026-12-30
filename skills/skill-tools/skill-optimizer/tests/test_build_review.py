#!/usr/bin/env python3
"""Unit and CLI tests for skills/skill-tools/skill-optimizer/scripts/build_review.py."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))
import build_review


def write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


class TestLoaders(unittest.TestCase):
    """Tests for read_json, load_outputs, load_run, load_case, load_iteration, feedback, and benchmark."""

    def test_read_json_handles_valid_missing_and_invalid(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            valid = root / "valid.json"
            valid.write_text('{"a": 1}', encoding="utf-8")
            bad = root / "bad.json"
            bad.write_text("{not json", encoding="utf-8")

            self.assertEqual(build_review.read_json(valid), {"a": 1})
            self.assertEqual(build_review.read_json(root / "missing.json"), {})
            self.assertEqual(build_review.read_json(bad), {})

    def test_load_outputs_filters_metadata_inlines_media_and_handles_oversize(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "with_skill"
            cfg.mkdir()
            self.assertEqual(build_review.load_outputs(cfg), [])

            out = cfg / "outputs"
            (out / "sub").mkdir(parents=True)
            (out / "a_ok.md").write_text("# Title\nBody", encoding="utf-8")
            (out / "b_img.png").write_bytes(b"\x89PNG\r\n")
            (out / "c_doc.pdf").write_bytes(b"%PDF-1.4\n")
            (out / "d_sheet.xlsx").write_bytes(b"PK\x03\x04")
            (out / "e_huge.txt").write_bytes(b"x" * (build_review.MAX_INLINE_BYTES + 1))
            (out / "f_bin.json").write_bytes(b'{"a":\x00}')
            (out / "g_mega.bin").write_bytes(b"z" * (build_review.MAX_MEDIA_BYTES + 1))
            (out / "sub" / "h_long.txt").write_text("z" * (build_review.MAX_CHARS + 50), encoding="utf-8")
            # Executor metadata files must be excluded from outputs
            (out / "transcript.md").write_text("# Transcript", encoding="utf-8")
            (out / "user_notes.md").write_text("# Notes", encoding="utf-8")
            (out / "metrics.json").write_text('{"total_steps": 1}', encoding="utf-8")

            loaded = build_review.load_outputs(cfg)
            by_name = {item["name"]: item for item in loaded}
            self.assertNotIn("transcript.md", by_name)
            self.assertNotIn("user_notes.md", by_name)
            self.assertNotIn("metrics.json", by_name)
            self.assertEqual(len(loaded), 8)

            self.assertEqual(by_name["a_ok.md"]["kind"], "text")
            self.assertEqual(by_name["a_ok.md"]["content"], "# Title\nBody")
            self.assertFalse(by_name["a_ok.md"]["truncated"])

            self.assertEqual(by_name["b_img.png"]["kind"], "image")
            self.assertTrue(by_name["b_img.png"]["data_uri"].startswith("data:image/png;base64,"))

            self.assertEqual(by_name["c_doc.pdf"]["kind"], "pdf")
            self.assertTrue(by_name["c_doc.pdf"]["data_uri"].startswith("data:application/pdf;base64,"))

            self.assertEqual(by_name["d_sheet.xlsx"]["kind"], "binary")
            self.assertTrue(by_name["d_sheet.xlsx"]["data_uri"].startswith("data:application/"))

            self.assertEqual(by_name["e_huge.txt"]["kind"], "binary")
            self.assertEqual(by_name["e_huge.txt"]["note"], "not inlined")

            self.assertEqual(by_name["f_bin.json"]["kind"], "binary")
            self.assertEqual(by_name["f_bin.json"]["note"], "binary")

            self.assertEqual(by_name["g_mega.bin"]["kind"], "omitted")
            self.assertEqual(by_name["g_mega.bin"]["data_uri"], "")

            self.assertEqual(by_name["sub/h_long.txt"]["kind"], "text")
            self.assertEqual(len(by_name["sub/h_long.txt"]["content"]), build_review.MAX_CHARS)
            self.assertTrue(by_name["sub/h_long.txt"]["truncated"])

    def test_load_run_and_load_case_and_load_iteration(self):
        with tempfile.TemporaryDirectory() as tmp:
            iter_dir = Path(tmp) / "iteration-1"
            case1 = iter_dir / "case-1"
            write_json(
                case1 / "eval_metadata.json",
                {"eval_name": "Case One", "prompt": "Do X", "assertions": ["has Y"]},
            )
            (case1 / "old_skill" / "outputs").mkdir(parents=True)
            (case1 / "old_skill" / "outputs" / "note.txt").write_text("base", encoding="utf-8")
            write_json(
                case1 / "with_skill" / "run-1" / "grading.json",
                {
                    "expectations": [
                        {"text": "has Y", "passed": True, "evidence": "found"},
                        {"text": "no Z", "passed": False, "evidence": "missing"},
                    ],
                    "summary": {"pass_rate": 0.5},
                },
            )
            write_json(
                case1 / "with_skill" / "run-1" / "timing.json",
                {"total_tokens": 1500, "total_duration_seconds": 3.2},
            )
            (case1 / "with_skill" / "run-1" / "outputs").mkdir(parents=True)
            (case1 / "with_skill" / "run-1" / "outputs" / "res.md").write_text("ok", encoding="utf-8")
            (case1 / "ignored_dir").mkdir()

            # Empty case dir with no runs should be skipped by load_iteration
            (iter_dir / "case-empty").mkdir()

            cases = build_review.load_iteration(iter_dir)
            self.assertEqual(len(cases), 1)
            case = cases[0]
            self.assertEqual(case["name"], "Case One")
            self.assertEqual(case["prompt"], "Do X")
            self.assertEqual(case["assertions"], ["has Y"])
            # with_skill sorted before old_skill
            self.assertEqual([r["name"] for r in case["runs"]], ["with_skill/run-1", "old_skill"])
            r0 = case["runs"][0]
            self.assertTrue(r0["graded"])
            self.assertEqual((r0["passed"], r0["total"], r0["pass_rate"]), (1, 2, 0.5))
            self.assertEqual((r0["tokens"], r0["duration_s"]), (1500, 3.2))
            self.assertFalse(case["runs"][1]["graded"])

            self.assertEqual(build_review.load_iteration(None), [])
            self.assertEqual(build_review.load_iteration(Path(tmp) / "missing"), [])

    def test_load_previous_feedback_and_benchmark(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prev = root / "iter-1"
            write_json(
                prev / "feedback.json",
                {
                    "reviews": [
                        {"run_id": "case-1/with_skill", "feedback": "  missing axis label  "},
                        {"run_id": "case-2/with_skill", "feedback": "   "},
                    ],
                    "status": "complete",
                },
            )
            self.assertEqual(build_review.load_previous_feedback(None), {})
            self.assertEqual(build_review.load_previous_feedback(prev), {"case-1/with_skill": "missing axis label"})

            iter2 = root / "iter-2"
            iter2.mkdir()
            self.assertIsNone(build_review.load_benchmark(None, iter2))
            write_json(iter2 / "benchmark.json", {"run_summary": {"delta": {"pass_rate": "+0.25"}}})
            auto = build_review.load_benchmark(None, iter2)
            self.assertEqual(auto["run_summary"]["delta"]["pass_rate"], "+0.25")
            explicit = root / "custom-bench.json"
            write_json(explicit, {"notes": ["hi"]})
            self.assertEqual(build_review.load_benchmark(explicit, iter2), {"notes": ["hi"]})
            self.assertIsNone(build_review.load_benchmark(root / "missing.json", iter2))


class TestRenderingAndCLI(unittest.TestCase):
    """Tests for HTML rendering helpers and CLI entry points."""

    def test_esc(self):
        self.assertEqual(build_review.esc('<script>"&"'), "&lt;script&gt;&quot;&amp;&quot;")
        self.assertEqual(build_review.esc(None), "")
        self.assertEqual(build_review.esc(123), "123")

    def test_render_helpers_tabs_media_benchmark_and_feedback(self):
        run = {
            "id": "case-1/with_skill",
            "name": "with_skill",
            "graded": True,
            "passed": 1,
            "total": 2,
            "pass_rate": 0.5,
            "tokens": 1200,
            "duration_s": 2.5,
            "expectations": [
                {"text": "pass check", "passed": True, "evidence": "ev1"},
                {"text": "fail <tag>", "passed": False, "evidence": "ev2"},
            ],
            "outputs": [
                {"name": "out.txt", "kind": "text", "content": "hello <world>", "truncated": True, "data_uri": "", "size": 13, "note": ""},
                {"name": "plot.png", "kind": "image", "content": "", "truncated": False, "data_uri": "data:image/png;base64,AAAA", "size": 3, "note": ""},
                {"name": "deck.pdf", "kind": "pdf", "content": "", "truncated": False, "data_uri": "data:application/pdf;base64,BBBB", "size": 4, "note": ""},
                {"name": "data.xlsx", "kind": "binary", "content": "", "truncated": False, "data_uri": "data:application/octet-stream;base64,CCCC", "size": 4, "note": "not inlined"},
            ],
        }
        prev_run = {
            "name": "with_skill",
            "outputs": [("old.txt", "previous text", False)],
        }
        grades_html = build_review.render_grades(run)
        self.assertIn('<li class="pass"><b>PASS</b> pass check', grades_html)
        self.assertIn('<li class="fail"><b>FAIL</b> fail &lt;tag&gt;', grades_html)
        self.assertIn("No grading.json", build_review.render_grades({"graded": False}))

        outputs_html = build_review.render_outputs(run)
        self.assertIn("hello &lt;world&gt;", outputs_html)
        self.assertIn("(truncated for display)", outputs_html)
        self.assertIn('<img src="data:image/png;base64,AAAA"', outputs_html)
        self.assertIn('<iframe src="data:application/pdf;base64,BBBB"', outputs_html)
        self.assertIn('download="data.xlsx"', outputs_html)
        self.assertIn("No output files.", build_review.render_outputs({"outputs": []}))

        run_html = build_review.render_run(run, prev_run, prev_feedback="Needs <fixed> title")
        self.assertIn("1/2 assertions · pass rate 0.50 · 1,200 tokens · 2.5s", run_html)
        self.assertIn("Previous iteration output", run_html)
        self.assertIn("Previous iteration feedback:", run_html)
        self.assertIn("Needs &lt;fixed&gt; title", run_html)
        self.assertIn('data-run-id="case-1/with_skill"', run_html)

        benchmark = {
            "metadata": {"executor_model": "model-x", "runs_per_configuration": 2, "timestamp": "2026-11-29T00:00:00Z"},
            "run_summary": {
                "old_skill": {"pass_rate": {"mean": 0.5, "stddev": 0.0}, "time_seconds": {"mean": 4.0, "stddev": 0.5}, "tokens": {"mean": 1000, "stddev": 50}},
                "with_skill": {"pass_rate": {"mean": 1.0, "stddev": 0.0}, "time_seconds": {"mean": 3.0, "stddev": 0.2}, "tokens": {"mean": 900, "stddev": 40}},
                "delta": {"pass_rate": "+0.50", "time_seconds": "-1.0", "tokens": "-100"},
            },
            "runs": [
                {"eval_id": 1, "eval_name": "Case <1>", "configuration": "with_skill", "run_number": 1, "result": {"pass_rate": 1.0, "passed": 2, "failed": 0, "total": 2, "time_seconds": 3.0, "tokens": 900}},
            ],
            "notes": ["Check <script> escaping"],
        }
        cases = [
            {
                "id": "case-1",
                "name": "Demo Case",
                "prompt": "Prompt <text>",
                "assertions": ["assert 1"],
                "runs": [run],
            }
        ]
        previous = [{"id": "case-1", "runs": [prev_run]}]
        page = build_review.render_page(
            cases,
            previous,
            "my<skill>",
            Path("/tmp/iter-2"),
            benchmark=benchmark,
            previous_feedback={"case-1/with_skill": "Fix chart"},
        )
        self.assertTrue(page.startswith("<!DOCTYPE html>"))
        self.assertIn("<title>my&lt;skill&gt; — review</title>", page)
        self.assertIn('data-tab="outputs">Outputs (1)</button>', page)
        self.assertIn('data-tab="benchmark">Benchmark · loaded</button>', page)
        self.assertIn("Previous iteration feedback:", page)
        self.assertIn("Fix chart", page)
        self.assertIn("Analyst Notes", page)
        self.assertIn("Check &lt;script&gt; escaping", page)
        self.assertIn("Case &lt;1&gt;", page)
        self.assertIn("<th>With Skill</th><th>Old Skill</th><th>Delta</th>", page)
        self.assertIn("Export feedback.json", page)

    def test_cli_errors_and_success_with_benchmark_and_feedback(self):
        script = SCRIPTS_DIR / "build_review.py"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            res_missing = subprocess.run(
                [sys.executable, str(script), str(root / "missing")],
                capture_output=True,
                text=True, encoding="utf-8", errors="replace"
             )
            self.assertEqual(res_missing.returncode, 2)

            empty = root / "empty"
            empty.mkdir()
            res_empty = subprocess.run(
                [sys.executable, str(script), str(empty)],
                capture_output=True,
                text=True, encoding="utf-8", errors="replace"
             )
            self.assertEqual(res_empty.returncode, 2)

            iter1 = root / "my-skill" / "iteration-1"
            (iter1 / "case-1" / "with_skill" / "outputs").mkdir(parents=True)
            (iter1 / "case-1" / "with_skill" / "outputs" / "a.md").write_text("v1", encoding="utf-8")
            write_json(
                iter1 / "feedback.json",
                {"reviews": [{"run_id": "case-1/with_skill", "feedback": "Add summary"}]},
            )

            iter2 = root / "my-skill" / "iteration-2"
            (iter2 / "case-1" / "with_skill" / "outputs").mkdir(parents=True)
            (iter2 / "case-1" / "with_skill" / "outputs" / "a.md").write_text("v2", encoding="utf-8")
            (iter2 / "case-1" / "with_skill" / "outputs" / "transcript.md").write_text("internal trace", encoding="utf-8")
            bench_path = root / "bench.json"
            write_json(
                bench_path,
                {
                    "run_summary": {
                        "with_skill": {"pass_rate": {"mean": 1.0, "stddev": 0.0}, "time_seconds": {"mean": 2.0, "stddev": 0.0}, "tokens": {"mean": 500, "stddev": 0}},
                        "without_skill": {"pass_rate": {"mean": 0.0, "stddev": 0.0}, "time_seconds": {"mean": 2.0, "stddev": 0.0}, "tokens": {"mean": 400, "stddev": 0}},
                        "delta": {"pass_rate": "+1.00", "time_seconds": "+0.0", "tokens": "+100"},
                    },
                    "notes": ["All assertions passed with skill."],
                },
            )
            out_html = root / "out" / "review.html"

            res_ok = subprocess.run(
                [
                    sys.executable,
                    str(script),
                    str(iter2),
                    "--skill-name",
                    "custom-skill",
                    "--previous-iteration",
                    str(iter1),
                    "--benchmark",
                    str(bench_path),
                    "-o",
                    str(out_html),
                ],
                capture_output=True,
                text=True, encoding="utf-8", errors="replace"
             )
            self.assertEqual(res_ok.returncode, 0, res_ok.stderr)
            self.assertIn("(1 cases, 1 runs)", res_ok.stdout)
            rendered = out_html.read_text(encoding="utf-8")
            self.assertIn("custom-skill — review", rendered)
            self.assertIn("Add summary", rendered)
            self.assertIn("All assertions passed with skill.", rendered)
            self.assertNotIn("internal trace", rendered)


if __name__ == "__main__":
    unittest.main(verbosity=2)
