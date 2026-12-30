#!/usr/bin/env python3
"""Read-only deterministic static checker for Agent Skills.

Runs pure-stdlib, zero-write checks on a target skill directory and emits compact
JSON to stdout covering frontmatter schema, line budgets, heading/chunking/style
metrics, reference TOC/link/orphan health, script syntax (via in-memory ast.parse)
and CLI flag inventory, evals.json schema status, safety pattern hits, sibling
frontmatter metadata (skipping flat global install roots), and optional read-only
git diff detection for incremental reviews.

Usage:
    python3 -B scripts/static_checks.py <skill-dir> [--diff] [--base-ref REF]
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

ALLOWED_FRONTMATTER_KEYS = {
    "name",
    "description",
    "license",
    "allowed-tools",
    "metadata",
    "compatibility",
}

FLAT_GLOBAL_ROOT_SUFFIXES = (
    (".agents", "skills"),
    (".claude", "skills"),
    (".cursor", "skills"),
    (".codex", "skills"),
    (".gemini", "skills"),
)

MAX_SIBLINGS_IN_CATEGORY = 10

CAPS_RE = re.compile(r"\b(MUST|ALWAYS|NEVER|CRITICAL)\b")
POS_REF_RE = re.compile(
    r"\b(see above|as mentioned above|the table above|see below|"
    r"as mentioned earlier|the preceding|per the earlier section)\b",
    re.I,
)
REF_PATH_RE = re.compile(
    r"`?((?:references|scripts|assets|agents)/[A-Za-z0-9_./-]+\.[A-Za-z0-9]+)`?"
)
BOX_CHARS_RE = re.compile(r"[│├└─┌┐┘┤┬┴┼]")
WORKFLOW_HINT_RE = re.compile(
    r"(→|->|=>|\b(?:phase|step|prepare|build|publish|brainstorm|plan|"
    r"launch|evaluate|generate|monitor|verify)\b)",
    re.I,
)
DIR_TREE_HINT_RE = re.compile(
    r"(\.(?:md|py|json|sh|ts|js|yaml|yml)\b|/|scripts/|references/|assets/|agents/|src/)"
)
HTML_NOISE_RE = re.compile(r"(<!--.*?-->|<(?:span|font|br|div|p)\b[^>]*>)", re.I)
DECOR_SEP_RE = re.compile(r"^\s*(?:={4,}|\*{4,}|~{4,})\s*$")
EMOJI_RE = re.compile(
    "["
    "\U0001F300-\U0001F6FF"
    "\U0001F900-\U0001FAFF"
    "\u2600-\u27BF"
    "]"
)
CLI_FLAG_RE = re.compile(r"(?<![A-Za-z0-9_-])(--[a-z][a-z0-9-]{1,30})\b")

SAFETY_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("destructive-rm", re.compile(r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*f|\brm\s+-[a-zA-Z]*f[a-zA-Z]*r")),
    ("destructive-disk", re.compile(r"\b(?:mkfs\S*|dd\s+if=|>\s*/dev/sd)")),
    ("remote-exec", re.compile(r"\b(?:curl|wget)\b[^\n|]*\|\s*(?:ba)?sh\b")),
    ("eval-call", re.compile(r"\beval\s*\(")),
    ("exfiltration", re.compile(r"\bcurl\b[^\n]*-X\s*POST\b")),
    ("priv-escalation", re.compile(r"\b(?:chmod\s+777|sudo)\b")),
]


def _unquote_yaml_scalar(raw: str) -> str:
    val = raw.strip()
    if len(val) >= 2 and val[0] == '"' and val[-1] == '"':
        inner = val[1:-1]
        escapes = {"\\\\": "\\", '\\"': '"', "\\n": "\n", "\\r": "\r", "\\t": "\t"}
        return re.sub(r'\\(\\|"|n|r|t)', lambda m: escapes[m.group(0)], inner)
    if len(val) >= 2 and val[0] == "'" and val[-1] == "'":
        return val[1:-1].replace("''", "'")
    return val


def _fold_block_lines(lines: list[str]) -> str:
    paragraphs: list[str] = []
    buf: list[str] = []
    for line in lines:
        if line == "":
            if buf:
                paragraphs.append(" ".join(buf))
                buf = []
            paragraphs.append("")
        else:
            buf.append(line)
    if buf:
        paragraphs.append(" ".join(buf))
    return "\n".join(paragraphs)


def parse_frontmatter(text: str) -> tuple[dict[str, Any] | None, str, list[str]]:
    """Parse YAML frontmatter using stdlib only. Returns (mapping, body, errors)."""
    errors: list[str] = []
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, text, ["Missing opening '---' frontmatter delimiter on line 1"]

    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return None, text, ["Missing closing '---' frontmatter delimiter"]

    fm_lines = lines[1:end_idx]
    body = "\n".join(lines[end_idx + 1 :])
    fields: dict[str, Any] = {}
    i = 0
    while i < len(fm_lines):
        line = fm_lines[i]
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        if line[0].isspace():
            i += 1
            continue
        match = re.match(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$", line)
        if not match:
            errors.append(f"Unparseable frontmatter line {i + 2}: {line.strip()[:80]}")
            i += 1
            continue
        key, rest = match.group(1), match.group(2).rstrip()
        if rest in {"|", "|-", "|+", ">", ">-", ">+"}:
            style = rest[0]
            block: list[str] = []
            indent: int | None = None
            j = i + 1
            while j < len(fm_lines):
                nxt = fm_lines[j]
                if not nxt.strip():
                    block.append("")
                    j += 1
                    continue
                leading = len(nxt) - len(nxt.lstrip(" "))
                if leading == 0:
                    break
                if indent is None:
                    indent = leading
                block.append(nxt[min(indent, leading) :])
                j += 1
            while block and block[-1] == "":
                block.pop()
            fields[key] = _fold_block_lines(block) if style == ">" else "\n".join(block)
            i = j
        elif rest == "":
            # Nested mapping or list (e.g., metadata: or allowed-tools:)
            nested: list[str] = []
            j = i + 1
            while j < len(fm_lines):
                nxt = fm_lines[j]
                if not nxt.strip():
                    j += 1
                    continue
                if not nxt[0].isspace():
                    break
                nested.append(nxt.strip())
                j += 1
            fields[key] = nested if nested else ""
            i = j
        else:
            fields[key] = _unquote_yaml_scalar(rest)
            i += 1
    return fields, body, errors


def gfm_slug(heading: str) -> str:
    """Compute GitHub-Flavored Markdown heading anchor slug (preserving underscores)."""
    s = heading.strip().lower()
    s = re.sub(r"[^\w\s-]", "", s, flags=re.UNICODE)
    s = re.sub(r" ", "-", s)
    return s


def check_frontmatter(skill_dir: Path, text: str) -> tuple[dict[str, Any], str]:
    fm, body, parse_errors = parse_frontmatter(text)
    result: dict[str, Any] = {
        "valid": False,
        "errors": list(parse_errors),
        "keys": [],
        "name": None,
        "name_matches_dir": False,
        "description_length": 0,
        "description_has_angle_brackets": False,
        "compatibility_length": None,
    }
    if fm is None:
        return result, body

    keys = list(fm.keys())
    result["keys"] = keys
    unexpected = sorted(set(keys) - ALLOWED_FRONTMATTER_KEYS)
    if unexpected:
        result["errors"].append(f"Unexpected top-level frontmatter keys: {unexpected}")

    name = fm.get("name")
    if not isinstance(name, str) or not name.strip():
        result["errors"].append("Missing or empty string 'name'")
    else:
        result["name"] = name
        if len(name) > 64:
            result["errors"].append(f"'name' exceeds 64 chars ({len(name)})")
        if not re.match(r"^[a-z0-9]+(-[a-z0-9]+)*$", name):
            result["errors"].append(f"'name' is not strict kebab-case: {name!r}")
        matches_dir = name.lower() == skill_dir.name.lower()
        result["name_matches_dir"] = matches_dir
        if not matches_dir:
            result["errors"].append(
                f"'name' ({name!r}) does not match directory ({skill_dir.name!r})"
            )

    desc = fm.get("description")
    if not isinstance(desc, str) or not desc.strip():
        result["errors"].append("Missing or empty string 'description'")
    else:
        result["description_length"] = len(desc)
        has_angle = "<" in desc or ">" in desc
        result["description_has_angle_brackets"] = has_angle
        if has_angle:
            result["errors"].append("'description' contains forbidden '<' or '>'")
        if len(desc) > 1024:
            result["errors"].append(f"'description' exceeds 1024 chars ({len(desc)})")

    compat = fm.get("compatibility")
    if compat is not None and compat != "":
        if not isinstance(compat, str):
            result["errors"].append("'compatibility' must be a string")
        else:
            result["compatibility_length"] = len(compat)
            if len(compat) > 500:
                result["errors"].append(f"'compatibility' exceeds 500 chars ({len(compat)})")

    result["valid"] = len(result["errors"]) == 0
    return result, body


def analyze_skill_body(text: str) -> dict[str, Any]:
    lines = text.splitlines()
    total_lines = len(lines)
    blank_lines = sum(1 for ln in lines if not ln.strip())

    # Locate frontmatter end so body checks skip frontmatter lines
    fm_end = 0
    if lines and lines[0].strip() == "---":
        for idx in range(1, len(lines)):
            if lines[idx].strip() == "---":
                fm_end = idx + 1
                break

    in_fence = False
    fenced_lines = 0
    non_fenced_non_blank = 0
    max_heading_depth = 0
    deep_headings: list[dict[str, Any]] = []
    heading_skips: list[dict[str, Any]] = []
    prev_heading_level = 0
    caps_hits: list[dict[str, Any]] = []
    pos_ref_hits: list[dict[str, Any]] = []
    wide_tables: list[dict[str, Any]] = []
    dense_paragraphs: list[dict[str, Any]] = []
    visual_noise: list[dict[str, Any]] = []
    ascii_blocks: list[dict[str, Any]] = []

    para_lines: list[str] = []
    para_start = 0

    def flush_para() -> None:
        nonlocal para_lines, para_start
        if para_lines:
            wc = len(" ".join(para_lines).split())
            if wc > 100:
                dense_paragraphs.append({"line": para_start, "words": wc})
            para_lines = []

    fence_buf: list[tuple[int, str]] = []
    fence_start = 0

    for lineno in range(fm_end + 1, total_lines + 1):
        raw = lines[lineno - 1]
        stripped = raw.strip()
        if stripped.startswith("```"):
            flush_para()
            if not in_fence:
                in_fence = True
                fence_start = lineno
                fence_buf = []
            else:
                in_fence = False
                # Inspect completed fenced block for ASCII box-drawing diagrams
                box_count = sum(len(BOX_CHARS_RE.findall(s)) for _, s in fence_buf)
                if box_count >= 2:
                    joined = "\n".join(s for _, s in fence_buf)
                    kind = (
                        "directory-tree"
                        if DIR_TREE_HINT_RE.search(joined) and not WORKFLOW_HINT_RE.search(joined)
                        else "workflow-diagram"
                        if WORKFLOW_HINT_RE.search(joined)
                        else "mixed-or-other"
                    )
                    ascii_blocks.append(
                        {"start_line": fence_start, "end_line": lineno, "box_chars": box_count, "kind": kind}
                    )
            fenced_lines += 1
            continue

        if in_fence:
            fenced_lines += 1
            fence_buf.append((lineno, raw))
            continue

        if stripped:
            non_fenced_non_blank += 1

        # Headings
        hm = re.match(r"^(#{1,6})\s+(.+)$", raw)
        if hm:
            flush_para()
            lvl = len(hm.group(1))
            max_heading_depth = max(max_heading_depth, lvl)
            if lvl > 4:
                deep_headings.append({"line": lineno, "level": lvl, "text": hm.group(2).strip()})
            if prev_heading_level > 0 and lvl > prev_heading_level + 1:
                heading_skips.append(
                    {"line": lineno, "from": prev_heading_level, "to": lvl, "text": hm.group(2).strip()}
                )
            prev_heading_level = lvl
            continue

        # Table rows & list items break paragraphs
        if not stripped or stripped.startswith(("-", "*", "|")) or re.match(r"^\d+\.\s", stripped):
            flush_para()
            if stripped.startswith("|") and stripped.count("|") > 6:
                wide_tables.append({"line": lineno, "pipes": stripped.count("|")})
        else:
            if not para_lines:
                para_start = lineno
            para_lines.append(stripped)

        # Caps directives outside code fences
        caps = CAPS_RE.findall(raw)
        if caps:
            caps_hits.append({"line": lineno, "tokens": caps, "text": stripped[:120]})

        # Bare positional references
        pos = POS_REF_RE.findall(raw)
        if pos and "§" not in raw:
            pos_ref_hits.append({"line": lineno, "matches": pos, "text": stripped[:120]})

        # Visual noise
        if EMOJI_RE.search(raw):
            visual_noise.append({"line": lineno, "kind": "emoji", "text": stripped[:100]})
        if HTML_NOISE_RE.search(raw):
            visual_noise.append({"line": lineno, "kind": "html", "text": stripped[:100]})
        if DECOR_SEP_RE.match(raw):
            visual_noise.append({"line": lineno, "kind": "separator", "text": stripped[:100]})

    flush_para()

    return {
        "total_lines": total_lines,
        "blank_lines": blank_lines,
        "fenced_lines": fenced_lines,
        "non_fenced_lines": total_lines - fenced_lines,
        "non_fenced_non_blank_lines": non_fenced_non_blank,
        "max_heading_depth": max_heading_depth,
        "deep_headings": deep_headings,
        "heading_skips": heading_skips,
        "all_caps_directives": caps_hits,
        "all_caps_per_100_lines": round(len(caps_hits) * 100.0 / max(total_lines, 1), 1),
        "bare_positional_refs": pos_ref_hits,
        "wide_tables": wide_tables,
        "dense_paragraphs": dense_paragraphs,
        "ascii_diagrams": [b for b in ascii_blocks if b["kind"] != "directory-tree"],
        "visual_noise": visual_noise,
    }


def extract_argparse_flags(py_source: str) -> list[str]:
    """Extract long CLI flags (--flag) declared in argparse add_argument calls via AST."""
    flags: set[str] = set()
    try:
        tree = ast.parse(py_source)
    except SyntaxError:
        return []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            fn = node.func
            name = fn.attr if isinstance(fn, ast.Attribute) else getattr(fn, "id", "")
            if name == "add_argument":
                for arg in node.args:
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                        if arg.value.startswith("--"):
                            flags.add(arg.value)
    return sorted(flags)


def _extract_non_template_text(body: str) -> str:
    """Return body lines excluding non-shell fenced blocks (e.g. markdown/text report templates)."""
    kept: list[str] = []
    in_fence = False
    is_shell_fence = False
    for line in body.splitlines():
        s = line.strip()
        if s.startswith("```"):
            if not in_fence:
                lang = s[3:].strip().lower()
                in_fence = True
                is_shell_fence = lang in {"bash", "sh", "zsh", "shell"}
            else:
                in_fence = False
                is_shell_fence = False
            continue
        if not in_fence or is_shell_fence:
            kept.append(line)
    return "\n".join(kept)


def _check_shell_executable(path: Path, rel: str) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """Verify POSIX +x on .sh scripts; on Windows inspect git index 100755 or report explicit skip."""
    if os.name != "nt":
        if not os.access(path, os.X_OK):
            return {"path": rel, "issue": "missing execute bit (+x)"}, None
        return None, None

    try:
        proc = subprocess.run(
            ["git", "ls-files", "-s", "--", path.name],
            cwd=str(path.parent),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
        )
    except Exception as exc:
        return None, {
            "path": rel,
            "check": "shell-execute-bit",
            "reason": f"Windows cannot verify POSIX +x (git unavailable: {exc}); verify mode 100755 on POSIX",
        }

    if proc.returncode == 0 and proc.stdout.strip():
        mode = proc.stdout.strip().splitlines()[0].split()[0]
        if mode == "100755":
            return None, None
        return {
            "path": rel,
            "issue": f"missing execute bit (+x) in git index (mode {mode}; run: git update-index --chmod=+x {rel})",
        }, None

    reason = (
        "untracked .sh file on Windows (stage and set 100755 via git update-index --chmod=+x)"
        if proc.returncode == 0
        else "non-git directory on Windows (os.X_OK is always true; verify +x on POSIX or git mode 100755)"
    )
    return None, {"path": rel, "check": "shell-execute-bit", "reason": reason}


def check_resources(skill_dir: Path, skill_body: str) -> dict[str, Any]:
    active_body = _extract_non_template_text(skill_body)
    mentioned_paths = sorted(set(REF_PATH_RE.findall(active_body)))
    broken_paths = [p for p in mentioned_paths if not (skill_dir / p).exists()]

    inventory: dict[str, list[dict[str, Any]]] = {}
    ref_texts: dict[str, str] = {}
    oversized_no_toc: list[dict[str, Any]] = []
    broken_toc_anchors: list[dict[str, Any]] = []
    script_issues: list[dict[str, Any]] = []
    platform_skipped_checks: list[dict[str, Any]] = []
    script_flags: dict[str, list[str]] = {}
    safety_hits: list[dict[str, Any]] = []

    def scan_safety(rel_path: str, content: str) -> None:
        for idx, line in enumerate(content.splitlines(), 1):
            for label, pat in SAFETY_PATTERNS:
                if pat.search(line):
                    safety_hits.append(
                        {"file": rel_path, "line": idx, "pattern": label, "text": line.strip()[:120]}
                    )

    scan_safety("SKILL.md", skill_body)

    for sub in ("references", "scripts", "assets", "agents"):
        sub_dir = skill_dir / sub
        if not sub_dir.is_dir():
            continue
        entries: list[dict[str, Any]] = []
        for path in sorted(sub_dir.rglob("*")):
            if not path.is_file() or "__pycache__" in path.parts or path.suffix == ".pyc":
                continue
            rel = path.relative_to(skill_dir).as_posix()
            try:
                content = path.read_text(encoding="utf-8")
                line_count = len(content.splitlines())
                is_text = True
            except UnicodeDecodeError:
                content = ""
                line_count = 0
                is_text = False

            entry: dict[str, Any] = {"path": rel, "lines": line_count}
            if is_text:
                scan_safety(rel, content)

            if sub == "references" and is_text:
                ref_texts[rel] = content
                head_slice = content[:2500]
                toc_anchors = re.findall(r"^\s*(?:\d+\.|[-*])\s+\[[^\]]+\]\(#([^)]+)\)", head_slice, re.M)
                has_toc = bool(
                    re.search(r"(Table of Contents|\bTOC\b|^##\s*(?:Contents|目录)\b)", head_slice, re.I | re.M)
                    or len(toc_anchors) >= 3
                )
                entry["has_toc"] = has_toc
                if line_count > 300 and not has_toc:
                    oversized_no_toc.append({"path": rel, "lines": line_count})
                if toc_anchors:
                    h_slugs = {
                        gfm_slug(m.group(1))
                        for m in re.finditer(r"^#{2,6}\s+(.+)$", content, re.M)
                    }
                    missing = [a for a in toc_anchors if a not in h_slugs]
                    if missing:
                        broken_toc_anchors.append({"path": rel, "missing_anchors": missing})

            if sub == "scripts":
                if path.suffix == ".sh":
                    issue, skipped = _check_shell_executable(path, rel)
                    if issue is not None:
                        script_issues.append(issue)
                    if skipped is not None:
                        platform_skipped_checks.append(skipped)
                if path.suffix == ".py" and is_text:
                    try:
                        ast.parse(content, filename=str(path))
                    except SyntaxError as exc:
                        script_issues.append(
                            {"path": rel, "issue": f"SyntaxError line {exc.lineno}: {exc.msg}"}
                        )
                    else:
                        flags = extract_argparse_flags(content)
                        if flags:
                            script_flags[rel] = flags

            entries.append(entry)
        if entries:
            inventory[sub] = entries

    # Module import __init__.py check
    if re.search(r"python3?\s+-m\s+scripts\b", skill_body) and not (skill_dir / "scripts" / "__init__.py").is_file():
        script_issues.append({"path": "scripts/__init__.py", "issue": "missing __init__.py for python -m scripts"})

    # Orphan checks
    all_ref_blob = "\n".join(ref_texts.values())
    orphan_references = [
        e["path"]
        for e in inventory.get("references", [])
        if e["path"] not in skill_body and Path(e["path"]).name not in skill_body
    ]
    orphan_agents = [
        e["path"]
        for e in inventory.get("agents", [])
        if (e["path"] not in skill_body and Path(e["path"]).name not in skill_body)
        and (e["path"] not in all_ref_blob and Path(e["path"]).name not in all_ref_blob)
    ]
    orphan_scripts_assets = [
        e["path"]
        for sub in ("scripts", "assets")
        for e in inventory.get(sub, [])
        if Path(e["path"]).name != "__init__.py"
        and (e["path"] not in skill_body and Path(e["path"]).name not in skill_body)
        and (e["path"] not in all_ref_blob and Path(e["path"]).name not in all_ref_blob)
    ]

    # Doc-mentioned CLI flags vs script argparse flags (only when argparse flags exist)
    doc_flag_mismatches: list[str] = []
    if script_flags:
        all_script_flags = {f for flist in script_flags.values() for f in flist}
        doc_blob = skill_body + "\n" + all_ref_blob
        doc_flags = set(CLI_FLAG_RE.findall(doc_blob))
        # Filter obvious non-script generic prose flags only if needed; report flags not in argparse
        doc_flag_mismatches = sorted(doc_flags - all_script_flags)

    # Evals static presence & schema check
    evals_info: dict[str, Any] = {"present": False}
    evals_path = skill_dir / "evals" / "evals.json"
    if evals_path.is_file():
        evals_info["present"] = True
        try:
            ev = json.loads(evals_path.read_text(encoding="utf-8"))
            cases = ev.get("evals", []) if isinstance(ev, dict) else []
            evals_info["valid_json"] = True
            evals_info["skill_name"] = ev.get("skill_name") if isinstance(ev, dict) else None
            evals_info["case_count"] = len(cases)
            evals_info["cases_with_assertions"] = sum(
                1 for c in cases if isinstance(c, dict) and (c.get("assertions") or c.get("expectations"))
            )
        except Exception as exc:
            evals_info["valid_json"] = False
            evals_info["error"] = str(exc)

    return {
        "mentioned_paths": mentioned_paths,
        "broken_paths": broken_paths,
        "inventory": inventory,
        "oversized_references_without_toc": oversized_no_toc,
        "broken_toc_anchors": broken_toc_anchors,
        "orphan_references": orphan_references,
        "orphan_agents": orphan_agents,
        "orphan_scripts_or_assets": orphan_scripts_assets,
        "script_issues": script_issues,
        "platform_skipped_checks": platform_skipped_checks,
        "script_argparse_flags": script_flags,
        "doc_flags_absent_from_argparse": doc_flag_mismatches,
        "evals": evals_info,
        "safety_pattern_hits": safety_hits,
    }


def discover_siblings(skill_dir: Path) -> dict[str, Any]:
    parent = skill_dir.resolve().parent
    parts = parent.parts
    for suffix in FLAT_GLOBAL_ROOT_SUFFIXES:
        if len(parts) >= len(suffix) and parts[-len(suffix) :] == suffix:
            return {
                "scanned": False,
                "skip_reason": f"flat global install root ({parent})",
                "siblings": [],
            }

    candidates = sorted(
        d for d in parent.iterdir()
        if d.is_dir() and d.resolve() != skill_dir.resolve() and (d / "SKILL.md").is_file()
    )
    if len(candidates) >= MAX_SIBLINGS_IN_CATEGORY:
        return {
            "scanned": False,
            "skip_reason": f"parent holds {len(candidates) + 1} skills (exceeds category threshold {MAX_SIBLINGS_IN_CATEGORY})",
            "siblings": [],
        }

    siblings: list[dict[str, Any]] = []
    for sib in candidates:
        fm, _, errs = parse_frontmatter((sib / "SKILL.md").read_text(encoding="utf-8"))
        siblings.append(
            {
                "dir": sib.name,
                "name": fm.get("name") if fm else None,
                "description": fm.get("description") if fm else None,
                "parse_errors": errs,
            }
        )
    return {"scanned": True, "skip_reason": None, "siblings": siblings}


def inspect_git_diff(skill_dir: Path, include_diff: bool, base_ref: str | None) -> dict[str, Any]:
    info: dict[str, Any] = {"in_git_repo": False, "dirty_files": [], "diff_stat": None}
    try:
        top = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=str(skill_dir),
            capture_output=True,
            text=True,
            timeout=5, encoding="utf-8", errors="replace"
         )
        if top.returncode != 0:
            return info
        repo_root = Path(top.stdout.strip())
        rel = skill_dir.resolve().relative_to(repo_root.resolve()).as_posix()
        info["in_git_repo"] = True

        st = subprocess.run(
            ["git", "status", "--porcelain", "--", rel],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            timeout=5, encoding="utf-8", errors="replace"
         )
        if st.returncode == 0 and st.stdout.strip():
            info["dirty_files"] = [ln.strip() for ln in st.stdout.splitlines() if ln.strip()]

        if include_diff or base_ref:
            if base_ref and base_ref.startswith("-"):
                info["diff_error"] = f"Rejected unsafe --base-ref starting with '-': {base_ref!r}"
            else:
                cmd = ["git", "diff", "--stat"]
                if base_ref:
                    cmd.append(base_ref)
                cmd.extend(["--", rel])
                diff = subprocess.run(cmd, cwd=str(repo_root), capture_output=True, text=True, timeout=5, encoding="utf-8", errors="replace")
                if diff.returncode == 0 and diff.stdout.strip():
                    info["diff_stat"] = diff.stdout.strip()
    except Exception:
        pass
    return info


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only static skill checker.")
    parser.add_argument("target", help="Path to skill directory or SKILL.md")
    parser.add_argument("--diff", action="store_true", help="Include read-only git diff summary")
    parser.add_argument("--base-ref", default=None, help="Optional git base ref for --diff")
    args = parser.parse_args()

    target = Path(args.target).expanduser().resolve()
    skill_dir = target.parent if target.is_file() and target.name == "SKILL.md" else target
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        print(json.dumps({"error": f"SKILL.md not found at {skill_md}"}, ensure_ascii=False, indent=2))
        return 2

    text = skill_md.read_text(encoding="utf-8")
    fm_report, body = check_frontmatter(skill_dir, text)
    body_report = analyze_skill_body(text)
    res_report = check_resources(skill_dir, body)
    sib_report = discover_siblings(skill_dir)
    git_report = inspect_git_diff(skill_dir, args.diff, args.base_ref)

    report = {
        "skill_dir": str(skill_dir),
        "frontmatter": fm_report,
        "body": body_report,
        "resources": res_report,
        "siblings": sib_report,
        "git": git_report,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def _configure_utf8_stdio():
    for _stream in (sys.stdout, sys.stderr):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


if __name__ == "__main__":
    _configure_utf8_stdio()
    sys.exit(main())
