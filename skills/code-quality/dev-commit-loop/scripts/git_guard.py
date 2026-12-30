#!/usr/bin/env python3
"""
Read-only Git safety, entry-mode scope, and pre-commit guard for dev-commit-loop.

This script NEVER modifies repository state, never stages files, never commits,
and never pushes. It inspects git state and emits JSON for:
  - snapshot: record pre-existing dirty files and content hashes before Mode A/C edits
  - resolve-base: resolve Mode C commit diff base (handling root commits and clean trees)
  - preflight: verify hard safety blockers (workspace root, branch/rebase state,
    pre-existing staged index entries, suspected secret files), separate confirmable
    dirty-file overlaps (`needs_overlap_confirmation`), classify `docs_only`, and
    emit explicit safe staging path lists.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

EMPTY_TREE_SHA = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"

SAFE_ENV_BASENAMES = {
    ".env.example",
    ".env.sample",
    ".env.template",
    ".env.dist",
    ".env.schema",
}

DOC_EXTENSIONS = {".md", ".mdx", ".txt", ".rst", ".adoc", ".org"}
DOC_EXACT_STEMS = {
    "readme",
    "license",
    "copying",
    "notice",
    "changelog",
    "history",
    "authors",
    "contributors",
    "contributing",
    "code_of_conduct",
    "security",
}

SECRET_SUFFIXES = (".pem", ".key", ".p12", ".pfx", ".jks", ".keystore")
SECRET_EXACT_BASENAMES = {
    "id_rsa",
    "id_dsa",
    "id_ecdsa",
    "id_ed25519",
    ".npmrc",
    ".pypirc",
    ".netrc",
    "credentials.json",
    "service-account.json",
}
SECRET_REGEX = re.compile(
    r"(^|/)(secrets?|credentials?|private[-_]?key)\.(json|ya?ml|toml|txt|ini|conf)$",
    re.IGNORECASE,
)


def run_git(repo, *args):
    """Run a read-only git command and return (returncode, stdout, stderr)."""
    proc = subprocess.run(
        ["git", *args],
        cwd=str(repo),
        capture_output=True,
        text=False,
    )
    return (
        proc.returncode,
        proc.stdout.decode("utf-8", errors="replace"),
        proc.stderr.decode("utf-8", errors="replace"),
    )


def get_repo_root(repo):
    code, out, err = run_git(repo, "rev-parse", "--show-toplevel")
    if code != 0:
        return None, err.strip()
    return os.path.realpath(out.strip()), ""


def get_git_dir(repo):
    code, out, _ = run_git(repo, "rev-parse", "--git-dir")
    if code != 0:
        return None
    git_dir = Path(out.strip())
    if not git_dir.is_absolute():
        git_dir = Path(repo) / git_dir
    return git_dir.resolve()


def parse_porcelain_z(repo):
    """Return dict[path, status_xy] from `git status --porcelain=v1 -z --untracked-files=all`."""
    proc = subprocess.run(
        ["git", "status", "--porcelain=v1", "-z", "--untracked-files=all"],
        cwd=str(repo),
        capture_output=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.decode("utf-8", errors="replace").strip())

    entries = {}
    raw = proc.stdout
    idx = 0
    n = len(raw)
    while idx < n:
        end = raw.find(b"\x00", idx)
        if end == -1:
            break
        record = raw[idx:end].decode("utf-8", errors="replace")
        idx = end + 1
        if len(record) < 4:
            continue
        xy = record[:2]
        path = record[3:]
        entries[path] = xy
        if xy[0] in ("R", "C") or xy[1] in ("R", "C"):
            orig_end = raw.find(b"\x00", idx)
            if orig_end != -1:
                orig_path = raw[idx:orig_end].decode("utf-8", errors="replace")
                entries.setdefault(orig_path, xy)
                idx = orig_end + 1
    return entries


def file_fingerprint(repo_root, rel_path):
    """Compute SHA-256 of working-tree file content (or '<deleted>' / '<dir>' marker)."""
    full_path = Path(repo_root) / rel_path
    if full_path.is_symlink():
        return "symlink:" + hashlib.sha256(os.readlink(full_path).encode("utf-8")).hexdigest()
    if not full_path.exists():
        return "<deleted>"
    if full_path.is_dir():
        return "<dir>"
    hasher = hashlib.sha256()
    with full_path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def normalize_rel_path(path_str):
    """Normalize caller-provided relative paths (including Windows backslashes) to git POSIX format."""
    normalized = path_str.replace("\\", "/")
    while normalized.startswith("./"):
        normalized = normalized[2:]
    return normalized


def is_suspected_secret(rel_path):
    """Return True if path looks like an env file, private key, or credential store."""
    normalized = rel_path.replace("\\", "/")
    base = Path(normalized).name
    lower_base = base.lower()
    if lower_base in SAFE_ENV_BASENAMES:
        return False
    if lower_base == ".env" or lower_base.startswith(".env."):
        return True
    if lower_base in SECRET_EXACT_BASENAMES:
        return True
    if any(lower_base.endswith(suffix) for suffix in SECRET_SUFFIXES):
        return True
    if SECRET_REGEX.search(normalized):
        return True
    return False


def is_doc_file(rel_path):
    """Return True if path is a pure documentation/plain-text non-executable file."""
    if is_suspected_secret(rel_path):
        return False
    normalized = rel_path.replace("\\", "/")
    p = Path(normalized)
    suffix = p.suffix.lower()
    if suffix in DOC_EXTENSIONS:
        return True
    if not suffix and p.name.lower() in DOC_EXACT_STEMS:
        return True
    return False


def check_in_progress_ops(git_dir):
    """Detect unfinished merge, rebase, cherry-pick, revert, or bisect operations."""
    ops = []
    markers = [
        ("merge", "MERGE_HEAD"),
        ("rebase", "REBASE_HEAD"),
        ("rebase", "rebase-merge"),
        ("rebase", "rebase-apply"),
        ("cherry-pick", "CHERRY_PICK_HEAD"),
        ("revert", "REVERT_HEAD"),
        ("bisect", "BISECT_LOG"),
    ]
    for label, marker in markers:
        if (git_dir / marker).exists() and label not in ops:
            ops.append(label)
    return ops


def check_branch_state(repo):
    """Return (has_head_commit, is_detached_head, branch_name)."""
    head_code, _, _ = run_git(repo, "rev-parse", "--verify", "HEAD")
    has_head = head_code == 0
    sym_code, sym_out, _ = run_git(repo, "symbolic-ref", "--short", "-q", "HEAD")
    if sym_code == 0:
        return has_head, False, sym_out.strip()
    if not has_head:
        return False, False, "(unborn)"
    return True, True, "(detached)"


def cmd_snapshot(args):
    root, err = get_repo_root(args.repo)
    if not root:
        print(json.dumps({"ok": False, "error": f"Not a git repository: {err}"}))
        return 1

    status_map = parse_porcelain_z(root)
    files = {}
    for rel_path, xy in sorted(status_map.items()):
        files[rel_path] = {
            "status": xy,
            "sha256": file_fingerprint(root, rel_path),
        }

    payload = {
        "ok": True,
        "repoRoot": root,
        "dirtyCount": len(files),
        "files": files,
    }
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload))
    return 0


def cmd_resolve_base(args):
    root, err = get_repo_root(args.repo)
    if not root:
        print(json.dumps({"ok": False, "error": f"Not a git repository: {err}"}))
        return 1

    has_head, is_detached, branch = check_branch_state(root)
    status_map = parse_porcelain_z(root)
    if not has_head:
        print(
            json.dumps(
                {
                    "ok": False,
                    "repoRoot": root,
                    "branch": branch,
                    "hasUncommittedChanges": bool(status_map),
                    "error": "Repository has no commits yet; cannot resolve a prior commit range.",
                }
            )
        )
        return 0

    head_sha = run_git(root, "rev-parse", "HEAD")[1].strip()
    head_subject = run_git(root, "log", "-1", "--pretty=%s", "HEAD")[1].strip()

    if args.base:
        base_code, base_out, base_err = run_git(root, "rev-parse", "--verify", f"{args.base}^{{commit}}")
        if base_code != 0:
            print(
                json.dumps(
                    {
                        "ok": False,
                        "repoRoot": root,
                        "error": f"Invalid base ref '{args.base}': {base_err.strip()}",
                    }
                )
            )
            return 1
        review_base = base_out.strip()
        is_root_commit = False
        diff_spec = f"{review_base}..HEAD"
    else:
        parent_code, parent_out, _ = run_git(root, "rev-parse", "--verify", "HEAD~1")
        if parent_code == 0:
            review_base = parent_out.strip()
            is_root_commit = False
            diff_spec = f"{review_base}..HEAD"
        else:
            review_base = EMPTY_TREE_SHA
            is_root_commit = True
            diff_spec = f"{EMPTY_TREE_SHA} HEAD"

    stat_args = ["diff", "--stat", review_base, "HEAD"]
    _, stat_out, _ = run_git(root, *stat_args)

    print(
        json.dumps(
            {
                "ok": True,
                "repoRoot": root,
                "branch": branch,
                "detachedHead": is_detached,
                "headSha": head_sha,
                "headSubject": head_subject,
                "reviewBase": review_base,
                "isRootCommit": is_root_commit,
                "diffSpec": diff_spec,
                "hasUncommittedChanges": bool(status_map),
                "diffStat": stat_out.strip(),
            }
        )
    )
    return 0


def cmd_preflight(args):
    root, err = get_repo_root(args.repo)
    if not root:
        print(
            json.dumps(
                {
                    "ok": False,
                    "git_safety_ok": False,
                    "git_safety_reason": f"Not a git repository: {err}",
                    "has_changes_to_commit": False,
                    "needs_overlap_confirmation": False,
                    "docs_only": False,
                }
            )
        )
        return 1

    git_dir = get_git_dir(root)
    has_head, is_detached, branch = check_branch_state(root)
    in_progress = check_in_progress_ops(git_dir) if git_dir else []
    status_map = parse_porcelain_z(root)

    hard_reasons = []
    if args.expected_root:
        expected = os.path.realpath(args.expected_root)
        if root != expected:
            hard_reasons.append(f"workspace root moved from {expected} to {root}")

    if is_detached:
        hard_reasons.append("detached HEAD (refuse auto-commit without a branch)")

    if in_progress:
        hard_reasons.append(f"git operation in progress ({', '.join(in_progress)})")

    unmerged = [
        p
        for p, xy in sorted(status_map.items())
        if "U" in xy or xy in ("AA", "DD")
    ]
    if unmerged:
        hard_reasons.append(f"unmerged conflict paths: {', '.join(unmerged)}")

    preexisting = {}
    if args.preexisting_snapshot:
        snap_path = Path(args.preexisting_snapshot)
        if snap_path.exists():
            snap_data = json.loads(snap_path.read_text(encoding="utf-8"))
            preexisting = snap_data.get("files", {})

    explicit_touched = {normalize_rel_path(p) for p in (args.touched_file or [])}
    candidate_files = []
    excluded_preexisting = []
    preexisting_staged = []
    dirty_overlap = []

    if args.mode in ("A", "C"):
        for rel_path, xy in sorted(status_map.items()):
            current_hash = file_fingerprint(root, rel_path)
            if rel_path in preexisting:
                prev_hash = preexisting[rel_path].get("sha256")
                if current_hash != prev_hash or rel_path in explicit_touched:
                    dirty_overlap.append(rel_path)
                else:
                    excluded_preexisting.append(rel_path)
                    if xy[0] not in (" ", "?"):
                        preexisting_staged.append(rel_path)
            else:
                candidate_files.append(rel_path)
        if preexisting_staged:
            hard_reasons.append(
                "pre-existing staged files in git index would be included by git commit: "
                + ", ".join(preexisting_staged)
            )
    else:
        candidate_files = sorted(status_map.keys())

    all_in_scope = sorted(set(candidate_files) | set(dirty_overlap))
    suspected_secrets = [p for p in all_in_scope if is_suspected_secret(p)]
    if suspected_secrets:
        hard_reasons.append(
            "suspected secret/credential files in candidate commit scope: "
            + ", ".join(suspected_secrets)
        )

    safe_files_to_stage = [p for p in candidate_files if p not in suspected_secrets]
    safe_overlap_files = [p for p in dirty_overlap if p not in suspected_secrets]
    all_safe_with_overlap = sorted(set(safe_files_to_stage) | set(safe_overlap_files))
    needs_overlap_confirmation = bool(safe_overlap_files)
    has_changes = bool(all_in_scope)
    docs_only = bool(all_safe_with_overlap) and not suspected_secrets and all(
        is_doc_file(p) for p in all_safe_with_overlap
    )
    git_safety_ok = len(hard_reasons) == 0

    print(
        json.dumps(
            {
                "ok": True,
                "repoRoot": root,
                "branch": branch,
                "hasHeadCommit": has_head,
                "detachedHead": is_detached,
                "inProgressOps": in_progress,
                "mode": args.mode,
                "has_changes_to_commit": has_changes,
                "docs_only": docs_only,
                "needs_overlap_confirmation": needs_overlap_confirmation,
                "filesToStage": safe_files_to_stage,
                "allCandidateFilesWithOverlap": all_safe_with_overlap,
                "excludedPreexistingDirty": excluded_preexisting,
                "preexistingStagedFiles": preexisting_staged,
                "dirtyOverlap": safe_overlap_files,
                "suspectedSecretFiles": suspected_secrets,
                "git_safety_ok": git_safety_ok,
                "git_safety_reason": "; ".join(hard_reasons),
            }
        )
    )
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_snap = sub.add_parser("snapshot", help="Record pre-existing dirty files and hashes.")
    p_snap.add_argument("--repo", default=".", help="Path inside the git repository.")
    p_snap.add_argument("--out", default=None, help="Optional file path to write JSON snapshot.")
    p_snap.set_defaults(func=cmd_snapshot)

    p_base = sub.add_parser("resolve-base", help="Resolve Mode C commit range base.")
    p_base.add_argument("--repo", default=".", help="Path inside the git repository.")
    p_base.add_argument("--base", default=None, help="Optional explicit base ref/commit.")
    p_base.set_defaults(func=cmd_resolve_base)

    p_pre = sub.add_parser("preflight", help="Run read-only pre-commit safety and scope checks.")
    p_pre.add_argument("--repo", default=".", help="Path inside the git repository.")
    p_pre.add_argument("--mode", choices=["A", "B", "C"], required=True, help="Active entry mode.")
    p_pre.add_argument("--expected-root", default=None, help="Original repo root from Phase 1.")
    p_pre.add_argument(
        "--preexisting-snapshot",
        default=None,
        help="Path to snapshot JSON produced before edits began.",
    )
    p_pre.add_argument(
        "--touched-file",
        action="append",
        default=[],
        help="Relative path touched by this loop (repeatable).",
    )
    p_pre.set_defaults(func=cmd_preflight)

    args = parser.parse_args()
    sys.exit(args.func(args))


def _configure_utf8_stdio():
    for _stream in (sys.stdout, sys.stderr):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


if __name__ == "__main__":
    _configure_utf8_stdio()
    main()
