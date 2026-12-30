#!/usr/bin/env python3
"""Offline unit and CLI tests for skills/skill-tools/skill-optimizer/scripts/run_trigger_eval.py."""

import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))
import run_trigger_eval


class TestFrontmatterAndSplit(unittest.TestCase):
    """Tests for stdlib frontmatter parsing and deterministic stratified splitting."""

    def test_parse_skill_frontmatter_variants(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)

            s_double = root / "d1"
            s_double.mkdir()
            (s_double / "SKILL.md").write_text(
                '---\nname: "demo-skill"\ndescription: "Line with \\"quotes\\" and: colons"\n---\nBody\n',
                encoding="utf-8",
            )
            self.assertEqual(
                run_trigger_eval.parse_skill_frontmatter(s_double),
                ("demo-skill", 'Line with "quotes" and: colons'),
            )

            s_single = root / "s1"
            s_single.mkdir()
            (s_single / "SKILL.md").write_text(
                "---\nname: 'single-skill'\ndescription: 'It''s valid here'\n---\n",
                encoding="utf-8",
            )
            self.assertEqual(
                run_trigger_eval.parse_skill_frontmatter(s_single),
                ("single-skill", "It's valid here"),
            )

            s_pipe = root / "p1"
            s_pipe.mkdir()
            (s_pipe / "SKILL.md").write_text(
                "---\nname: block-skill\ndescription: |\n  First line\n  Second line\n---\n",
                encoding="utf-8",
            )
            self.assertEqual(
                run_trigger_eval.parse_skill_frontmatter(s_pipe),
                ("block-skill", "First line\nSecond line"),
            )

            s_fold = root / "f1"
            s_fold.mkdir()
            (s_fold / "SKILL.md").write_text(
                "---\nname: fold-skill\ndescription: >-\n  Wrapped part one\n  wrapped part two.\n\n  Next para.\n---\n",
                encoding="utf-8",
            )
            self.assertEqual(
                run_trigger_eval.parse_skill_frontmatter(s_fold),
                ("fold-skill", "Wrapped part one wrapped part two.\n\nNext para."),
            )

            with self.assertRaises(ValueError):
                run_trigger_eval.parse_skill_frontmatter(root / "missing")

            s_bad = root / "bad"
            s_bad.mkdir()
            (s_bad / "SKILL.md").write_text("# No frontmatter\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                run_trigger_eval.parse_skill_frontmatter(s_bad)

    def test_split_eval_set_stratified_and_deterministic(self):
        items = (
            [{"query": f"pos-{i}", "should_trigger": True} for i in range(10)]
            + [{"query": f"neg-{i}", "should_trigger": False} for i in range(10)]
        )
        train1, test1 = run_trigger_eval.split_eval_set(items, holdout=0.4, seed=42)
        train2, test2 = run_trigger_eval.split_eval_set(items, holdout=0.4, seed=42)
        self.assertEqual((train1, test1), (train2, test2))
        self.assertEqual(len(train1), 12)
        self.assertEqual(len(test1), 8)
        self.assertEqual(sum(1 for x in test1 if x["should_trigger"]), 4)
        self.assertEqual(sum(1 for x in test1 if not x["should_trigger"]), 4)

        train_all, test_empty = run_trigger_eval.split_eval_set(items, holdout=0.0, seed=42)
        self.assertEqual(len(train_all), 20)
        self.assertEqual(test_empty, [])


class TestStreamParserAndRunner(unittest.TestCase):
    """Tests for stream-json parser, mocked evaluate_queries, and stub CLI execution."""

    def test_parse_stream_event_paths(self):
        target = "demo-skill-1234"

        # 1. Early Skill tool match via input_json_delta
        st = {"pending_tool_name": None, "accumulated_json": "", "triggered": False}
        self.assertIsNone(run_trigger_eval.parse_stream_event("not json", target, st))
        self.assertIsNone(run_trigger_eval.parse_stream_event(
            json.dumps({"type": "stream_event", "event": {"type": "content_block_start", "content_block": {"type": "tool_use", "name": "Skill"}}}),
            target,
            st,
        ))
        self.assertIsNone(run_trigger_eval.parse_stream_event(
            json.dumps({"type": "stream_event", "event": {"type": "content_block_delta", "delta": {"type": "input_json_delta", "partial_json": '{"skill":"'}}}),
            target,
            st,
        ))
        self.assertTrue(run_trigger_eval.parse_stream_event(
            json.dumps({"type": "stream_event", "event": {"type": "content_block_delta", "delta": {"type": "input_json_delta", "partial_json": f'{target}"'}}}),
            target,
            st,
        ))

        # 2. Early Read tool match via content_block_stop
        st2 = {"pending_tool_name": None, "accumulated_json": "", "triggered": False}
        self.assertIsNone(run_trigger_eval.parse_stream_event(
            json.dumps({"type": "stream_event", "event": {"type": "content_block_start", "content_block": {"type": "tool_use", "name": "Read"}}}),
            target,
            st2,
        ))
        self.assertIsNone(run_trigger_eval.parse_stream_event(
            json.dumps({"type": "stream_event", "event": {"type": "content_block_delta", "delta": {"type": "input_json_delta", "partial_json": '{"file_path":"other.md"}'}}}),
            target,
            st2,
        ))
        self.assertFalse(run_trigger_eval.parse_stream_event(
            json.dumps({"type": "stream_event", "event": {"type": "content_block_stop"}}),
            target,
            st2,
        ))

        # 3. Unrelated tool returns False immediately
        st3 = {"pending_tool_name": None, "accumulated_json": "", "triggered": False}
        self.assertFalse(run_trigger_eval.parse_stream_event(
            json.dumps({"type": "stream_event", "event": {"type": "content_block_start", "content_block": {"type": "tool_use", "name": "Bash"}}}),
            target,
            st3,
        ))

        # 4. Fallback assistant event (Read match & non-match)
        st4 = {"pending_tool_name": None, "accumulated_json": "", "triggered": False}
        self.assertTrue(run_trigger_eval.parse_stream_event(
            json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Read", "input": {"file_path": f".claude/commands/{target}.md"}}]}}),
            target,
            st4,
        ))
        self.assertFalse(run_trigger_eval.parse_stream_event(
            json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Skill", "input": {"skill": "someone-else"}}]}}),
            target,
            st4,
        ))

        # 5. Result event respects tracked state
        st5 = {"pending_tool_name": None, "accumulated_json": "", "triggered": False}
        self.assertFalse(run_trigger_eval.parse_stream_event(json.dumps({"type": "result"}), target, st5))

    def test_evaluate_queries_with_mock_runner(self):
        queries = [
            {"query": "run my report", "should_trigger": True},
            {"query": "check css style", "should_trigger": False},
            {"query": "false negative case", "should_trigger": True},
            {"query": "false positive case", "should_trigger": False},
        ]
        # Sequences per query (3 runs each)
        outcomes = {
            "run my report": iter([True, True, False]),      # 2/3 >= 0.5 -> pass
            "check css style": iter([False, False, True]),   # 1/3 < 0.5 -> pass
            "false negative case": iter([False, False, False]),  # 0/3 < 0.5 -> fail
            "false positive case": iter([True, True, False]),    # 2/3 >= 0.5 -> fail
        }

        def fake_runner(query, *_args, **_kwargs):
            return next(outcomes[query])

        report = run_trigger_eval.evaluate_queries(
            queries,
            skill_name="demo",
            description="desc",
            runs_per_query=3,
            threshold=0.5,
            workers=1,
            runner=fake_runner,
        )
        self.assertEqual(report["summary"], {"total": 4, "passed": 2, "failed": 2, "pass_rate": 0.5})
        self.assertEqual([r["pass"] for r in report["results"]], [True, True, False, False])

    def test_run_single_query_with_stub_cli_and_cleanup(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            stub = root / "fake_claude.py"
            observed_files = root / "observed.txt"
            # Stub checks that .claude/commands/<clean_name>.md exists while running and emits Skill trigger event
            stub.write_text(
                f"""#!/usr/bin/env python3
import json, sys
from pathlib import Path

cmds = sorted((Path.cwd() / ".claude" / "commands").glob("demo-skill-*.md"))
assert len(cmds) == 1, f"expected 1 temp command file, got {{cmds}}"
Path({str(observed_files)!r}).write_text(cmds[0].read_text(encoding="utf-8"), encoding="utf-8")
clean_name = cmds[0].stem
print(json.dumps({{"type": "assistant", "message": {{"content": [{{"type": "tool_use", "name": "Skill", "input": {{"skill": clean_name}}}}]}}}}), flush=True)
""",
                encoding="utf-8",
            )
            os.chmod(stub, 0o755)

            triggered = run_trigger_eval.run_single_query(
                query="please handle demo",
                skill_name="demo",
                description='Handles "quoted" & multiline: tasks',
                timeout=10,
                project_root=root,
                router_bin=str(stub),
            )
            self.assertTrue(triggered)
            self.assertTrue(observed_files.is_file())
            self.assertIn('Handles "quoted" & multiline: tasks', observed_files.read_text(encoding="utf-8"))
            # Temp command file must always be cleaned up afterwards
            self.assertEqual(list((root / ".claude" / "commands").glob("*.md")), [])

    def test_cli_missing_claude_exits_3_and_stub_cli_succeeds(self):
        script = SCRIPTS_DIR / "run_trigger_eval.py"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill_dir = root / "demo-skill"
            skill_dir.mkdir()
            (skill_dir / "SKILL.md").write_text(
                '---\nname: "demo-skill"\ndescription: "Test demo trigger behavior."\n---\nBody\n',
                encoding="utf-8",
            )
            eval_path = root / "queries.json"
            eval_path.write_text(
                json.dumps([
                    {"query": "trigger please a", "should_trigger": True},
                    {"query": "trigger please b", "should_trigger": True},
                    {"query": "ignore please c", "should_trigger": False},
                    {"query": "ignore please d", "should_trigger": False},
                ]),
                encoding="utf-8",
            )

            res_missing_bin = subprocess.run(
                [
                    sys.executable,
                    str(script),
                    "--eval-set",
                    str(eval_path),
                    "--skill-path",
                    str(skill_dir),
                    "--router-bin",
                    "nonexistent_claude_cli_xyz",
                ],
                capture_output=True,
                text=True, encoding="utf-8", errors="replace"
             )
            self.assertEqual(res_missing_bin.returncode, 3)
            self.assertIn("router_cli_unavailable", res_missing_bin.stderr)

            # End-to-end CLI run with stub claude that triggers on queries containing "trigger"
            stub = root / "stub_claude.py"
            stub.write_text(
                """#!/usr/bin/env python3
import json, sys
from pathlib import Path

query = sys.argv[sys.argv.index("-p") + 1]
cmds = sorted((Path.cwd() / ".claude" / "commands").glob("demo-skill-skill-*.md"))
clean_name = cmds[0].stem if cmds else ""
if "trigger" in query and clean_name:
    ev = {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Skill", "input": {"skill": clean_name}}]}}
else:
    ev = {"type": "result"}
print(json.dumps(ev), flush=True)
""",
                encoding="utf-8",
            )
            os.chmod(stub, 0o755)
            out_json = root / "out" / "trigger-report.json"

            res_ok = subprocess.run(
                [
                    sys.executable,
                    str(script),
                    "--eval-set",
                    str(eval_path),
                    "--skill-path",
                    str(skill_dir),
                    "--project-root",
                    str(root),
                    "--router-bin",
                    str(stub),
                    "--runs",
                    "2",
                    "--workers",
                    "1",
                    "-o",
                    str(out_json),
                ],
                capture_output=True,
                text=True, encoding="utf-8", errors="replace"
             )
            self.assertEqual(res_ok.returncode, 0, res_ok.stderr)
            report = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(report["method"], "claude-cli")
            self.assertEqual(report["train"]["summary"]["pass_rate"], 1.0)
            self.assertEqual(report["test"]["summary"]["pass_rate"], 1.0)

            # Host-agnostic custom router adapter via --router-cmd
            custom_router = root / "custom_router.py"
            custom_router.write_text(
                """#!/usr/bin/env python3
import json, os

query = os.environ["TRIGGER_QUERY"]
assert os.environ["SKILL_NAME"] == "demo-skill"
assert os.environ["SKILL_DESCRIPTION"]
assert os.environ["SKILL_PATH"]
print(json.dumps({"triggered": "trigger" in query}))
""",
                encoding="utf-8",
            )
            os.chmod(custom_router, 0o755)
            custom_out = root / "out" / "custom-trigger-report.json"

            res_custom = subprocess.run(
                [
                    sys.executable,
                    str(script),
                    "--eval-set",
                    str(eval_path),
                    "--skill-path",
                    str(skill_dir),
                    "--project-root",
                    str(root),
                    "--router-cmd",
                    json.dumps([sys.executable, str(custom_router)]),
                    "--runs",
                    "2",
                    "--workers",
                    "1",
                    "-o",
                    str(custom_out),
                ],
                capture_output=True,
                text=True, encoding="utf-8", errors="replace"
             )
            self.assertEqual(res_custom.returncode, 0, res_custom.stderr)
            custom_report = json.loads(custom_out.read_text(encoding="utf-8"))
            self.assertEqual(custom_report["method"], "custom-router-cmd")
            self.assertEqual(custom_report["config"]["adapter"], "custom")
            self.assertEqual(custom_report["train"]["summary"]["pass_rate"], 1.0)
            self.assertEqual(custom_report["test"]["summary"]["pass_rate"], 1.0)

    def test_parse_custom_router_output(self):
        self.assertTrue(run_trigger_eval.parse_custom_router_output('{"triggered": true}\n'))
        self.assertFalse(run_trigger_eval.parse_custom_router_output('{"triggered": false}'))
        self.assertTrue(run_trigger_eval.parse_custom_router_output("log line\ntrue\n"))
        self.assertFalse(run_trigger_eval.parse_custom_router_output("0\n"))
        with self.assertRaises(ValueError):
            run_trigger_eval.parse_custom_router_output("maybe")

    def test_evaluate_queries_errors_never_falsely_pass_negatives(self):
        queries = [
            {"query": "negative query that crashes", "should_trigger": False},
            {"query": "positive query that crashes", "should_trigger": True},
            {"query": "clean negative query", "should_trigger": False},
        ]

        def flaky_runner(query, *_args, **_kwargs):
            if "crashes" in query:
                raise RuntimeError("boom: router failed to launch")
            return False

        report = run_trigger_eval.evaluate_queries(
            queries,
            skill_name="demo",
            description="desc",
            runs_per_query=2,
            threshold=0.5,
            workers=1,
            runner=flaky_runner,
        )
        by_q = {r["query"]: r for r in report["results"]}
        # Negative query with launch errors must NEVER silently pass as False
        self.assertFalse(by_q["negative query that crashes"]["pass"])
        self.assertEqual(by_q["negative query that crashes"]["status"], "error")
        self.assertEqual(by_q["negative query that crashes"]["errors"], 2)
        self.assertEqual(by_q["negative query that crashes"]["completed_runs"], 0)
        self.assertIsNone(by_q["negative query that crashes"]["trigger_rate"])
        self.assertIn("RuntimeError", by_q["negative query that crashes"]["error_messages"][0])

        self.assertFalse(by_q["positive query that crashes"]["pass"])
        self.assertEqual(by_q["positive query that crashes"]["status"], "error")

        # Clean negative query still passes normally
        self.assertTrue(by_q["clean negative query"]["pass"])
        self.assertEqual(report["summary"]["passed"], 1)
        self.assertEqual(report["summary"]["failed"], 2)
        self.assertEqual(report["summary"]["errored"], 2)
        self.assertEqual(report["summary"]["run_errors"], 4)

    def test_cli_surfaces_router_errors_with_nonzero_exit_and_report(self):
        script = SCRIPTS_DIR / "run_trigger_eval.py"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill_dir = root / "demo-skill"
            skill_dir.mkdir()
            (skill_dir / "SKILL.md").write_text(
                '---\nname: "demo-skill"\ndescription: "Test error surfacing."\n---\nBody\n',
                encoding="utf-8",
            )
            eval_path = root / "queries.json"
            eval_path.write_text(
                json.dumps([
                    {"query": "neg 1", "should_trigger": False},
                    {"query": "neg 2", "should_trigger": False},
                ]),
                encoding="utf-8",
            )
            failing_router = root / "failing_router.py"
            failing_router.write_text(
                "#!/usr/bin/env python3\nimport sys\nsys.stderr.write('boom\\n')\nsys.exit(42)\n",
                encoding="utf-8",
            )
            os.chmod(failing_router, 0o755)
            out_json = root / "err-report.json"

            res = subprocess.run(
                [
                    sys.executable,
                    str(script),
                    "--eval-set",
                    str(eval_path),
                    "--skill-path",
                    str(skill_dir),
                    "--project-root",
                    str(root),
                    "--router-cmd",
                    json.dumps([sys.executable, str(failing_router)]),
                    "--runs",
                    "1",
                    "--workers",
                    "1",
                    "-o",
                    str(out_json),
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(res.returncode, 1)
            report = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(report["status"], "error")
            self.assertTrue(report["has_errors"])
            self.assertEqual(report["train"]["summary"]["passed"], 0)
            self.assertGreater(report["train"]["summary"]["run_errors"], 0)

    def test_timeout_terminates_process_tree_and_reclaims_reader(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            child_pid_file = root / "child.pid"
            # Spawn a child process that inherits stdout and sleeps so orphan detection works
            hang_stub = root / "hang_claude.py"
            hang_stub.write_text(
                f"""#!/usr/bin/env python3
import subprocess, sys, time
from pathlib import Path

child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
Path({str(child_pid_file)!r}).write_text(str(child.pid), encoding="utf-8")
time.sleep(60)
""",
                encoding="utf-8",
            )
            os.chmod(hang_stub, 0o755)

            started = time.monotonic()
            with self.assertRaises(subprocess.TimeoutExpired):
                run_trigger_eval.run_single_query(
                    query="hang please",
                    skill_name="demo",
                    description="desc",
                    timeout=1,
                    project_root=root,
                    router_bin=str(hang_stub),
                )
            elapsed = time.monotonic() - started
            # Must not hang waiting for 60s child
            self.assertLess(elapsed, 10.0)
            # Temp command file must still be cleaned up
            self.assertEqual(list((root / ".claude" / "commands").glob("*.md")), [])

            # Verify child process was also terminated if it had started before timeout
            if child_pid_file.is_file():
                child_pid = int(child_pid_file.read_text(encoding="utf-8").strip())
                time.sleep(0.2)
                if os.name == "nt":
                    check = subprocess.run(
                        ["tasklist", "/FI", f"PID eq {child_pid}", "/NH"],
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                    )
                    self.assertNotIn(str(child_pid), check.stdout)
                else:
                    with self.assertRaises(ProcessLookupError):
                        os.kill(child_pid, 0)

    def test_shutil_which_resolves_windows_cmd_wrapper_and_posix_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            if os.name == "nt":
                wrapper = root / "my_custom_router.cmd"
                wrapper.write_text(
                    '@echo off\r\necho {"triggered": true}\r\n',
                    encoding="utf-8",
                )
                with mock.patch.dict(os.environ, {"PATH": str(root) + os.pathsep + os.environ.get("PATH", "")}):
                    self.assertTrue(run_trigger_eval._command_available("my_custom_router"))
                    prepared = run_trigger_eval._prepare_command(["my_custom_router"])
                    self.assertTrue(prepared[0].lower().endswith(".cmd"))
                    triggered = run_trigger_eval.run_custom_router_query(
                        query="trigger test",
                        skill_name="demo",
                        description="desc",
                        timeout=10,
                        project_root=root,
                        router_cmd="my_custom_router",
                    )
                    self.assertTrue(triggered)
            else:
                wrapper = root / "my_custom_router"
                wrapper.write_text('#!/bin/sh\necho \'{"triggered": true}\'\n', encoding="utf-8")
                os.chmod(wrapper, 0o755)
                with mock.patch.dict(os.environ, {"PATH": str(root) + os.pathsep + os.environ.get("PATH", "")}):
                    self.assertTrue(run_trigger_eval._command_available("my_custom_router"))
                    triggered = run_trigger_eval.run_custom_router_query(
                        query="trigger test",
                        skill_name="demo",
                        description="desc",
                        timeout=10,
                        project_root=root,
                        router_cmd="my_custom_router",
                    )
                    self.assertTrue(triggered)

            # Mock POSIX branch explicitly so posix path is verified on Windows too
            with mock.patch.object(run_trigger_eval.os, "name", "posix"), \
                 mock.patch.object(run_trigger_eval.shutil, "which", return_value="/usr/local/bin/claude"):
                self.assertEqual(
                    run_trigger_eval._prepare_command(["claude", "-p", "hi"]),
                    ["/usr/local/bin/claude", "-p", "hi"],
                )


if __name__ == "__main__":
    unittest.main(verbosity=2)
