#!/usr/bin/env python3
"""
Contract and real-git integration tests for dev-commit-loop scripts.

Run after touching gate_commit_loop.py, git_guard.py, or the contract:
    python3 -B "$SKILL_DIR/scripts/test_dev_commit_loop.py"

Exits 0 when every test passes, 1 otherwise. Uses Python stdlib only.
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
GATE = SCRIPTS_DIR / "gate_commit_loop.py"
GUARD = SCRIPTS_DIR / "git_guard.py"


def run_gate(payload, state_file=None):
    cmd = [sys.executable, "-B", str(GATE)]
    if state_file is not None:
        cmd.extend(["--state-file", str(state_file)])
    proc = subprocess.run(cmd, input=json.dumps(payload), capture_output=True, text=True, encoding="utf-8", errors="replace")
    return proc.returncode, (json.loads(proc.stdout) if proc.stdout.strip() else None)


def run_guard(*args):
    proc = subprocess.run([sys.executable, "-B", str(GUARD), *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return proc.returncode, (json.loads(proc.stdout) if proc.stdout.strip() else None)


def git(repo, *args):
    proc = subprocess.run(
        ["git", *args],
        cwd=str(repo),
        capture_output=True,
        text=True,
        check=True, encoding="utf-8", errors="replace"
     )
    return proc.stdout.strip()


def init_repo(tmp_dir):
    repo = Path(tmp_dir) / "repo"
    repo.mkdir()
    git(repo, "init", "-b", "main")
    git(repo, "config", "user.email", "test@example.com")
    git(repo, "config", "user.name", "Test User")
    (repo / "app.py").write_text("print('v1')\n", encoding="utf-8")
    git(repo, "add", "app.py")
    git(repo, "commit", "-m", "chore: initial commit")
    return repo


def make_payload(*keys, accepted=0, rejected=0, waived=0, backlog=0, withdrawn=0, **overrides):
    data = {
        "reviewer_result": "NEEDS_FIXES",
        "round": 1,
        "claim_keys": list(keys),
        "accepted_count": accepted,
        "rejected_count": rejected,
        "waived_count": waived,
        "backlog_count": backlog,
        "withdrawn_count": withdrawn,
        "verification": "passed",
        "novelty_history": [],
        "settled_claims": [],
        "max_rounds": 10,
        "reviewer_mode": "isolated",
        "has_changes_to_commit": True,
        "docs_or_comments_only": False,
        "allow_unverified_commit": False,
        "git_safety_ok": True,
        "git_safety_reason": "",
        "needs_overlap_confirmation": False,
        "allow_dirty_overlap": False,
    }
    data.update(overrides)
    return data


PASS_FIELDS = {"reviewer_result": "PASS", "claim_keys": [], "accepted_count": 0}


def test_gate_contracts():
    cases = [
        (
            "PASS + verified + changes + safe git => commitAllowed",
            make_payload(**PASS_FIELDS, verification="passed", has_changes_to_commit=True, git_safety_ok=True),
            lambda o: o["endLoop"] and o["verdict"] == "PASS" and o["commitAllowed"] and o["commitAction"] == "commit",
        ),
        (
            "PASS + Mode C clean tree (no changes) => skip-no-changes",
            make_payload(**PASS_FIELDS, verification="passed", has_changes_to_commit=False),
            lambda o: o["endLoop"]
            and o["verdict"] == "PASS"
            and not o["commitAllowed"]
            and o["commitAction"] == "skip-no-changes",
        ),
        (
            "PASS_UNVERIFIED + code change => hold-for-confirmation",
            make_payload(**PASS_FIELDS, verification="not-run", has_changes_to_commit=True, docs_or_comments_only=False),
            lambda o: o["endLoop"]
            and o["verdict"] == "PASS_UNVERIFIED"
            and not o["commitAllowed"]
            and o["commitAction"] == "hold-for-confirmation",
        ),
        (
            "PASS_UNVERIFIED + docs_or_comments_only => commitAllowed",
            make_payload(**PASS_FIELDS, verification="not-run", has_changes_to_commit=True, docs_or_comments_only=True),
            lambda o: o["endLoop"]
            and o["verdict"] == "PASS_UNVERIFIED"
            and o["commitAllowed"]
            and o["commitAction"] == "commit",
        ),
        (
            "PASS_UNVERIFIED + docs_or_comments_only + hard unsafe git => block-unsafe-git",
            make_payload(
                **PASS_FIELDS,
                verification="not-run",
                has_changes_to_commit=True,
                docs_or_comments_only=True,
                git_safety_ok=False,
                git_safety_reason="suspected secret/credential files",
            ),
            lambda o: o["endLoop"]
            and o["verdict"] == "PASS_UNVERIFIED"
            and not o["commitAllowed"]
            and o["commitAction"] == "block-unsafe-git",
        ),
        (
            "PASS_UNVERIFIED + explicit allow_unverified_commit => commitAllowed",
            make_payload(
                **PASS_FIELDS,
                verification="not-run",
                has_changes_to_commit=True,
                allow_unverified_commit=True,
            ),
            lambda o: o["endLoop"]
            and o["verdict"] == "PASS_UNVERIFIED"
            and o["commitAllowed"]
            and o["commitAction"] == "commit",
        ),
        (
            "PASS + dirty overlap without confirmation => confirm-dirty-overlap",
            make_payload(
                **PASS_FIELDS,
                verification="passed",
                has_changes_to_commit=True,
                needs_overlap_confirmation=True,
                allow_dirty_overlap=False,
            ),
            lambda o: o["endLoop"]
            and o["verdict"] == "PASS"
            and not o["commitAllowed"]
            and o["commitAction"] == "confirm-dirty-overlap",
        ),
        (
            "PASS + dirty overlap confirmed => commitAllowed",
            make_payload(
                **PASS_FIELDS,
                verification="passed",
                has_changes_to_commit=True,
                needs_overlap_confirmation=True,
                allow_dirty_overlap=True,
            ),
            lambda o: o["endLoop"]
            and o["verdict"] == "PASS"
            and o["commitAllowed"]
            and o["commitAction"] == "commit",
        ),
        (
            "Hard unsafe git outranks dirty overlap confirmation",
            make_payload(
                **PASS_FIELDS,
                verification="passed",
                has_changes_to_commit=True,
                git_safety_ok=False,
                git_safety_reason="detached HEAD",
                needs_overlap_confirmation=True,
            ),
            lambda o: o["endLoop"]
            and o["verdict"] == "PASS"
            and not o["commitAllowed"]
            and o["commitAction"] == "block-unsafe-git"
            and "detached HEAD" in o["commitReason"],
        ),
        (
            "PASS + failed verification => VERIFICATION_FAILED blocks commit",
            make_payload(**PASS_FIELDS, verification="failed", has_changes_to_commit=True),
            lambda o: o["endLoop"]
            and o["verdict"] == "VERIFICATION_FAILED"
            and not o["commitAllowed"]
            and o["commitAction"] == "block-unclean-verdict",
        ),
        (
            "Rebuttal-withdrawn + passed verification => PASS & commitAllowed",
            make_payload("a.py:10 | security | auth guard", withdrawn=1, verification="passed"),
            lambda o: o["endLoop"]
            and o["verdict"] == "PASS"
            and o["exitReason"] == "rebuttal-withdrawn-pass"
            and o["commitAllowed"]
            and o["commitAction"] == "commit",
        ),
        (
            "Rebuttal-withdrawn + docs_or_comments_only + not-run => PASS_UNVERIFIED & commitAllowed",
            make_payload(
                "README.md:5 | completeness | typo",
                withdrawn=1,
                verification="not-run",
                docs_or_comments_only=True,
            ),
            lambda o: o["endLoop"]
            and o["verdict"] == "PASS_UNVERIFIED"
            and o["exitReason"] == "rebuttal-withdrawn-unverified"
            and o["commitAllowed"]
            and o["commitAction"] == "commit",
        ),
        (
            "Rebuttal-withdrawn + unresolved rejected => ALL_REJECTED blocks commit",
            make_payload(
                "a.py:1 | security | false positive",
                "a.py:20 | defect | race",
                withdrawn=1,
                rejected=1,
                verification="passed",
            ),
            lambda o: o["endLoop"]
            and o["verdict"] == "ALL_REJECTED"
            and not o["commitAllowed"]
            and o["commitAction"] == "block-unclean-verdict",
        ),
        (
            "Backlog-only + passed verification => PASS & commitAllowed",
            make_payload("a.py:1 | consistency | naming", backlog=1, verification="passed"),
            lambda o: o["endLoop"]
            and o["verdict"] == "PASS"
            and o["exitReason"] == "backlog-only-pass"
            and o["commitAllowed"]
            and o["commitAction"] == "commit",
        ),
        (
            "ALL_REJECTED blocks commit",
            make_payload("a.py:1 | defect | edge", rejected=1, verification="passed"),
            lambda o: o["endLoop"]
            and o["verdict"] == "ALL_REJECTED"
            and not o["commitAllowed"]
            and o["commitAction"] == "block-unclean-verdict",
        ),
        (
            "Max rounds NEEDS_FIXES blocks commit",
            make_payload(
                "a.py:1 | defect | still broken",
                accepted=1,
                round=3,
                max_rounds=3,
                novelty_history=[2, 1],
            ),
            lambda o: o["endLoop"]
            and o["verdict"] == "NEEDS_FIXES"
            and not o["commitAllowed"]
            and o["commitAction"] == "block-unclean-verdict",
        ),
        (
            "Accepted claim before max rounds continues",
            make_payload("a.py:1 | defect | null deref", accepted=1),
            lambda o: not o["endLoop"]
            and o["verdict"] is None
            and not o["commitAllowed"]
            and o["commitAction"] == "continue"
            and o["novelty_history"] == [1],
        ),
        (
            "Divergence narrows dimensions to goal-alignment and defect",
            make_payload(
                "a.py:1 | defect | one",
                "a.py:2 | defect | two",
                accepted=2,
                round=2,
                novelty_history=[1],
            ),
            lambda o: not o["endLoop"]
            and o["divergenceWarning"]
            and o["dimensions"] == ["goal-alignment", "defect"],
        ),
        (
            "Settled claim is not counted as new",
            make_payload(
                "a.py:1 | consistency | naming",
                withdrawn=1,
                round=2,
                novelty_history=[1],
                settled_claims=["a.py:1 | consistency | naming | withdrawn: style guide"],
            ),
            lambda o: o["newClaimCount"] == 0 and o["novelty_history"] == [1, 0],
        ),
        (
            "Rejects PASS with non-empty claims",
            make_payload("a.py:1 | defect | sneaky", accepted=1, reviewer_result="PASS"),
            lambda o: not o["endLoop"] and o["reason"].startswith("Rejected:"),
        ),
        (
            "Rejects non-bool docs_or_comments_only",
            make_payload(**PASS_FIELDS, docs_or_comments_only="yes"),
            lambda o: not o["endLoop"] and o["reason"].startswith("Rejected:"),
        ),
        (
            "Rejects malformed claim key with empty field",
            make_payload("a.py:1 | | missing dim", accepted=1),
            lambda o: not o["endLoop"] and o["reason"].startswith("Rejected:"),
        ),
        (
            "Rejects short novelty_history",
            make_payload("a.py:1 | defect | bug", accepted=1, round=3, novelty_history=[1]),
            lambda o: not o["endLoop"] and o["reason"].startswith("Rejected:"),
        ),
    ]

    failures = []
    for name, payload, check in cases:
        rc, out = run_gate(payload)
        if rc != 0 or out is None or not check(out):
            failures.append(f"[gate] {name}: rc={rc}, out={out}")

    # Test --state-file merge & atomic persistence
    with tempfile.TemporaryDirectory() as tmp:
        state_path = Path(tmp) / "state.json"
        state_path.write_text(
            json.dumps(
                {
                    "goal": "implement feature",
                    "round": 1,
                    "max_rounds": 10,
                    "reviewer_mode": "isolated",
                    "verification": "passed",
                    "docs_or_comments_only": False,
                    "allow_unverified_commit": False,
                    "allow_dirty_overlap": False,
                    "novelty_history": [],
                    "settled_claims": [],
                    "dimensions": ["goal-alignment", "defect", "completeness", "consistency", "security"],
                }
            ),
            encoding="utf-8",
        )
        rc, out = run_gate(
            {
                "reviewer_result": "NEEDS_FIXES",
                "claim_keys": ["x.py:5 | defect | wrong check"],
                "accepted_count": 1,
                "rejected_count": 0,
                "waived_count": 0,
                "backlog_count": 0,
                "has_changes_to_commit": True,
            },
            state_file=state_path,
        )
        saved = json.loads(state_path.read_text(encoding="utf-8"))
        if rc != 0 or out["endLoop"] or saved["novelty_history"] != [1]:
            failures.append(f"[gate-state] persistence failed: rc={rc}, out={out}, saved={saved}")

    # Test strict UTF-8 stdin decoding with Chinese payload and rejection of invalid UTF-8 bytes
    zh_payload = make_payload(
        "src/中文模块.py:12 | defect | 中文空指针风险",
        accepted=1,
        settled_claims=["src/旧.py:1 | consistency | 命名规范 | withdrawn: 已有约定"],
    )
    zh_proc = subprocess.run(
        [sys.executable, "-B", str(GATE)],
        input=json.dumps(zh_payload, ensure_ascii=False).encode("utf-8"),
        capture_output=True,
    )
    zh_out = json.loads(zh_proc.stdout.decode("utf-8")) if zh_proc.stdout.strip() else None
    if (
        zh_proc.returncode != 0
        or zh_out is None
        or zh_out["settled_claims"] != ["src/旧.py:1 | consistency | 命名规范 | withdrawn: 已有约定"]
    ):
        failures.append(f"[gate-utf8] Chinese UTF-8 stdin roundtrip failed: rc={zh_proc.returncode}, out={zh_out}")

    bad_utf8_proc = subprocess.run(
        [sys.executable, "-B", str(GATE)],
        input=b'{"reviewer_result": "\xff\xfe"}',
        capture_output=True,
    )
    if bad_utf8_proc.returncode != 1:
        failures.append(f"[gate-utf8] invalid UTF-8 bytes should exit 1, got rc={bad_utf8_proc.returncode}")

    return failures


def test_git_guard():
    failures = []

    with tempfile.TemporaryDirectory() as tmp:
        repo = init_repo(tmp)
        snap_file = Path(tmp) / "preexisting.json"

        # 1. Mode C resolve-base on single root commit
        rc, out = run_guard("resolve-base", "--repo", str(repo))
        if rc != 0 or not out["ok"] or not out["isRootCommit"]:
            failures.append(f"[guard] root commit resolve-base failed: {out}")

        # Add a second commit so HEAD~1 exists
        (repo / "app.py").write_text("print('v2')\n", encoding="utf-8")
        git(repo, "add", "app.py")
        git(repo, "commit", "-m", "fix: v2")

        rc, out = run_guard("resolve-base", "--repo", str(repo))
        if rc != 0 or not out["ok"] or out["isRootCommit"] or ".." not in out["diffSpec"]:
            failures.append(f"[guard] HEAD~1 resolve-base failed: {out}")

        # 2. Mode A with pre-existing unrelated dirty file (untouched by loop)
        (repo / "wip.txt").write_text("user wip\n", encoding="utf-8")
        (repo / "sub").mkdir()
        (repo / "sub" / "nested.txt").write_text("nested wip\n", encoding="utf-8")
        rc, snap = run_guard("snapshot", "--repo", str(repo), "--out", str(snap_file))
        if rc != 0 or snap["dirtyCount"] != 2:
            failures.append(f"[guard] snapshot failed: {snap}")

        # Loop creates a new code file without touching wip.txt or sub/nested.txt
        (repo / "feature.py").write_text("def run(): return True\n", encoding="utf-8")
        rc, pre = run_guard(
            "preflight",
            "--repo",
            str(repo),
            "--mode",
            "A",
            "--expected-root",
            str(repo),
            "--preexisting-snapshot",
            str(snap_file),
            "--touched-file",
            "feature.py",
        )
        if (
            rc != 0
            or not pre["git_safety_ok"]
            or pre["needs_overlap_confirmation"]
            or pre["docs_only"]
            or pre["filesToStage"] != ["feature.py"]
            or sorted(pre["excludedPreexistingDirty"]) != ["sub/nested.txt", "wip.txt"]
            or not pre["has_changes_to_commit"]
        ):
            failures.append(f"[guard] Mode A scoped staging failed: {pre}")

        # 2b. Windows backslash in --touched-file normalizes to POSIX git path
        rc, pre_win_touched = run_guard(
            "preflight",
            "--repo",
            str(repo),
            "--mode",
            "A",
            "--preexisting-snapshot",
            str(snap_file),
            "--touched-file",
            r".\sub\nested.txt",
        )
        if (
            rc != 0
            or not pre_win_touched["needs_overlap_confirmation"]
            or "sub/nested.txt" not in pre_win_touched["dirtyOverlap"]
        ):
            failures.append(f"[guard] Windows backslash --touched-file normalization failed: {pre_win_touched}")

        (repo / "sub" / "nested.txt").unlink()
        (repo / "sub").rmdir()

        # 3. Mode A dirty overlap separates confirmable overlap from hard git_safety_ok
        (repo / "wip.txt").write_text("user wip + loop edit\n", encoding="utf-8")
        rc, pre_overlap = run_guard(
            "preflight",
            "--repo",
            str(repo),
            "--mode",
            "A",
            "--preexisting-snapshot",
            str(snap_file),
        )
        if (
            rc != 0
            or not pre_overlap["git_safety_ok"]
            or not pre_overlap["needs_overlap_confirmation"]
            or "wip.txt" not in pre_overlap["dirtyOverlap"]
            or "wip.txt" not in pre_overlap["allCandidateFilesWithOverlap"]
            or "wip.txt" in pre_overlap["filesToStage"]
        ):
            failures.append(f"[guard] Mode A confirmable dirty overlap failed: {pre_overlap}")

        (repo / "wip.txt").unlink()
        (repo / "feature.py").unlink()

        # 3b. Docs-only classification in Mode B
        (repo / "README.md").write_text("# Docs\n", encoding="utf-8")
        rc, pre_docs = run_guard("preflight", "--repo", str(repo), "--mode", "B")
        if rc != 0 or not pre_docs["git_safety_ok"] or not pre_docs["docs_only"]:
            failures.append(f"[guard] docs_only detection failed: {pre_docs}")
        (repo / "README.md").unlink()

        # 3c. Mode A pre-existing STAGED file in index remains a HARD blocker
        (repo / "staged_unrelated.txt").write_text("staged by user\n", encoding="utf-8")
        git(repo, "add", "staged_unrelated.txt")
        snap_staged = Path(tmp) / "preexisting_staged.json"
        run_guard("snapshot", "--repo", str(repo), "--out", str(snap_staged))
        (repo / "fix2.py").write_text("x = 1\n", encoding="utf-8")
        rc, pre_staged = run_guard(
            "preflight",
            "--repo",
            str(repo),
            "--mode",
            "A",
            "--preexisting-snapshot",
            str(snap_staged),
        )
        if (
            rc != 0
            or pre_staged["git_safety_ok"]
            or "staged_unrelated.txt" not in pre_staged["preexistingStagedFiles"]
        ):
            failures.append(f"[guard] pre-existing staged file not hard-blocked: {pre_staged}")
        git(repo, "reset", "HEAD", "--", "staged_unrelated.txt")
        (repo / "staged_unrelated.txt").unlink()
        (repo / "fix2.py").unlink()

        # 4. Secret file detection in Mode B (blocks .env, allows .env.example)
        (repo / ".env").write_text("API_KEY=secret\n", encoding="utf-8")
        (repo / ".env.example").write_text("API_KEY=\n", encoding="utf-8")
        rc, pre_secret = run_guard("preflight", "--repo", str(repo), "--mode", "B")
        if (
            rc != 0
            or pre_secret["git_safety_ok"]
            or pre_secret["suspectedSecretFiles"] != [".env"]
            or pre_secret["filesToStage"] != [".env.example"]
            or pre_secret["docs_only"]
        ):
            failures.append(f"[guard] secret detection failed: {pre_secret}")
        (repo / ".env").unlink()
        (repo / ".env.example").unlink()

        # 5. Detached HEAD remains a HARD blocker
        head_sha = git(repo, "rev-parse", "HEAD")
        git(repo, "checkout", "--detach", head_sha)
        (repo / "app.py").write_text("print('v3')\n", encoding="utf-8")
        rc, pre_detached = run_guard("preflight", "--repo", str(repo), "--mode", "B")
        if rc != 0 or pre_detached["git_safety_ok"] or not pre_detached["detachedHead"]:
            failures.append(f"[guard] detached HEAD not blocked: {pre_detached}")

        # 6. Workspace root mismatch remains a HARD blocker
        rc, pre_root = run_guard(
            "preflight",
            "--repo",
            str(repo),
            "--mode",
            "B",
            "--expected-root",
            str(Path(tmp) / "other-root"),
        )
        if rc != 0 or pre_root["git_safety_ok"] or "workspace root moved" not in pre_root["git_safety_reason"]:
            failures.append(f"[guard] workspace root drift not detected: {pre_root}")

    return failures


def main():
    failures = []
    failures.extend(test_gate_contracts())
    failures.extend(test_git_guard())
    if failures:
        print(f"FAILED ({len(failures)} failure(s)):", file=sys.stderr)
        for item in failures:
            print("  -", item, file=sys.stderr)
        sys.exit(1)
    print("OK: all gate_commit_loop.py and git_guard.py tests passed.")


if __name__ == "__main__":
    main()
