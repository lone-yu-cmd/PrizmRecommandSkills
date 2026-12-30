#!/usr/bin/env python3
"""Build one static review page from an iteration directory.

Reads the layout produced by the eval workflow:

    iteration-N/
    ├── benchmark.json                (optional: aggregated stats + analyst notes)
    └── case-name/
        ├── eval_metadata.json        (optional: prompt, eval_name, assertions)
        ├── with_skill/
        │   ├── outputs/              (files to show; metadata files excluded)
        │   ├── grading.json          (optional: expectations[], summary{})
        │   └── timing.json           (optional: total_tokens, duration_ms)
        └── without_skill/            (or old_skill/; same shape)

Writes a single self-contained HTML file with two tabs: Outputs (every case with
its prompt, inline outputs, grades, previous-iteration output/feedback, and a
feedback box) and Benchmark (summary stats, delta, per-run breakdown, and
analyst notes). Exporting downloads feedback.json, which the next iteration reads.

Usage:
    python build_review.py <iteration-dir> [--skill-name NAME]
                           [--previous-iteration DIR] [--benchmark FILE] [-o OUT]

No network, no server, no dependencies beyond the Python standard library.
"""

from __future__ import annotations

import argparse
import base64
import html
import json
import mimetypes
import sys
from datetime import datetime, timezone
from pathlib import Path

MAX_INLINE_BYTES = 200_000
MAX_MEDIA_BYTES = 5_000_000
MAX_CHARS = 20_000
METADATA_FILES = {"transcript.md", "user_notes.md", "metrics.json"}
TEXT_SUFFIXES = {
    ".md", ".txt", ".json", ".yaml", ".yml", ".csv", ".py", ".js", ".ts",
    ".html", ".css", ".sh", ".toml", ".ini", ".log", ".sql", ".xml", ".rs",
    ".go", ".java", ".rb", ".tsx", ".jsx",
}
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp"}
PDF_SUFFIXES = {".pdf"}
MIME_OVERRIDES = {
    ".svg": "image/svg+xml",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
}


# ---------------------------------------------------------------- loading


def read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def get_mime_type(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in MIME_OVERRIDES:
        return MIME_OVERRIDES[ext]
    mime, _ = mimetypes.guess_type(str(path))
    return mime or "application/octet-stream"


def _config_order(name: str) -> tuple[int, str]:
    lower = name.lower()
    if lower == "with_skill" or lower.startswith(("with_", "new_")):
        return (0, lower)
    if lower in {"without_skill", "old_skill", "baseline"} or lower.startswith(("without_", "old_", "baseline")):
        return (2, lower)
    return (1, lower)


def load_outputs(config_dir: Path) -> list[dict]:
    """Return structured output descriptors for files under outputs/."""
    out_dir = config_dir / "outputs"
    if not out_dir.is_dir():
        return []
    files: list[dict] = []
    for path in sorted(p for p in out_dir.rglob("*") if p.is_file()):
        if path.name in METADATA_FILES:
            continue
        rel = path.relative_to(out_dir).as_posix()
        raw = path.read_bytes()
        suffix = path.suffix.lower()
        mime = get_mime_type(path)

        if suffix in IMAGE_SUFFIXES:
            if len(raw) <= MAX_MEDIA_BYTES:
                b64 = base64.b64encode(raw).decode("ascii")
                files.append({
                    "name": rel,
                    "kind": "image",
                    "content": "",
                    "truncated": False,
                    "data_uri": f"data:{mime};base64,{b64}",
                    "size": len(raw),
                    "note": "",
                })
            else:
                files.append({
                    "name": rel,
                    "kind": "omitted",
                    "content": "",
                    "truncated": False,
                    "data_uri": "",
                    "size": len(raw),
                    "note": f"image exceeds {MAX_MEDIA_BYTES} bytes",
                })
            continue

        if suffix in PDF_SUFFIXES:
            if len(raw) <= MAX_MEDIA_BYTES:
                b64 = base64.b64encode(raw).decode("ascii")
                files.append({
                    "name": rel,
                    "kind": "pdf",
                    "content": "",
                    "truncated": False,
                    "data_uri": f"data:application/pdf;base64,{b64}",
                    "size": len(raw),
                    "note": "",
                })
            else:
                files.append({
                    "name": rel,
                    "kind": "omitted",
                    "content": "",
                    "truncated": False,
                    "data_uri": "",
                    "size": len(raw),
                    "note": f"pdf exceeds {MAX_MEDIA_BYTES} bytes",
                })
            continue

        if suffix in TEXT_SUFFIXES:
            if b"\x00" in raw[:4096]:
                if len(raw) <= MAX_MEDIA_BYTES:
                    b64 = base64.b64encode(raw).decode("ascii")
                    files.append({
                        "name": rel,
                        "kind": "binary",
                        "content": "",
                        "truncated": False,
                        "data_uri": f"data:{mime};base64,{b64}",
                        "size": len(raw),
                        "note": "binary",
                    })
                else:
                    files.append({
                        "name": rel,
                        "kind": "omitted",
                        "content": "",
                        "truncated": False,
                        "data_uri": "",
                        "size": len(raw),
                        "note": "binary, exceeds media limit",
                    })
                continue

            if len(raw) > MAX_INLINE_BYTES:
                if len(raw) <= MAX_MEDIA_BYTES:
                    b64 = base64.b64encode(raw).decode("ascii")
                    files.append({
                        "name": rel,
                        "kind": "binary",
                        "content": "",
                        "truncated": False,
                        "data_uri": f"data:{mime};base64,{b64}",
                        "size": len(raw),
                        "note": "not inlined",
                    })
                else:
                    files.append({
                        "name": rel,
                        "kind": "omitted",
                        "content": "",
                        "truncated": False,
                        "data_uri": "",
                        "size": len(raw),
                        "note": "not inlined, exceeds media limit",
                    })
                continue

            text = raw.decode("utf-8", errors="replace").replace("\r\n", "\n").replace("\r", "\n")
            truncated = len(text) > MAX_CHARS
            files.append({
                "name": rel,
                "kind": "text",
                "content": text[:MAX_CHARS],
                "truncated": truncated,
                "data_uri": "",
                "size": len(raw),
                "note": "",
            })
            continue

        if len(raw) <= MAX_MEDIA_BYTES:
            b64 = base64.b64encode(raw).decode("ascii")
            files.append({
                "name": rel,
                "kind": "binary",
                "content": "",
                "truncated": False,
                "data_uri": f"data:{mime};base64,{b64}",
                "size": len(raw),
                "note": "not inlined",
            })
        else:
            files.append({
                "name": rel,
                "kind": "omitted",
                "content": "",
                "truncated": False,
                "data_uri": "",
                "size": len(raw),
                "note": f"binary exceeds {MAX_MEDIA_BYTES} bytes",
            })
    return files


def load_run(config_dir: Path, name: str | None = None) -> dict:
    grading = read_json(config_dir / "grading.json")
    timing = read_json(config_dir / "timing.json")
    expectations = grading.get("expectations") or []
    passed = sum(1 for e in expectations if e.get("passed"))
    return {
        "name": name or config_dir.name,
        "outputs": load_outputs(config_dir),
        "expectations": expectations,
        "graded": bool(expectations),
        "passed": passed,
        "total": len(expectations),
        "pass_rate": grading.get("summary", {}).get("pass_rate"),
        "tokens": timing.get("total_tokens"),
        "duration_s": timing.get("total_duration_seconds"),
    }


def load_case(case_dir: Path) -> dict:
    meta = read_json(case_dir / "eval_metadata.json")
    runs = []
    for sub in sorted(p for p in case_dir.iterdir() if p.is_dir()):
        repeats = sorted(r for r in sub.glob("run-*") if r.is_dir())
        if repeats:
            # multi-run layout: with_skill/run-1, with_skill/run-2, ...
            for repeat in repeats:
                runs.append(load_run(repeat, name=f"{sub.name}/{repeat.name}"))
        elif (sub / "outputs").is_dir() or (sub / "grading.json").is_file():
            runs.append(load_run(sub))
    # Primary treatments (with_*, new_*) first, then baselines — comparison reads straight.
    runs.sort(key=lambda r: _config_order(r["name"]))
    return {
        "id": case_dir.name,
        "name": meta.get("eval_name") or case_dir.name,
        "prompt": meta.get("prompt", ""),
        "assertions": meta.get("assertions") or [],
        "runs": runs,
    }


def load_iteration(root: Path | None) -> list[dict]:
    if root is None or not root.is_dir():
        return []
    cases = []
    for sub in sorted(p for p in root.iterdir() if p.is_dir()):
        case = load_case(sub)
        if case["runs"]:
            cases.append(case)
    return cases


def load_previous_feedback(previous_dir: Path | None) -> dict[str, str]:
    """Load run_id -> non-empty feedback from previous iteration's feedback.json."""
    if previous_dir is None:
        return {}
    fb_path = previous_dir / "feedback.json"
    if not fb_path.is_file():
        return {}
    data = read_json(fb_path)
    reviews = data.get("reviews")
    if not isinstance(reviews, list):
        return {}
    feedback_map: dict[str, str] = {}
    for entry in reviews:
        if not isinstance(entry, dict):
            continue
        run_id = entry.get("run_id")
        text = entry.get("feedback")
        if isinstance(run_id, str) and isinstance(text, str) and text.strip():
            feedback_map[run_id] = text.strip()
    return feedback_map


def load_benchmark(benchmark_path: Path | None, iteration_dir: Path) -> dict | None:
    """Load explicit --benchmark file or auto-detect <iteration>/benchmark.json."""
    target = benchmark_path if benchmark_path is not None else (iteration_dir / "benchmark.json")
    if not target.is_file():
        if benchmark_path is not None:
            print(f"warning: benchmark file not found: {benchmark_path}", file=sys.stderr)
        return None
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"warning: failed to read benchmark {target}: {exc}", file=sys.stderr)
        return None
    if not isinstance(data, dict) or not data:
        print(f"warning: benchmark file is empty or not a JSON object: {target}", file=sys.stderr)
        return None
    return data


# ---------------------------------------------------------------- rendering


def esc(value) -> str:
    return html.escape(str(value if value is not None else ""))


def render_grades(run: dict) -> str:
    if not run["graded"]:
        return '<p class="muted">No grading.json — not graded.</p>'
    rows = []
    for item in run["expectations"]:
        ok = item.get("passed")
        mark = "PASS" if ok else "FAIL"
        cls = "pass" if ok else "fail"
        rows.append(
            f'<li class="{cls}"><b>{mark}</b> {esc(item.get("text", ""))}'
            f'<div class="evidence">{esc(item.get("evidence", ""))}</div></li>'
        )
    return f'<ul class="grades">{"".join(rows)}</ul>'


def _normalize_output_item(item: dict | tuple) -> dict:
    if isinstance(item, dict):
        return item
    name, content, truncated = item
    if content:
        return {
            "name": name,
            "kind": "text",
            "content": content,
            "truncated": truncated,
            "data_uri": "",
            "size": None,
            "note": "",
        }
    return {
        "name": name,
        "kind": "omitted",
        "content": "",
        "truncated": False,
        "data_uri": "",
        "size": None,
        "note": "",
    }


def render_outputs(run: dict) -> str:
    raw_outputs = run.get("outputs") or []
    if not raw_outputs:
        return '<p class="muted">No output files.</p>'
    blocks = []
    for raw_item in raw_outputs:
        item = _normalize_output_item(raw_item)
        name = item.get("name", "")
        kind = item.get("kind", "text")
        size = item.get("size")
        note = item.get("note", "")
        size_label = f"{size:,} bytes" if isinstance(size, int) else ""

        if kind == "text":
            note_html = '<p class="muted">(truncated for display)</p>' if item.get("truncated") else ""
            content = item.get("content", "")
            body = f"<pre>{esc(content)}</pre>" if content else ""
            blocks.append(f'<details open><summary>{esc(name)}</summary>{body}{note_html}</details>')
        elif kind == "image":
            meta = f" ({size_label})" if size_label else ""
            uri = esc(item.get("data_uri", ""))
            body = f'<div class="media"><img src="{uri}" alt="{esc(name)}"></div>'
            blocks.append(f'<details open><summary>{esc(name)}{esc(meta)}</summary>{body}</details>')
        elif kind == "pdf":
            meta = f" ({size_label})" if size_label else ""
            uri = esc(item.get("data_uri", ""))
            dl_name = esc(Path(name).name)
            body = (
                f'<div class="media"><iframe src="{uri}" title="{esc(name)}"></iframe>'
                f'<p><a class="dl" href="{uri}" download="{dl_name}">Download {esc(name)}</a></p></div>'
            )
            blocks.append(f'<details open><summary>{esc(name)}{esc(meta)}</summary>{body}</details>')
        elif kind == "binary":
            parts = [p for p in (size_label, note) if p]
            meta = f" ({', '.join(parts)})" if parts else ""
            uri = esc(item.get("data_uri", ""))
            dl_name = esc(Path(name).name)
            body = f'<p><a class="dl" href="{uri}" download="{dl_name}">Download {esc(name)}</a></p>'
            blocks.append(f'<details open><summary>{esc(name)}{esc(meta)}</summary>{body}</details>')
        else:
            parts = [p for p in (size_label, note) if p]
            meta = f" ({', '.join(parts)})" if parts else ""
            msg = note or "Not inlined."
            blocks.append(
                f'<details><summary>{esc(name)}{esc(meta)}</summary>'
                f'<p class="muted">{esc(msg)}</p></details>'
            )
    return "".join(blocks)


def render_run(run: dict, previous: dict | None, prev_feedback: str = "") -> str:
    stats = []
    if run["graded"]:
        stats.append(f'{run["passed"]}/{run["total"]} assertions')
    if run["pass_rate"] is not None:
        stats.append(f'pass rate {run["pass_rate"]:.2f}')
    if run["tokens"]:
        stats.append(f'{run["tokens"]:,} tokens')
    if run["duration_s"] is not None:
        stats.append(f'{run["duration_s"]:.1f}s')
    prev_html = ""
    if previous is not None and previous.get("outputs"):
        prev_html = (
            '<details class="prev"><summary>Previous iteration output</summary>'
            f"{render_outputs(previous)}</details>"
        )
    prev_fb_html = ""
    if prev_feedback and prev_feedback.strip():
        prev_fb_html = (
            '<div class="prev-feedback"><strong>Previous iteration feedback:</strong> '
            f'<span>{esc(prev_feedback.strip())}</span></div>'
        )
    return f"""
    <section class="run">
      <header>
        <h3>{esc(run["name"])}</h3>
        <span class="stats">{esc(" · ".join(stats) or "ungraded")}</span>
      </header>
      {render_grades(run)}
      <h4>Outputs</h4>
      {render_outputs(run)}
      {prev_html}
      <label>Feedback for {esc(run["name"])}
        <textarea data-run-id="{esc(run["id"])}" rows="3"
          placeholder="What is wrong with this output? Empty means it looked fine."></textarea>
      </label>
      {prev_fb_html}
    </section>"""


def render_case(case: dict, prev_case: dict | None, previous_feedback: dict[str, str] | None = None) -> str:
    prev_by_name = {r["name"]: r for r in (prev_case or {}).get("runs", [])}
    fb_map = previous_feedback or {}
    for run in case["runs"]:
        run["id"] = f'{case["id"]}/{run["name"]}'
    run_blocks = []
    for run in case["runs"]:
        prev_fb = fb_map.get(run["id"]) or fb_map.get(run["id"].replace("/", "-"), "")
        run_blocks.append(render_run(run, prev_by_name.get(run["name"]), prev_feedback=prev_fb))
    runs = "".join(run_blocks)
    assertions = ""
    if case["assertions"]:
        items = "".join(f"<li>{esc(a)}</li>" for a in case["assertions"])
        assertions = f'<details><summary>Assertions under test</summary><ul>{items}</ul></details>'
    return f"""
  <article class="case">
    <h2>{esc(case["name"])}</h2>
    <p class="prompt">{esc(case["prompt"]) or '<span class="muted">(no eval_metadata.json)</span>'}</p>
    {assertions}
    <div class="runs">{runs}</div>
  </article>"""


def _fmt_stat(metric_dict: dict, fmt: str) -> str:
    if not isinstance(metric_dict, dict) or "mean" not in metric_dict:
        return "—"
    mean = metric_dict.get("mean", 0)
    std = metric_dict.get("stddev", 0)
    if fmt == "pct":
        return f"{mean * 100:.1f}% ± {std * 100:.1f}%"
    if fmt == "sec":
        return f"{mean:.1f}s ± {std:.1f}s"
    return f"{mean:.0f} ± {std:.0f}"


def render_benchmark(benchmark: dict | None) -> str:
    if not benchmark:
        return '<p class="muted">No benchmark.json provided or found in iteration directory.</p>'

    summary = benchmark.get("run_summary") or {}
    configs = sorted((k for k in summary if k != "delta"), key=_config_order)
    delta = summary.get("delta") or {}

    parts: list[str] = []
    meta = benchmark.get("metadata") or {}
    if meta:
        meta_bits = []
        if meta.get("executor_model"):
            meta_bits.append(f'Model: {esc(meta["executor_model"])}')
        if meta.get("runs_per_configuration") is not None:
            meta_bits.append(f'Runs/config: {esc(meta["runs_per_configuration"])}')
        if meta.get("timestamp"):
            meta_bits.append(f'Generated: {esc(meta["timestamp"])}')
        if meta_bits:
            parts.append(f'<p class="meta">{" · ".join(meta_bits)}</p>')

    if configs:
        headers = "".join(f'<th>{esc(c.replace("_", " ").title())}</th>' for c in configs)
        delta_th = "<th>Delta</th>" if delta else ""
        rows_html = []
        metric_specs = [
            ("Pass Rate", "pass_rate", "pct", ""),
            ("Time", "time_seconds", "sec", "s"),
            ("Tokens", "tokens", "int", ""),
        ]
        for label, key, fmt, suffix in metric_specs:
            cells = "".join(f"<td>{esc(_fmt_stat(summary.get(c, {}).get(key, {}), fmt))}</td>" for c in configs)
            d_val = delta.get(key)
            delta_td = f"<td>{esc(f'{d_val}{suffix}') if d_val is not None else '—'}</td>" if delta else ""
            rows_html.append(f"<tr><th>{esc(label)}</th>{cells}{delta_td}</tr>")
        parts.append(
            "<h3>Summary</h3>"
            f'<table class="bench"><thead><tr><th>Metric</th>{headers}{delta_th}</tr></thead>'
            f'<tbody>{"".join(rows_html)}</tbody></table>'
        )

    runs = benchmark.get("runs") or []
    if runs:
        run_rows = []
        sorted_runs = sorted(
            runs,
            key=lambda r: (
                str(r.get("eval_id", "")),
                _config_order(str(r.get("configuration", ""))),
                int(r.get("run_number", 1)),
            ),
        )
        for r in sorted_runs:
            res = r.get("result") or {}
            eval_label = r.get("eval_name") or f'eval-{r.get("eval_id", "")}'
            pr = res.get("pass_rate")
            passed = res.get("passed")
            total = res.get("total")
            if pr is not None and passed is not None and total is not None:
                pr_str = f"{pr * 100:.0f}% ({passed}/{total})"
            elif pr is not None:
                pr_str = f"{pr * 100:.0f}%"
            else:
                pr_str = "—"
            time_s = res.get("time_seconds")
            time_str = f"{time_s:.1f}s" if isinstance(time_s, (int, float)) else "—"
            toks = res.get("tokens")
            tok_str = f"{toks:,}" if isinstance(toks, (int, float)) and toks else "—"
            run_rows.append(
                "<tr>"
                f'<td>{esc(eval_label)}</td>'
                f'<td>{esc(r.get("configuration", ""))}</td>'
                f'<td>{esc(r.get("run_number", 1))}</td>'
                f'<td>{esc(pr_str)}</td>'
                f'<td>{esc(time_str)}</td>'
                f'<td>{esc(tok_str)}</td>'
                "</tr>"
            )
        parts.append(
            "<h3>Per-Eval Breakdown</h3>"
            '<table class="bench"><thead><tr>'
            "<th>Eval</th><th>Config</th><th>Run</th><th>Pass Rate</th><th>Time</th><th>Tokens</th>"
            f'</tr></thead><tbody>{"".join(run_rows)}</tbody></table>'
        )

    notes = benchmark.get("notes") or []
    if notes:
        items = "".join(f"<li>{esc(n)}</li>" for n in notes)
        parts.append(f"<h3>Analyst Notes</h3><ul class=\"notes\">{items}</ul>")

    return "".join(parts) or '<p class="muted">Benchmark file contains no summary or run entries.</p>'


def render_page(
    cases: list[dict],
    previous: list[dict],
    skill_name: str,
    source: Path,
    benchmark: dict | None = None,
    previous_feedback: dict[str, str] | None = None,
) -> str:
    prev_by_id = {c["id"]: c for c in previous}
    body = "".join(render_case(case, prev_by_id.get(case["id"]), previous_feedback) for case in cases)
    bench_html = render_benchmark(benchmark)
    bench_badge = " · loaded" if benchmark else ""
    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{esc(skill_name)} — review</title>
<style>
  :root {{ color-scheme: light dark; }}
  body {{ font: 15px/1.55 -apple-system, "Segoe UI", system-ui, sans-serif;
         max-width: 1080px; margin: 0 auto; padding: 2rem 1.25rem 6rem; }}
  h1 {{ font-size: 1.5rem; margin-bottom: .25rem; }}
  h2 {{ font-size: 1.15rem; margin: 2.5rem 0 .5rem; }}
  h3 {{ font-size: 1rem; margin: 1.25rem 0 .5rem; }}
  h4 {{ font-size: .85rem; text-transform: uppercase; letter-spacing: .04em;
        opacity: .6; margin: 1rem 0 .35rem; }}
  .meta {{ opacity: .6; font-size: .85rem; }}
  .tabs {{ display: flex; gap: .5rem; border-bottom: 1px solid rgba(128,128,128,.35);
           margin: 1.25rem 0 1rem; padding-bottom: .5rem; }}
  .tab {{ font: inherit; padding: .4rem .9rem; border-radius: 6px;
          border: 1px solid rgba(128,128,128,.4); background: transparent;
          color: inherit; cursor: pointer; }}
  .tab.active {{ background: #1a7f37; border-color: #1a7f37; color: #fff; font-weight: 600; }}
  .case {{ border-top: 1px solid rgba(128,128,128,.35); padding-top: 1rem; }}
  .prompt {{ background: rgba(128,128,128,.12); padding: .7rem .9rem;
             border-radius: 6px; white-space: pre-wrap; }}
  .run {{ border: 1px solid rgba(128,128,128,.35); border-radius: 8px;
          padding: .9rem 1rem; margin: .9rem 0; }}
  .run header {{ display: flex; justify-content: space-between; align-items: baseline;
                 gap: 1rem; flex-wrap: wrap; }}
  .run header h3 {{ margin: 0; }}
  .stats {{ font-size: .82rem; opacity: .7; }}
  pre {{ background: rgba(128,128,128,.12); padding: .7rem .9rem; border-radius: 6px;
         overflow-x: auto; font-size: .84rem; max-height: 26rem; }}
  .media {{ margin: .5rem 0; }}
  .media img {{ max-width: 100%; height: auto; border-radius: 6px;
                border: 1px solid rgba(128,128,128,.3); }}
  .media iframe {{ width: 100%; height: 28rem; border: 1px solid rgba(128,128,128,.3);
                   border-radius: 6px; background: #fff; }}
  .dl {{ color: inherit; font-weight: 500; }}
  details {{ margin: .35rem 0; }}
  summary {{ cursor: pointer; font-size: .88rem; }}
  ul.grades {{ list-style: none; padding: 0; margin: .4rem 0; font-size: .9rem; }}
  ul.grades li {{ padding: .15rem 0; }}
  .pass b {{ color: #1a7f37; }}
  .fail b {{ color: #b42318; }}
  .evidence {{ opacity: .65; font-size: .84rem; padding-left: 3.2rem; }}
  .muted {{ opacity: .6; font-size: .88rem; }}
  label {{ display: block; font-size: .85rem; margin-top: 1rem; }}
  textarea {{ width: 100%; font: inherit; font-size: .9rem; padding: .55rem;
              border-radius: 6px; border: 1px solid rgba(128,128,128,.5);
              background: transparent; color: inherit; resize: vertical; }}
  .prev-feedback {{ margin-top: .5rem; padding: .5rem .75rem; border-radius: 6px;
                    background: rgba(128,128,128,.12); font-size: .85rem; }}
  table.bench {{ width: 100%; border-collapse: collapse; margin: .5rem 0 1.25rem; font-size: .9rem; }}
  table.bench th, table.bench td {{ border: 1px solid rgba(128,128,128,.35);
                                    padding: .45rem .65rem; text-align: left; }}
  table.bench thead th {{ background: rgba(128,128,128,.15); }}
  ul.notes {{ padding-left: 1.25rem; font-size: .92rem; }}
  .bar {{ position: fixed; inset: auto 0 0 0; display: flex; gap: .75rem;
          justify-content: flex-end; align-items: center; padding: .8rem 1.5rem;
          border-top: 1px solid rgba(128,128,128,.35); background: Canvas; }}
  button {{ font: inherit; padding: .45rem 1rem; border-radius: 6px;
            border: 1px solid rgba(128,128,128,.6); background: transparent;
            color: inherit; cursor: pointer; }}
  button.primary {{ background: #1a7f37; border-color: #1a7f37; color: #fff; }}
</style>
</head>
<body>
<h1>{esc(skill_name)} — review</h1>
<p class="meta">{len(cases)} case(s) · source: {esc(source)} · generated {generated}</p>
<div class="tabs" role="tablist">
  <button type="button" class="tab active" role="tab" aria-selected="true" data-tab="outputs">Outputs ({len(cases)})</button>
  <button type="button" class="tab" role="tab" aria-selected="false" data-tab="benchmark">Benchmark{esc(bench_badge)}</button>
</div>
<div id="tab-outputs" class="tab-panel" role="tabpanel">
{body}
</div>
<div id="tab-benchmark" class="tab-panel" role="tabpanel" hidden>
{bench_html}
</div>
<div class="bar">
  <span class="muted" id="count">0 notes</span>
  <button id="export" class="primary">Export feedback.json</button>
</div>
<script>
const tabs = [...document.querySelectorAll('.tab[data-tab]')];
tabs.forEach(btn => btn.addEventListener('click', () => {{
  const target = btn.dataset.tab;
  tabs.forEach(t => {{
    const active = t.dataset.tab === target;
    t.classList.toggle('active', active);
    t.setAttribute('aria-selected', String(active));
  }});
  document.getElementById('tab-outputs').hidden = target !== 'outputs';
  document.getElementById('tab-benchmark').hidden = target !== 'benchmark';
}}));

const boxes = [...document.querySelectorAll('textarea[data-run-id]')];
const count = document.getElementById('count');
function refresh() {{
  const n = boxes.filter(b => b.value.trim()).length;
  count.textContent = n + (n === 1 ? ' note' : ' notes');
}}
boxes.forEach(b => b.addEventListener('input', refresh));
document.getElementById('export').addEventListener('click', () => {{
  const reviews = boxes
    .filter(b => b.value.trim())
    .map(b => ({{
      run_id: b.dataset.runId,
      feedback: b.value.trim(),
      timestamp: new Date().toISOString()
    }}));
  const payload = {{ reviews, status: 'complete' }};
  const blob = new Blob([JSON.stringify(payload, null, 2)], {{ type: 'application/json' }});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'feedback.json';
  a.click();
  URL.revokeObjectURL(a.href);
}});
refresh();
</script>
</body>
</html>
"""


# ---------------------------------------------------------------- main


def main() -> int:
    parser = argparse.ArgumentParser(description="Iteration directory → static review page")
    parser.add_argument("iteration", type=Path, help="Directory holding one iteration's eval cases")
    parser.add_argument("--skill-name", default=None, help="Name shown in the page title")
    parser.add_argument("--previous-iteration", type=Path, default=None,
                        help="Earlier iteration to show as 'previous output' and 'previous feedback'")
    parser.add_argument("--benchmark", type=Path, default=None,
                        help="Path to benchmark.json (auto-detects <iteration>/benchmark.json if omitted)")
    parser.add_argument("--output", "-o", type=Path, default=None,
                        help="Output HTML path (default: <iteration>/review.html)")
    args = parser.parse_args()

    if not args.iteration.is_dir():
        print(f"error: {args.iteration} is not a directory", file=sys.stderr)
        return 2

    cases = load_iteration(args.iteration)
    if not cases:
        print(f"error: no eval cases found under {args.iteration}", file=sys.stderr)
        return 2

    previous = load_iteration(args.previous_iteration) if args.previous_iteration else []
    if args.previous_iteration and not previous:
        print(f"warning: {args.previous_iteration} had no readable cases", file=sys.stderr)
    previous_feedback = load_previous_feedback(args.previous_iteration)
    benchmark = load_benchmark(args.benchmark, args.iteration)

    skill_name = args.skill_name or args.iteration.resolve().parent.name
    output = args.output or (args.iteration / "review.html")
    output.parent.mkdir(parents=True, exist_ok=True)
    html_text = render_page(
        cases,
        previous,
        skill_name,
        args.iteration,
        benchmark=benchmark,
        previous_feedback=previous_feedback,
    )
    output.write_text(html_text, encoding="utf-8")

    print(f"wrote {output}  ({len(cases)} cases, {sum(len(c['runs']) for c in cases)} runs)")
    return 0


def _configure_utf8_stdio():
    for _stream in (sys.stdout, sys.stderr):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


if __name__ == "__main__":
    _configure_utf8_stdio()
    raise SystemExit(main())
