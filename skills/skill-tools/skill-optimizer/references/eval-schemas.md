# Evaluation Schemas Reference

JSON schemas used by `skill-optimizer` evaluation workflows. Load this file when creating or validating evaluation data structures (`evals.json`, `eval_metadata.json`, `timing.json`, `grading.json`, `benchmark.json`, `comparison.json`, `analysis.json`, `history.json`, `feedback.json`, `trigger-queries.json`).

## Table of Contents
1. [evals.json](#evalsjson)
2. [eval_metadata.json](#eval_metadatajson)
3. [timing.json](#timingjson)
4. [metrics.json](#metricsjson)
5. [grading.json](#gradingjson)
6. [benchmark.json](#benchmarkjson)
7. [comparison.json](#comparisonjson)
8. [analysis.json](#analysisjson)
9. [history.json](#historyjson)
10. [feedback.json](#feedbackjson)
11. [trigger-queries.json](#trigger-queriesjson)

---

## evals.json

Defines test cases for a skill. Located at `evals/evals.json` within the skill directory.

```json
{
  "skill_name": "example-skill",
  "evals": [
    {
      "id": 1,
      "prompt": "User's example prompt",
      "expected_output": "Description of expected result",
      "files": ["evals/files/sample1.pdf"],
      "expectations": [
        "The output includes X",
        "The skill used script Y"
      ]
    }
  ]
}
```

**Fields:**
- `skill_name`: Name matching the skill's frontmatter
- `evals[].id`: Unique integer identifier
- `evals[].prompt`: The task to execute
- `evals[].expected_output`: Human-readable description of success
- `evals[].files`: Optional list of input file paths (relative to skill root)
- `evals[].expectations`: List of verifiable assertion statements

---

## eval_metadata.json

Per-test-case metadata. Located at `<workspace>/iteration-<N>/eval-<ID>/eval_metadata.json`.

```json
{
  "eval_id": 0,
  "eval_name": "descriptive-name-here",
  "prompt": "The user's task prompt",
  "assertions": [
    "Output is a valid PDF",
    "All form fields are populated"
  ]
}
```

Give each eval a descriptive name based on what it's testing — not just "eval-0". Use this name for the directory too.

---

## timing.json

Wall clock timing for a run. Located at `<run-dir>/timing.json`.

**How to capture:** Record wall-clock `total_duration_seconds` from run start/end timestamps whenever available. If the host runtime exposes token or millisecond telemetry (`total_tokens`, `duration_ms`), save them immediately when each run finishes; if the host does not expose token metrics, omit `total_tokens` (or record `0`) and note `"tokens unavailable in this host runtime"` in benchmark notes.

```json
{
  "total_tokens": 84852,
  "duration_ms": 23332,
  "total_duration_seconds": 23.3,
  "executor_start": "2026-01-15T10:30:00Z",
  "executor_end": "2026-01-15T10:32:45Z",
  "executor_duration_seconds": 165.0,
  "grader_start": "2026-01-15T10:32:46Z",
  "grader_end": "2026-01-15T10:33:12Z",
  "grader_duration_seconds": 26.0
}
```

---

## metrics.json

Execution metrics recorded for a single run. Located at `<run-dir>/outputs/metrics.json`.

```json
{
  "tool_calls": {
    "Read": 5,
    "Write": 2,
    "Bash": 8,
    "Edit": 1,
    "Glob": 2,
    "Grep": 0
  },
  "total_tool_calls": 18,
  "total_steps": 6,
  "files_created": ["filled_form.pdf", "field_values.json"],
  "errors_encountered": 0,
  "output_chars": 12450,
  "transcript_chars": 3200
}
```

**Fields:**
- `tool_calls`: Count per tool type
- `total_tool_calls`: Sum of all tool calls
- `total_steps`: Number of major execution steps
- `files_created`: List of output files created
- `errors_encountered`: Number of errors during execution
- `output_chars`: Total character count of output files
- `transcript_chars`: Character count of execution transcript

---

## grading.json

Output from the grader agent. Located at `<run-dir>/grading.json`.

**Critical:** The `expectations` array must use the fields `text`, `passed`, and `evidence` — the viewer depends on these exact field names. Do not use `name`/`met`/`details` or other variants.

```json
{
  "expectations": [
    {
      "text": "The output includes the name 'John Smith'",
      "passed": true,
      "evidence": "Found in transcript Step 3: 'Extracted names: John Smith, Sarah Johnson'"
    },
    {
      "text": "The spreadsheet has a SUM formula in cell B10",
      "passed": false,
      "evidence": "No spreadsheet was created. The output was a text file."
    }
  ],
  "summary": {
    "passed": 2,
    "failed": 1,
    "total": 3,
    "pass_rate": 0.67
  },
  "execution_metrics": {
    "tool_calls": { "Read": 5, "Write": 2, "Bash": 8 },
    "total_tool_calls": 15,
    "total_steps": 6,
    "errors_encountered": 0,
    "output_chars": 12450,
    "transcript_chars": 3200
  },
  "timing": {
    "executor_duration_seconds": 165.0,
    "grader_duration_seconds": 26.0,
    "total_duration_seconds": 191.0
  },
  "claims": [
    {
      "claim": "The form has 12 fillable fields",
      "type": "factual",
      "verified": true,
      "evidence": "Counted 12 fields in field_info.json"
    }
  ],
  "user_notes_summary": {
    "uncertainties": ["Used 2023 data, may be stale"],
    "needs_review": [],
    "workarounds": ["Fell back to text overlay for non-fillable fields"]
  },
  "eval_feedback": {
    "suggestions": [
      {
        "assertion": "The output includes the name 'John Smith'",
        "reason": "A hallucinated document that mentions the name would also pass"
      }
    ],
    "overall": "Assertions check presence but not correctness."
  }
}
```

**Fields:**
- `expectations[]`: Graded assertions with evidence
- `summary`: Aggregate pass/fail counts
- `execution_metrics`: Tool usage and output size (from executor's metrics.json)
- `timing`: Wall clock timing (from timing.json)
- `claims`: Extracted and verified claims from the output
- `user_notes_summary`: Issues flagged by the executor
- `eval_feedback`: Optional improvement suggestions for the evals themselves

---

## benchmark.json

Aggregated benchmark results. Located at `<workspace>/iteration-<N>/benchmark.json`.

**Important:** The viewer reads these field names exactly. Using `config` instead of `configuration`, or putting `pass_rate` at the top level instead of nested under `result`, will cause the viewer to show empty/zero values.

```json
{
  "metadata": {
    "skill_name": "pdf",
    "skill_path": "/path/to/pdf",
    "executor_model": "model-id-used-by-host",
    "timestamp": "2026-01-15T10:30:00Z",
    "evals_run": [1, 2, 3],
    "runs_per_configuration": 3
  },
  "runs": [
    {
      "eval_id": 1,
      "eval_name": "Ocean",
      "configuration": "with_skill",
      "run_number": 1,
      "result": {
        "pass_rate": 0.85,
        "passed": 6,
        "failed": 1,
        "total": 7,
        "time_seconds": 42.5,
        "tokens": 3800,
        "tool_calls": 18,
        "errors": 0
      },
      "expectations": [
        {"text": "...", "passed": true, "evidence": "..."}
      ]
    }
  ],
  "run_summary": {
    "with_skill": {
      "pass_rate": {"mean": 0.85, "stddev": 0.05},
      "time_seconds": {"mean": 45.0, "stddev": 12.0},
      "tokens": {"mean": 3800, "stddev": 400}
    },
    "without_skill": {
      "pass_rate": {"mean": 0.35, "stddev": 0.08},
      "time_seconds": {"mean": 32.0, "stddev": 8.0},
      "tokens": {"mean": 2100, "stddev": 300}
    },
    "delta": {
      "pass_rate": "+0.50",
      "time_seconds": "+13.0",
      "tokens": "+1700"
    }
  },
  "notes": [
    "Assertion 'Output is a PDF' passes 100% in both configurations - non-discriminating",
    "Skill adds 13s average execution time but improves pass rate by 50%"
  ]
}
```

**Fields:**
- `metadata`: Benchmark run context
- `runs[]`: Individual run results — `configuration` is typically `"with_skill"` vs `"without_skill"` (new skill) or `"old_skill"` (existing skill improvement). `aggregate_benchmark.py` always orders `with_skill`/`new_skill` before the baseline so `delta = primary - baseline`.
- `run_summary`: Statistical aggregates with `mean` and `stddev` per configuration
- `notes`: Freeform analyst observations

---

## comparison.json

Output from blind comparator. Located at `<grading-dir>/comparison.json`.

```json
{
  "winner": "A",
  "reasoning": "Output A provides complete solution with proper formatting. Output B is missing the date field.",
  "rubric": {
    "A": {
      "content": {"correctness": 5, "completeness": 5, "accuracy": 4},
      "structure": {"organization": 4, "formatting": 5, "usability": 4},
      "content_score": 4.7,
      "structure_score": 4.3,
      "overall_score": 9.0
    },
    "B": {
      "content": {"correctness": 3, "completeness": 2, "accuracy": 3},
      "structure": {"organization": 3, "formatting": 2, "usability": 3},
      "content_score": 2.7,
      "structure_score": 2.7,
      "overall_score": 5.4
    }
  },
  "output_quality": {
    "A": {"score": 9, "strengths": ["..."], "weaknesses": ["..."]},
    "B": {"score": 5, "strengths": ["..."], "weaknesses": ["..."]}
  }
}
```

---

## analysis.json

Output from post-hoc analyzer. Located at `<grading-dir>/analysis.json`.

```json
{
  "comparison_summary": {
    "winner": "A",
    "winner_skill": "path/to/winner/skill",
    "loser_skill": "path/to/loser/skill",
    "comparator_reasoning": "Brief summary"
  },
  "winner_strengths": ["Clear step-by-step instructions", "Validation script"],
  "loser_weaknesses": ["Vague instructions", "No validation"],
  "instruction_following": {
    "winner": {"score": 9, "issues": ["Minor: skipped optional step"]},
    "loser": {"score": 6, "issues": ["Did not use formatting template"]}
  },
  "improvement_suggestions": [
    {
      "priority": "high",
      "category": "instructions",
      "suggestion": "Replace vague instruction with explicit steps",
      "expected_impact": "Would eliminate ambiguity"
    }
  ],
  "transcript_insights": {
    "winner_execution_pattern": "Read skill -> Followed 5 steps -> Validated -> Output",
    "loser_execution_pattern": "Read skill -> Unclear -> Tried 3 methods -> Errors"
  }
}
```

**Suggestion categories:** `instructions`, `tools`, `examples`, `error_handling`, `structure`, `references`

**Priority levels:** `high` (would change the outcome), `medium` (quality improvement), `low` (marginal)

---

## history.json

Tracks version progression across improvement iterations. Located at `<workspace>/history.json`.

```json
{
  "started_at": "2026-01-15T10:30:00Z",
  "skill_name": "pdf",
  "current_best": "v2",
  "iterations": [
    {
      "version": "v0",
      "parent": null,
      "expectation_pass_rate": 0.65,
      "grading_result": "baseline",
      "is_current_best": false
    },
    {
      "version": "v1",
      "parent": "v0",
      "expectation_pass_rate": 0.75,
      "grading_result": "won",
      "is_current_best": false
    },
    {
      "version": "v2",
      "parent": "v1",
      "expectation_pass_rate": 0.85,
      "grading_result": "won",
      "is_current_best": true
    }
  ]
}
```

**Fields:**
- `started_at`: ISO timestamp when improvement began
- `skill_name`: Name of the skill under test
- `current_best`: Version identifier of the highest-performing iteration
- `iterations[].version`: Version identifier (`v0`, `v1`, ...)
- `iterations[].parent`: Parent version this iteration derived from
- `iterations[].expectation_pass_rate`: Pass rate from grading
- `iterations[].grading_result`: `"baseline"`, `"won"`, `"lost"`, or `"tie"`
- `iterations[].is_current_best`: Whether this version is the current best

---

## feedback.json

User feedback from the viewer. Located at `<workspace>/iteration-<N>/feedback.json`.

```json
{
  "reviews": [
    {"run_id": "error-recovery-flow/with_skill", "feedback": "missing axis labels", "timestamp": "..."},
    {"run_id": "multi-file-refactor/with_skill", "feedback": "", "timestamp": "..."}
  ],
  "status": "complete"
}
```

Empty feedback means the user was satisfied with that test case.

**`run_id` format.** `build_review.py` writes `<case-directory>/<configuration>`, for example `error-recovery-flow/with_skill`. Match that when reading feedback back, or write the same shape if feedback arrives from elsewhere.

---

## trigger-queries.json

Input for the trigger measurement mode. A flat array, saved next to the workspace rather than inside the skill.

```json
[
  {"query": "my boss sent Q4 sales final v2.xlsx and wants margin in column E", "should_trigger": true},
  {"query": "convert this docx to markdown so I can diff it", "should_trigger": false}
]
```

**Fields:**
- `query`: a request a real user would type — paths, column names, casual phrasing, typos included
- `should_trigger`: whether the description should make the agent consult this skill

**Composition:** 8-10 positives, 8-10 negatives, and the negatives must be near-misses — requests that share the skill's keywords but need a different job. Obviously unrelated negatives produce a meaningless perfect score.
