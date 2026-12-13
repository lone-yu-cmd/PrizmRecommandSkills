---
name: "skill-auditor"
description: "Evaluate a skill's real behavioral effectiveness through controlled runs, blind version comparisons, pass-rate/token/latency benchmarks, and trigger-accuracy measurements. Use whenever someone asks whether a skill actually works, wants to run evals, benchmark performance, compare old and new skill versions, measure trigger reliability, or says 「测一下这个 skill」「跑个 eval」「对比两个版本」「为什么不触发」, even without saying 'audit'. Do not use for static design-intent, premise, or structural audits without running the skill (use skill-reviewer), or editing, restructuring, or adding content to a skill (use skill-optimizer)."
---

# Skill Auditor

Answer one question with evidence: does this skill work better than not having it?

Everything here is behavioral. A skill can be beautifully written and still produce worse output than a bare model; the only way to know is to run both and compare. That makes the baseline non-negotiable — a run with no baseline measures how hard the task is, not how good the skill is.

### Invocation

The user names a skill path and says what they want. Modes in plain words:

- default — design tests, run with and without, grade, benchmark, review, iterate
- "compare these two versions" — blind A/B comparison
- "just measure triggering" — description trigger measurement
- "grade what we already ran" — grade existing outputs, no new runs

Bundled scripts are referenced from this skill's own `scripts/` directory. Resolve them relative to this skill, not to the user's project — a run from the wrong cwd is the most common way this workflow breaks.

---

## Phase 1 — Design the tests

Read the target's SKILL.md and every bundled file. You need to know what good output looks like before writing a prompt that produces it.

Write 2-3 prompts a real user would type. Concrete beats abstract: file paths, column names, backstory, the messy phrasing people actually use. "Add profit margin to column E of the Q4 xlsx my boss sent" tests something; "process data" tests nothing.

Two constraints that decide whether the results mean anything:

- **Substantive.** A one-step request may not trigger any skill, so it measures nothing about this one. Complex, multi-step, specialized requests are what actually load a skill.
- **Diverse.** Different phrasings of the same intent, one edge case, one case where the user never names the skill. Three variations of the same prompt produce one data point three times.

Show the prompts to the user before running. Bad prompts cost a full iteration to discover. Purely subjective skills (prose voice, visual taste) can skip quantitative assertions in Phase 2 and rely on human review of the outputs on the review page.

Save to `evals/evals.json` in the skill directory — prompts and expected output first, assertions come in Phase 2 while the runs are in flight.

```json
{
  "skill_name": "example-skill",
  "evals": [
    {
      "id": 1,
      "prompt": "User's task prompt",
      "expected_output": "What a good result looks like",
      "files": []
    }
  ]
}
```

Full schema: `references/eval-schemas.md`.

---

## Phase 2 — Run, grade, benchmark

One continuous sequence. Stopping halfway leaves a folder of transcripts and no answer.

### Workspace

`<skill-name>-workspace/iteration-<N>/`, as a sibling of the skill directory. Each test case gets its own directory with a descriptive name, not `eval-0`:

```text
skill-name-workspace/iteration-1/
├── error-recovery-flow/
│   ├── with_skill/outputs/
│   └── without_skill/outputs/
└── multi-file-refactor/
    ├── with_skill/outputs/
    └── without_skill/outputs/
```

### Step 1 — Launch every run in one turn

For each test case, two subagents at once — with the skill, and the baseline. Launching them together keeps the environment comparable and finishes them together; running the skill cases first and baselines an hour later produces a comparison of two different machines.

```text
Execute this task:
- Skill path: <path-to-skill>
- Task: <eval prompt>
- Input files: <eval files, or "none">
- Save outputs to: <workspace>/iteration-<N>/<case>/with_skill/outputs/
- Outputs to save: <what the user cares about — the file, the table, the report>
```

The baseline depends on what is being tested:

- **New skill** — no skill at all, saved to `without_skill/outputs/`. This answers "is the skill better than nothing".
- **Improvement to an existing skill** — snapshot the pre-change version with `cp -r` before editing anything, run the baseline from the snapshot, save to `old_skill/outputs/`. This answers "did the edit help", which is usually the real question.

Write `eval_metadata.json` per case, assertions empty for now:

```json
{
  "eval_id": 0,
  "eval_name": "descriptive-name",
  "prompt": "The task prompt",
  "assertions": []
}
```

### Step 2 — Write assertions while the runs execute

Idle time is free, and assertions written before seeing the outputs are harder to fudge toward whatever the skill happened to produce.

Good assertions are objectively checkable, named so a stranger understands them at a glance in the report ("chart has axis labels", not "output is good"), and **discriminating** — they fail when the skill is absent and pass when it works. An assertion that passes in both configurations carried no information and should be dropped, which is worth noticing here rather than after the benchmark.

Subjective quality — tone, design taste, whether the prose lands — is not assertion material. Grade it by reading the outputs.

Write the assertions into `eval_metadata.json` and `evals/evals.json`, and tell the user what they will see.

### Step 3 — Capture timing as each run lands

The completion notification carries `total_tokens` and `duration_ms`, and nothing else records them. Write `timing.json` immediately, per run; batching at the end loses the data.

```json
{
  "total_tokens": 84852,
  "duration_ms": 23332,
  "total_duration_seconds": 23.3
}
```

### Step 4 — Grade

Read `agents/grader.md`, then grade each run, writing `grading.json` beside its outputs. The `expectations` array must use the field names `text`, `passed`, `evidence` — the aggregation script and the review page both read those exact keys.

For anything checkable mechanically, write a script and run it instead of reading the output and judging. A script is faster, reproducible, and reusable next iteration; eyeballing 30 assertions is where grading quietly becomes unreliable.

### Step 5 — Aggregate

```bash
python <this-skill>/scripts/aggregate_benchmark.py <workspace>/iteration-<N> --skill-name <name>
```

Produces `benchmark.json` and `benchmark.md`: pass rate, time, and tokens per configuration, mean ± stddev, and the delta with_skill vs baseline. If you build the JSON by hand, follow `references/eval-schemas.md` — the review page depends on those field names. List every with-skill case before its baseline counterpart so the comparison reads straight.

### Step 6 — Analyst pass

Read the numbers as a skeptic before showing them:

- Assertions that pass in every configuration — non-discriminating, they inflate the pass rate without measuring anything
- Cases whose results swing wildly across runs — flaky, not a skill effect
- A pass-rate gain bought with a large token or time increase — a real trade-off, not a free win
- Any result that contradicts what the transcripts look like

`agents/analyzer.md` has the detail. Fold the observations into what you report; a bare table invites the user to over-read it.

### Step 7 — Build the review page

```bash
python <this-skill>/scripts/build_review.py <workspace>/iteration-<N> \
  --skill-name <name> \
  --benchmark <workspace>/iteration-<N>/benchmark.json \
  --previous-iteration <workspace>/iteration-<N-1> \
  -o <workspace>/iteration-<N>/review.html
```

Writes a single static HTML file with two tabs: `Outputs` (prompts, inline text/images/PDF/binary downloads, grades, previous-iteration outputs and feedback, and a feedback box) and `Benchmark` (summary stats, delta, per-eval breakdown, and analyst notes; `--benchmark` auto-detects `<iteration>/benchmark.json` when omitted). No server, no network, opens anywhere. The feedback box exports `feedback.json` when the user is done; save it into the iteration directory.

Get this in front of the human before you start revising on your own judgement. The person who knows the task will spot the wrong-shaped output in ten seconds, and every round you rewrite without their read is a round spent guessing.

### Step 8 — Read the feedback

```json
{
  "reviews": [
    {"run_id": "error-recovery-flow/with_skill", "feedback": "the table is missing a header row", "timestamp": "..."}
  ],
  "status": "complete"
}
```

Empty feedback means that case looked fine. Weight the specific complaints — a complaint names something the metrics could not see, which is exactly why the human pass exists.

---

## Phase 3 — Iterate

Before editing the skill, apply five improvement principles:

- **Generalize from feedback** — fix underlying principles rather than adding narrow single-case patches that overfit the 2–3 test prompts.
- **Read transcripts, not just outputs** — cut instructions that cause wasted tool loops or unproductive detours.
- **Explain why** — replace rigid all-caps `MUST`/`NEVER` rules with rationale so the model generalizes cleanly.
- **Promote repeated helpers** — when multiple test runs independently write similar helper code, bundle it once in `scripts/` and point the skill to it.
- **Rewrite from current truth, not prior drafts** — skills load from their full current text every run with no legacy callers; when dropping a premise, source, tool, or term, rewrite affected passages cleanly using one consistent vocabulary across `SKILL.md`, `references/`, `description`, and verdict terms, delete removed sources instead of adding "do not open/call X" prohibitions, and omit edit-history prose from the skill text.

1. Apply the changes the feedback points at
2. Rerun everything into `iteration-<N+1>/`, baselines included
3. Build the review page with `--previous-iteration` and `--benchmark` so the user can compare
4. Wait for review, read feedback, repeat

Stop when the user is satisfied, when feedback comes back empty, or when two rounds move nothing. A loop that keeps producing edits with no measurable gain is overfitting to the visible cases — check whether the next change would hold on a prompt you have not written yet.

---

## Mode — Blind comparison

To compare two versions properly, hide the labels:

1. Run both versions on the same cases, into `A/` and `B/` directories, without recording which is which anywhere the comparator can read.
2. Spawn a comparator subagent (`agents/comparator.md`) that scores content and structure on output quality alone.
3. Once it commits to a winner, spawn an analyzer (`agents/analyzer.md`) to unblind and explain why: which instruction differences produced the difference in output.
4. Report the winner, the scores, the reasoning, and the concrete edits suggested for the loser.

Blinding matters most when the two versions are your own work, which is the usual case.

---

## Mode — Trigger measurement

Answers "would this skill fire on the requests I care about". Uses a live router CLI loop when `claude` is available, with an explicit simulated fallback otherwise.

1. **Write 20 queries.** 8–10 should trigger, 8–10 should not. Make negatives **near-misses** that share keywords with the skill yet belong to a neighboring tool ("Write a fibonacci function" against a PDF skill tests nothing). Include realistic file paths, column names, casual phrasing, and typos, saved as `trigger-queries.json`.
2. **Review queries with the user first.** Populate `assets/eval_review.html` (replacing `__EVAL_DATA_PLACEHOLDER__`, `__SKILL_NAME_PLACEHOLDER__`, `__SKILL_DESCRIPTION_PLACEHOLDER__`) to a temp file and open it — or present the table inline in headless environments — so the user can edit, toggle, and export `trigger-queries.json`.
3. **Run trigger evaluation (dual-path):**
   - **Live router path (preferred when `claude` CLI is available)**:
     ```bash
     python <this-skill>/scripts/run_trigger_eval.py \
       --eval-set <path-to-trigger-queries.json> \
       --skill-path <path-to-skill> \
       --holdout 0.4 --runs 3
     ```
     Uses a stratified 60/40 train/test split and real `claude -p` routing (3 runs per query, no `ANTHROPIC_API_KEY` required). Iterate up to 5 candidate descriptions using train failures (`--description "<candidate>"`), and pick the winner strictly by **held-out test score** to prevent overfitting.
   - **Simulated fallback (when `run_trigger_eval.py` exits with code 3 / no router CLI)**: split 60/40, evaluate each query 3 times from `description` alone without reading the `SKILL.md` body (the real router only sees `description`), propose one improved description, and explicitly mark the report as `Method: simulated (router CLI unavailable — directional estimate, not live router measurement)`.
4. **Report the method used, train and test rates (before and after), and the proposed description.** Wait for explicit confirmation before modifying frontmatter.

`references/eval-schemas.md` has the query file shape.

---

## Mode — Grade only

When outputs already exist from a previous run or manual testing: point at the workspace, grade against the assertions in each `eval_metadata.json`, write `grading.json`, aggregate, build the page. Same grading rules as Phase 2 Step 4 — script over eyeball wherever possible.

---

## Environment adaptations

Work with what is available rather than stopping:

- **No subagents** — run the cases yourself, one at a time, following the skill's own instructions. Less rigorous, since the author running their own skill has every bit of context, but it still catches the cases where the skill wastes half the run. Skip baselines; without independence they compare nothing.
- **No browser** — `build_review.py` already writes a static file; show its path or paste the summary inline. For trigger query review, present the 20 queries inline instead of opening `assets/eval_review.html`.
- **No `claude` CLI** — `run_trigger_eval.py` exits with code 3; automatically fall back to description-only simulated trigger evaluation and label the report as directional rather than live-measured.
- **No eval history** — start at iteration-1 with a baseline, and treat the first run as the reference point everything later is measured against.

---

## Failure modes

- Running without a baseline, then reporting a pass rate that measures task difficulty
- Assertions that pass either way, reported as coverage
- Grading by reading instead of by script, then trusting the number
- Prompts so simple the skill never loads, so the eval measures the bare model
- Choosing a description by train score
- Rewriting the skill from your own reading of the outputs before the human has looked
- Reporting a benchmark table with no note that two of the four assertions were non-discriminating

---

## Resources

- `scripts/aggregate_benchmark.py` — grading.json → benchmark.json/md with mean, stddev, delta
- `scripts/build_review.py` — iteration directory → static two-tab review page (Outputs + Benchmark) with feedback export
- `scripts/run_trigger_eval.py` — live router trigger evaluation with 60/40 split via `claude` CLI (exit code 3 signals fallback to simulated mode)
- `assets/eval_review.html` — interactive browser template for user review of trigger queries before running `Mode — Trigger measurement`
- `agents/grader.md` — evaluate assertions against outputs, and criticize weak assertions
- `agents/comparator.md` — blind A/B scoring
- `agents/analyzer.md` — why the winner won, and what to change in the loser
- `references/eval-schemas.md` — JSON shapes for evals, metrics, grading, benchmark, comparison, analysis, history, feedback, trigger queries
