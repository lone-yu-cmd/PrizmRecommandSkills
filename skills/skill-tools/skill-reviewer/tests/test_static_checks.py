#!/usr/bin/env python3
"""Unit and CLI tests for skills/skill-tools/skill-reviewer/scripts/static_checks.py."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))
import static_checks


def git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", *args],
        cwd=str(repo),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )
    return proc.stdout.strip()


class TestStaticChecksCrossPlatform(unittest.TestCase):
    """Tests for cross-platform .sh execute bit checks and UTF-8/emoji CLI output."""

    def test_posix_branch_uses_os_access(self):
        with tempfile.TemporaryDirectory() as tmp:
            sh = Path(tmp) / "run.sh"
            sh.write_text("#!/bin/sh\necho hi\n", encoding="utf-8")
            with mock.patch.object(static_checks.os, "name", "posix"):
                with mock.patch.object(static_checks.os, "access", return_value=True):
                    issue, skipped = static_checks._check_shell_executable(sh, "scripts/run.sh")
                    self.assertIsNone(issue)
                    self.assertIsNone(skipped)
                with mock.patch.object(static_checks.os, "access", return_value=False):
                    issue, skipped = static_checks._check_shell_executable(sh, "scripts/run.sh")
                    self.assertEqual(issue, {"path": "scripts/run.sh", "issue": "missing execute bit (+x)"})
                    self.assertIsNone(skipped)

    def test_windows_git_mode_100755_vs_100644_and_nongit_skip(self):
        with tempfile.TemporaryDirectory() as tmp:
            # Non-git directory: explicitly flagged as platform-skipped rather than silent pass
            nongit_skill = Path(tmp) / "nongit-skill"
            (nongit_skill / "scripts").mkdir(parents=True)
            (nongit_skill / "SKILL.md").write_text(
                '---\nname: "nongit-skill"\ndescription: "Demo"\n---\nUse `scripts/tool.sh`.\n',
                encoding="utf-8",
            )
            sh_nongit = nongit_skill / "scripts" / "tool.sh"
            sh_nongit.write_text("#!/bin/sh\necho hi\n", encoding="utf-8")

            with mock.patch.object(static_checks.os, "name", "nt"):
                res_nongit = static_checks.check_resources(nongit_skill, "Use `scripts/tool.sh`.")
                self.assertEqual(res_nongit["script_issues"], [])
                self.assertEqual(len(res_nongit["platform_skipped_checks"]), 1)
                self.assertEqual(res_nongit["platform_skipped_checks"][0]["path"], "scripts/tool.sh")

            # Git repository: 100644 fails, 100755 passes
            repo = Path(tmp) / "git-repo"
            skill_dir = repo / "demo-skill"
            (skill_dir / "scripts").mkdir(parents=True)
            git(repo, "init", "-b", "main")
            git(repo, "config", "user.email", "test@example.com")
            git(repo, "config", "user.name", "Test")
            (skill_dir / "SKILL.md").write_text(
                '---\nname: "demo-skill"\ndescription: "Demo"\n---\nUse `scripts/ok.sh` and `scripts/bad.sh`.\n',
                encoding="utf-8",
            )
            (skill_dir / "scripts" / "ok.sh").write_text("#!/bin/sh\necho ok\n", encoding="utf-8")
            (skill_dir / "scripts" / "bad.sh").write_text("#!/bin/sh\necho bad\n", encoding="utf-8")
            git(repo, "add", ".")
            git(repo, "update-index", "--chmod=+x", "demo-skill/scripts/ok.sh")
            git(repo, "update-index", "--chmod=-x", "demo-skill/scripts/bad.sh")

            with mock.patch.object(static_checks.os, "name", "nt"):
                res_git = static_checks.check_resources(
                    skill_dir, "Use `scripts/ok.sh` and `scripts/bad.sh`."
                )
                self.assertEqual(res_git["platform_skipped_checks"], [])
                self.assertEqual(len(res_git["script_issues"]), 1)
                self.assertEqual(res_git["script_issues"][0]["path"], "scripts/bad.sh")
                self.assertIn("100644", res_git["script_issues"][0]["issue"])

    def test_cli_handles_chinese_and_emoji_skill_under_utf8_disabled(self):
        script = SCRIPTS_DIR / "static_checks.py"
        with tempfile.TemporaryDirectory() as tmp:
            skill_dir = Path(tmp) / "emoji-skill"
            skill_dir.mkdir()
            (skill_dir / "SKILL.md").write_text(
                '---\nname: "emoji-skill"\ndescription: "中文技能说明"\n---\n\n# 中文标题 🚀\n\n步骤 ✅ 完成。\n',
                encoding="utf-8",
            )
            env = dict(os.environ)
            env["PYTHONUTF8"] = "0"
            proc = subprocess.run(
                [sys.executable, "-B", str(script), str(skill_dir)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                env=env,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            report = json.loads(proc.stdout)
            self.assertTrue(report["frontmatter"]["valid"])
            self.assertTrue(any(v["kind"] == "emoji" for v in report["body"]["visual_noise"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
