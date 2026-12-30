#!/usr/bin/env python3
"""Run live router trigger evaluation for a skill description.

Tests whether a skill's description causes an agent router to load the skill for
a set of positive and near-miss negative queries using a stratified train/test
split. Uses Python standard library only.

Supports two live adapters:
- `custom` (`--router-cmd`): host-agnostic command receiving SKILL_NAME,
  SKILL_DESCRIPTION, SKILL_PATH, TRIGGER_QUERY (and optional SKILL_ROUTER_MODEL)
  in the environment and printing JSON `{"triggered": true|false}` (or `true`/`false`).
- `claude` (`--router-bin`, default `claude`): built-in stream-json adapter when
  Claude Code CLI is installed.

Exit codes:
    0 — evaluation succeeded and JSON report emitted
    1 — one or more query runs errored (launch failure, timeout, non-zero exit,
        or unparseable output); JSON report still emitted with error details
    2 — invalid arguments, malformed eval set, or unreadable SKILL.md
    3 — no live router command available (caller should pass --router-cmd or fall
        back to simulated description-only evaluation)

Usage:
    python3 -B run_trigger_eval.py --eval-set trigger-queries.json --skill-path <dir>
                                   [--description TEXT] [--adapter auto|custom|claude]
                                   [--router-cmd CMD] [--router-bin BIN]
                                   [--holdout 0.4] [--runs 3] [--threshold 0.5]
                                   [--model MODEL] [-o out.json]
"""

from __future__ import annotations

import argparse
import json
import os
import queue
import random
import re
import shlex
import shutil
import signal
import subprocess
import sys
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Callable


def _resolve_executable(executable: str) -> str | None:
    """Resolve an executable via PATH (including Windows PATHEXT .cmd/.bat/.exe) or direct file path."""
    found = shutil.which(executable)
    if found is not None:
        return found
    candidate = Path(executable)
    if not candidate.is_file():
        return None
    if os.name == "nt" and candidate.suffix.lower() in {".py", ".pyw"}:
        return str(candidate)
    if os.access(candidate, os.X_OK):
        return str(candidate)
    return None


def _python_wrapped(argv: list[str]) -> list[str]:
    """Allow executable Python scripts to be passed directly on Windows."""
    if os.name == "nt" and argv:
        candidate = Path(argv[0])
        if candidate.is_file() and candidate.suffix.lower() in {".py", ".pyw"}:
            return [sys.executable, str(candidate), *argv[1:]]
    return argv


def _prepare_command(argv: list[str]) -> list[str]:
    """Resolve argv[0] for reliable cross-platform launch (e.g. Windows .cmd/.bat) and wrap .py on Windows."""
    if not argv:
        return argv
    resolved = _resolve_executable(argv[0])
    cmd = [resolved if resolved is not None else argv[0], *argv[1:]]
    return _python_wrapped(cmd)


def _terminate_process_tree(process: subprocess.Popen) -> None:
    """Reliably terminate a subprocess and its descendant process tree without leaving orphans."""
    if process.poll() is not None:
        return
    if os.name == "nt":
        try:
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(process.pid)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=5,
            )
        except (OSError, subprocess.TimeoutExpired):
            pass
        if process.poll() is None:
            try:
                process.kill()
            except OSError:
                pass
    else:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except (OSError, AttributeError):
            try:
                process.kill()
            except OSError:
                pass
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        try:
            process.kill()
            process.wait(timeout=2)
        except (OSError, subprocess.TimeoutExpired):
            pass


def _split_router_cmd(router_cmd: str) -> list[str]:
    """Parse either a JSON argv array (Windows-safe) or a POSIX-style command string."""
    text = router_cmd.strip()
    if text.startswith("["):
        try:
            raw = json.loads(text)
        except json.JSONDecodeError:
            raw = None
        if isinstance(raw, list) and raw and all(isinstance(item, str) and item for item in raw):
            return raw
    if os.name == "nt":
        parts = shlex.split(text, posix=False)
        return [p[1:-1] if len(p) >= 2 and p[0] == p[-1] and p[0] in ("\"", "'") else p for p in parts]
    return shlex.split(text)


def _unquote_yaml_scalar(raw: str) -> str:
    value = raw.strip()
    if len(value) >= 2 and value[0] == '"' and value[-1] == '"':
        inner = value[1:-1]
        escapes = {
            "\\\\": "\\",
            '\\"': '"',
            "\\n": "\n",
            "\\r": "\r",
            "\\t": "\t",
        }
        return re.sub(r'\\(\\|"|n|r|t)', lambda m: escapes[m.group(0)], inner)
    if len(value) >= 2 and value[0] == "'" and value[-1] == "'":
        return value[1:-1].replace("''", "'")
    return value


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


def parse_skill_frontmatter(skill_dir: Path) -> tuple[str, str]:
    """Parse name and description from <skill_dir>/SKILL.md using stdlib only."""
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        raise ValueError(f"SKILL.md not found in {skill_dir}")

    text = skill_md.read_text(encoding="utf-8")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError(f"Missing opening YAML frontmatter delimiter in {skill_md}")

    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        raise ValueError(f"Missing closing YAML frontmatter delimiter in {skill_md}")

    fm_lines = lines[1:end_idx]
    fields: dict[str, str] = {}
    i = 0
    while i < len(fm_lines):
        line = fm_lines[i]
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        match = re.match(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$", line)
        if not match:
            i += 1
            continue
        key, rest = match.group(1), match.group(2).rstrip()
        if rest in {"|", "|-", "|+", ">", ">-", ">+"}:
            style = rest[0]
            chomp = rest[1:] if len(rest) > 1 else ""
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
                block.append(nxt[min(indent, leading):])
                j += 1
            while block and block[-1] == "" and chomp != "+":
                block.pop()
            val = "\n".join(block) if style == "|" else _fold_block_lines(block)
            if chomp == "" and block:
                val += "\n"
            fields[key] = val.strip() if style == ">" and chomp == "-" else val.rstrip("\n") if chomp == "-" else val
            i = j
            continue

        parts = [rest]
        j = i + 1
        while j < len(fm_lines):
            nxt = fm_lines[j]
            if nxt.startswith((" ", "\t")) and nxt.strip():
                parts.append(nxt.strip())
                j += 1
            else:
                break
        joined = " ".join(p for p in parts if p)
        fields[key] = _unquote_yaml_scalar(joined)
        i = j

    name = fields.get("name", "").strip()
    description = fields.get("description", "").strip()
    if not name:
        raise ValueError(f"Missing 'name' in frontmatter of {skill_md}")
    if not description:
        raise ValueError(f"Missing 'description' in frontmatter of {skill_md}")
    return name, description


def split_eval_set(
    eval_set: list[dict],
    holdout: float = 0.4,
    seed: int = 42,
) -> tuple[list[dict], list[dict]]:
    """Deterministically split eval_set into stratified train and test lists."""
    if holdout <= 0 or not eval_set:
        return list(eval_set), []

    rng = random.Random(seed)
    positives = [dict(item) for item in eval_set if item.get("should_trigger")]
    negatives = [dict(item) for item in eval_set if not item.get("should_trigger")]
    rng.shuffle(positives)
    rng.shuffle(negatives)

    def _slice(group: list[dict]) -> tuple[list[dict], list[dict]]:
        if len(group) < 2:
            return group, []
        n_test = max(1, min(len(group) - 1, int(round(len(group) * holdout))))
        return group[n_test:], group[:n_test]

    pos_train, pos_test = _slice(positives)
    neg_train, neg_test = _slice(negatives)
    return pos_train + neg_train, pos_test + neg_test


def find_project_root(start: Path | None = None) -> Path:
    """Walk upward from start looking for a .claude/ directory."""
    current = (start or Path.cwd()).resolve()
    for parent in [current, *current.parents]:
        if (parent / ".claude").is_dir():
            return parent
    return current


def parse_custom_router_output(stdout: str) -> bool:
    """Parse boolean trigger verdict from a custom router command's stdout."""
    lines = [line.strip() for line in stdout.splitlines() if line.strip()]
    if not lines:
        raise ValueError("Custom router command produced empty stdout")

    for candidate in (stdout.strip(), lines[-1]):
        try:
            parsed = json.loads(candidate)
            if isinstance(parsed, bool):
                return parsed
            if isinstance(parsed, dict) and isinstance(parsed.get("triggered"), bool):
                return parsed["triggered"]
        except json.JSONDecodeError:
            pass

    tail = lines[-1].lower()
    if tail in {"true", "1", "yes"}:
        return True
    if tail in {"false", "0", "no"}:
        return False
    raise ValueError(f"Unparseable custom router output: {lines[-1][:120]!r}")


def run_custom_router_query(
    query: str,
    skill_name: str,
    description: str,
    timeout: int,
    project_root: Path,
    model: str | None = None,
    router_cmd: str = "",
    skill_path: Path | None = None,
) -> bool:
    """Run a host-agnostic custom router command without shell expansion."""
    argv = _prepare_command(_split_router_cmd(router_cmd))
    if not argv:
        raise ValueError("Empty --router-cmd")

    env = dict(os.environ)
    env["SKILL_NAME"] = skill_name
    env["SKILL_DESCRIPTION"] = description
    env["TRIGGER_QUERY"] = query
    if skill_path is not None:
        env["SKILL_PATH"] = str(skill_path.resolve())
    if model:
        env["SKILL_ROUTER_MODEL"] = model

    popen_kwargs: dict = {
        "stdout": subprocess.PIPE,
        "stderr": subprocess.PIPE,
        "text": True,
        "encoding": "utf-8",
        "errors": "replace",
        "cwd": str(project_root),
        "env": env,
    }
    if os.name != "nt":
        popen_kwargs["start_new_session"] = True

    process = subprocess.Popen(argv, **popen_kwargs)
    try:
        stdout, stderr = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        _terminate_process_tree(process)
        try:
            process.communicate(timeout=2)
        except (OSError, ValueError, subprocess.TimeoutExpired):
            pass
        raise
    finally:
        if process.stdout is not None:
            process.stdout.close()
        if process.stderr is not None:
            process.stderr.close()

    if process.returncode != 0:
        raise RuntimeError(
            f"Custom router exited {process.returncode}: {(stderr or '').strip()[:200]}"
        )
    return parse_custom_router_output(stdout or "")


def parse_stream_event(line: str, clean_name: str, state: dict) -> bool | None:
    """Inspect one NDJSON event line from `claude -p --output-format stream-json`.

    Returns True/False once the routing decision is known, or None to keep reading.
    """
    stripped = line.strip()
    if not stripped:
        return None
    try:
        event = json.loads(stripped)
    except json.JSONDecodeError:
        return None
    if not isinstance(event, dict):
        return None

    etype = event.get("type")
    if etype == "stream_event":
        se = event.get("event") or {}
        se_type = se.get("type", "")
        if se_type == "content_block_start":
            cb = se.get("content_block") or {}
            if cb.get("type") == "tool_use":
                tool_name = cb.get("name", "")
                if tool_name in ("Skill", "Read"):
                    state["pending_tool_name"] = tool_name
                    state["accumulated_json"] = ""
                    initial_input = cb.get("input")
                    if initial_input and clean_name in json.dumps(initial_input):
                        state["triggered"] = True
                        return True
                else:
                    return False
        elif se_type == "content_block_delta" and state.get("pending_tool_name"):
            delta = se.get("delta") or {}
            if delta.get("type") == "input_json_delta":
                state["accumulated_json"] = state.get("accumulated_json", "") + delta.get("partial_json", "")
                if clean_name in state["accumulated_json"]:
                    state["triggered"] = True
                    return True
        elif se_type in ("content_block_stop", "message_stop"):
            if state.get("pending_tool_name"):
                hit = clean_name in state.get("accumulated_json", "")
                state["pending_tool_name"] = None
                state["triggered"] = hit
                return hit
            if se_type == "message_stop":
                return bool(state.get("triggered", False))
    elif etype == "assistant":
        message = event.get("message") or {}
        for content_item in message.get("content") or []:
            if not isinstance(content_item, dict) or content_item.get("type") != "tool_use":
                continue
            tool_name = content_item.get("name", "")
            tool_input = content_item.get("input") or {}
            hit = False
            if tool_name == "Skill" and clean_name in str(tool_input.get("skill", "")):
                hit = True
            elif tool_name == "Read" and clean_name in str(tool_input.get("file_path", "")):
                hit = True
            state["triggered"] = hit
            return hit
    elif etype == "result":
        return bool(state.get("triggered", False))

    return None


def run_single_query(
    query: str,
    skill_name: str,
    description: str,
    timeout: int,
    project_root: Path,
    model: str | None = None,
    router_bin: str = "claude",
) -> bool:
    """Register a temporary command with `description` and test whether `query` triggers it."""
    unique_id = uuid.uuid4().hex[:8]
    clean_name = f"{skill_name}-skill-{unique_id}"
    commands_dir = Path(project_root) / ".claude" / "commands"
    command_file = commands_dir / f"{clean_name}.md"

    try:
        commands_dir.mkdir(parents=True, exist_ok=True)
        indented_desc = "\n  ".join(description.splitlines() or [""])
        command_file.write_text(
            f"---\n"
            f"description: |\n"
            f"  {indented_desc}\n"
            f"---\n\n"
            f"# {skill_name}\n\n"
            f"This skill handles: {description}\n",
            encoding="utf-8",
        )

        cmd = [
            *_prepare_command([router_bin]),
            "-p", query,
            "--output-format", "stream-json",
            "--verbose",
            "--include-partial-messages",
        ]
        if model:
            cmd.extend(["--model", model])

        env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}
        popen_kwargs: dict = {
            "stdout": subprocess.PIPE,
            "stderr": subprocess.DEVNULL,
            "cwd": str(project_root),
            "env": env,
        }
        if os.name != "nt":
            popen_kwargs["start_new_session"] = True

        process = subprocess.Popen(cmd, **popen_kwargs)

        state: dict = {"pending_tool_name": None, "accumulated_json": "", "triggered": False}
        deadline = time.time() + timeout
        events: "queue.Queue[str | None]" = queue.Queue()

        def _pump() -> None:
            try:
                assert process.stdout is not None
                for raw_line in iter(process.stdout.readline, b""):
                    events.put(raw_line.decode("utf-8", errors="replace"))
            except (OSError, ValueError):
                pass
            finally:
                events.put(None)

        reader = threading.Thread(target=_pump, daemon=True)
        reader.start()

        verdict: bool | None = None
        timed_out = False
        try:
            while True:
                remaining_time = deadline - time.time()
                if remaining_time <= 0:
                    timed_out = True
                    break
                try:
                    line = events.get(timeout=min(0.5, remaining_time))
                except queue.Empty:
                    if process.poll() is not None and events.empty():
                        break
                    continue
                if line is None:
                    break
                parsed = parse_stream_event(line, clean_name, state)
                if parsed is not None:
                    verdict = parsed
                    break
        finally:
            if verdict is not None or timed_out or process.poll() is None:
                _terminate_process_tree(process)
            else:
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    _terminate_process_tree(process)
            if process.stdout is not None:
                try:
                    process.stdout.close()
                except OSError:
                    pass
            reader.join(timeout=2.0)

        if verdict is not None:
            return verdict
        if timed_out:
            raise subprocess.TimeoutExpired(cmd, timeout)
        if process.returncode not in (0, None):
            raise RuntimeError(f"Router CLI exited with status {process.returncode}")
        return bool(state.get("triggered", False))
    finally:
        if command_file.exists():
            command_file.unlink()


def evaluate_queries(
    queries: list[dict],
    skill_name: str,
    description: str,
    runs_per_query: int = 3,
    threshold: float = 0.5,
    workers: int = 6,
    timeout: int = 30,
    project_root: Path | None = None,
    model: str | None = None,
    router_bin: str = "claude",
    runner: Callable[..., bool] | None = None,
) -> dict:
    """Evaluate a query list multiple times and compute pass-rate statistics."""
    run_fn = runner or run_single_query
    root = project_root or find_project_root()
    n_runs = max(1, runs_per_query)

    per_query_outcomes: list[list[bool]] = [[] for _ in queries]
    per_query_errors: list[list[str]] = [[] for _ in queries]
    with ThreadPoolExecutor(max_workers=max(1, workers)) as executor:
        future_map = {}
        for idx, item in enumerate(queries):
            for _ in range(n_runs):
                fut = executor.submit(
                    run_fn,
                    item["query"],
                    skill_name,
                    description,
                    timeout,
                    root,
                    model,
                    router_bin,
                )
                future_map[fut] = idx

        for fut in as_completed(future_map):
            idx = future_map[fut]
            try:
                per_query_outcomes[idx].append(bool(fut.result()))
            except Exception as exc:
                print(f"warning: query evaluation failed: {exc}", file=sys.stderr)
                per_query_errors[idx].append(f"{type(exc).__name__}: {exc}")

    results = []
    for item, triggers, errors in zip(queries, per_query_outcomes, per_query_errors):
        count = sum(1 for t in triggers if t)
        completed_runs = len(triggers)
        error_count = len(errors)
        total_runs = completed_runs + error_count
        should_trigger = bool(item["should_trigger"])
        if error_count > 0:
            rate = round(count / completed_runs, 4) if completed_runs else None
            entry: dict = {
                "query": item["query"],
                "should_trigger": should_trigger,
                "triggers": count,
                "runs": total_runs,
                "completed_runs": completed_runs,
                "errors": error_count,
                "error_messages": errors,
                "trigger_rate": rate,
                "pass": False,
                "status": "error",
            }
        else:
            rate = round(count / completed_runs, 4) if completed_runs else 0.0
            passed = (rate >= threshold) if should_trigger else (rate < threshold)
            entry = {
                "query": item["query"],
                "should_trigger": should_trigger,
                "triggers": count,
                "runs": total_runs,
                "trigger_rate": rate,
                "pass": passed,
            }
        results.append(entry)

    passed_total = sum(1 for r in results if r["pass"])
    errored_queries = sum(1 for r in results if r.get("errors", 0) > 0)
    total_run_errors = sum(r.get("errors", 0) for r in results)
    total_queries = len(results)
    summary: dict = {
        "total": total_queries,
        "passed": passed_total,
        "failed": total_queries - passed_total,
        "pass_rate": round(passed_total / total_queries, 4) if total_queries else 0.0,
    }
    if total_run_errors > 0:
        summary["errored"] = errored_queries
        summary["run_errors"] = total_run_errors
    return {
        "results": results,
        "summary": summary,
    }


def _command_available(executable: str) -> bool:
    return _resolve_executable(executable) is not None


def main() -> int:
    parser = argparse.ArgumentParser(description="Cross-agent router trigger evaluation for skill descriptions")
    parser.add_argument("--eval-set", type=Path, required=True, help="Path to trigger queries JSON array")
    parser.add_argument("--skill-path", type=Path, required=True, help="Path to target skill directory")
    parser.add_argument("--description", default=None, help="Candidate description override")
    parser.add_argument(
        "--adapter",
        choices=("auto", "custom", "claude"),
        default="auto",
        help="Router adapter: custom (--router-cmd), claude (--router-bin), or auto (default)",
    )
    parser.add_argument(
        "--router-cmd",
        default=None,
        help="Host-agnostic command receiving SKILL_NAME/SKILL_DESCRIPTION/SKILL_PATH/TRIGGER_QUERY env vars (JSON argv list or shell string)",
    )
    parser.add_argument("--router-bin", default="claude", help="Router CLI executable for built-in claude adapter")
    parser.add_argument("--holdout", type=float, default=0.4, help="Held-out test fraction (default: 0.4)")
    parser.add_argument("--runs", type=int, default=3, help="Runs per query (default: 3)")
    parser.add_argument("--threshold", type=float, default=0.5, help="Trigger rate pass threshold (default: 0.5)")
    parser.add_argument("--workers", type=int, default=6, help="Concurrent worker count (default: 6)")
    parser.add_argument("--timeout", type=int, default=30, help="Per-query timeout in seconds (default: 30)")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for stratified split (default: 42)")
    parser.add_argument("--model", default=None, help="Optional model ID passed to the router adapter")
    parser.add_argument("--project-root", type=Path, default=None, help="Working directory / project root for router")
    parser.add_argument("--output", "-o", type=Path, default=None, help="Optional file path to write JSON report")
    parser.add_argument("--verbose", action="store_true", help="Print progress details to stderr")
    args = parser.parse_args()

    if not args.eval_set.is_file():
        print(f"error: eval set not found: {args.eval_set}", file=sys.stderr)
        return 2

    try:
        eval_set = json.loads(args.eval_set.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"error: failed to parse eval set {args.eval_set}: {exc}", file=sys.stderr)
        return 2

    if not isinstance(eval_set, list) or not eval_set:
        print("error: eval set must be a non-empty JSON array", file=sys.stderr)
        return 2
    for idx, entry in enumerate(eval_set):
        if not isinstance(entry, dict) or not isinstance(entry.get("query"), str) or "should_trigger" not in entry:
            print(f"error: eval item {idx} must have string 'query' and boolean 'should_trigger'", file=sys.stderr)
            return 2

    try:
        skill_name, orig_description = parse_skill_frontmatter(args.skill_path)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    selected_adapter = args.adapter
    if selected_adapter == "auto":
        selected_adapter = "custom" if args.router_cmd else "claude"

    runner_fn: Callable[..., bool]
    method_label: str
    if selected_adapter == "custom":
        if not args.router_cmd:
            print("error: --adapter custom requires --router-cmd", file=sys.stderr)
            return 2
        argv = _split_router_cmd(args.router_cmd)
        if not argv or not _command_available(argv[0]):
            notice = {
                "error": "router_cli_unavailable",
                "router_cmd": args.router_cmd,
                "message": "Custom router command executable not found; fall back to simulated evaluation.",
            }
            print(json.dumps(notice), file=sys.stderr)
            return 3
        method_label = "custom-router-cmd"
        skill_path_resolved = args.skill_path.resolve()

        def runner_fn(q, s_name, desc, timeout, root, model, _bin):
            return run_custom_router_query(
                q,
                s_name,
                desc,
                timeout,
                root,
                model=model,
                router_cmd=args.router_cmd,
                skill_path=skill_path_resolved,
            )
    else:
        if not _command_available(args.router_bin):
            notice = {
                "error": "router_cli_unavailable",
                "router_bin": args.router_bin,
                "message": (
                    f"'{args.router_bin}' CLI not found on PATH; pass --router-cmd for another "
                    "host router or fall back to simulated description-only evaluation."
                ),
            }
            print(json.dumps(notice), file=sys.stderr)
            return 3
        method_label = "claude-cli"
        runner_fn = run_single_query

    description = args.description if args.description is not None else orig_description
    project_root = args.project_root.resolve() if args.project_root else find_project_root()
    train_set, test_set = split_eval_set(eval_set, holdout=args.holdout, seed=args.seed)

    if args.verbose:
        print(
            f"Evaluating '{skill_name}' via {method_label} (train={len(train_set)}, test={len(test_set)}, runs={args.runs})",
            file=sys.stderr,
        )

    train_report = evaluate_queries(
        train_set,
        skill_name=skill_name,
        description=description,
        runs_per_query=args.runs,
        threshold=args.threshold,
        workers=args.workers,
        timeout=args.timeout,
        project_root=project_root,
        model=args.model,
        router_bin=args.router_bin,
        runner=runner_fn,
    )
    test_report = (
        evaluate_queries(
            test_set,
            skill_name=skill_name,
            description=description,
            runs_per_query=args.runs,
            threshold=args.threshold,
            workers=args.workers,
            timeout=args.timeout,
            project_root=project_root,
            model=args.model,
            router_bin=args.router_bin,
            runner=runner_fn,
        )
        if test_set
        else None
    )

    has_errors = (train_report["summary"].get("run_errors", 0) > 0) or bool(
        test_report and test_report["summary"].get("run_errors", 0) > 0
    )

    payload = {
        "method": method_label,
        "skill_name": skill_name,
        "description": description,
        "config": {
            "adapter": selected_adapter,
            "holdout": args.holdout,
            "runs_per_query": args.runs,
            "threshold": args.threshold,
            "seed": args.seed,
            "model": args.model,
        },
        "train": train_report,
        "test": test_report,
    }
    if has_errors:
        payload["status"] = "error"
        payload["has_errors"] = True

    text_out = json.dumps(payload, indent=2, ensure_ascii=False)
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text_out, encoding="utf-8")
    print(text_out)
    return 1 if has_errors else 0


def _configure_utf8_stdio():
    for _stream in (sys.stdout, sys.stderr):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


if __name__ == "__main__":
    _configure_utf8_stdio()
    raise SystemExit(main())
