# Behavioral Evaluation, Benchmarking & Trigger Measurement Playbook

Full protocol for `skill-optimizer` evaluation workflows: controlled baseline runs, grading, benchmarking, static HTML review, blind A/B comparisons, cross-agent trigger measurement, and grade-only scoring. Load this file whenever running formal behavioral verification after optimization (`Phase 2`), or when invoked directly in `eval-only`, `compare`, `trigger-eval`, or `grade-only` mode (`§Direct Evaluation Modes`).

## Table of Contents

1. [Designing Substantive Test Cases](#1-designing-substantive-test-cases)
2. [Baseline Eval, Grading & Benchmarking](#2-baseline-eval-grading--benchmarking)
3. [Review Page & Iterative Feedback Loop](#3-review-page--iterative-feedback-loop)
4. [Blind A/B Version Comparison](#4-blind-ab-version-comparison)
5. [Cross-Agent Trigger Measurement](#5-cross-agent-trigger-measurement)
6. [Grade-Only Mode](#6-grade-only-mode)
7. [Cross-Host Environment Adaptations](#7-cross-host-environment-adaptations)

---

## 1. Designing Substantive Test Cases

If the target skill lacks `evals/evals.json` (or existing cases do not cover the changed behavior), read the target's `SKILL.md` and bundled resources first, then draft 2–3 concrete user prompts with realistic paths, constraints, and phrasing.

Two rules separate meaningful evals from noise:
- **Substantive**: simple one-step tasks rarely load a skill and test only the bare model. Use multi-step, domain-specific tasks where the skill changes behavior.
- **Diverse**: vary user phrasing, include an edge case, and include an implicit prompt that never names the skill.

Show drafted prompts to the user before launching runs, then save them to `evals/evals.json` (full schema in `references/eval-schemas.md`). Purely subjective skills (voice, visual taste) may skip quantitative assertions and rely on human review of saved outputs.

---

## 2. Baseline Eval, Grading & Benchmarking

A pass rate without a baseline measures task difficulty, not skill value. Use an isolated sibling workspace outside the target skill directory:

```text
<skill-name>-workspace/iteration-<N>/
├── <descriptive-case-name>/
│   ├── eval_metadata.json
│   ├── with_skill/outputs/
│   └── without_skill/outputs/   # or old_skill/outputs/ for pre-edit comparison
```

1. **Launch paired runs together**: spawn with-skill and baseline subagents in the same turn so both run under comparable environment conditions.
   - New skill baseline: no skill (`without_skill/outputs/`).
   - Edited skill baseline: pre-edit snapshot captured before Phase 2 writes (`old_skill/outputs/`).
   - Save `eval_metadata.json` per case (`eval_id`, `eval_name`, `prompt`, `assertions`).
2. **Write discriminating assertions while runs are in flight**: each assertion must be objectively checkable, clearly named, and expected to pass with the skill while failing without it. Drop assertions that pass identically in both configurations. Write assertions into `eval_metadata.json` and `evals/evals.json`.
3. **Record host-neutral timing**: write `timing.json` beside each run as it completes. Record wall-clock `total_duration_seconds` (from start/end timestamps or host timer), plus `total_tokens` and `duration_ms` whenever the host runtime exposes them. If the host runtime does not report token counts, omit `total_tokens` (or leave `0`) and note `"tokens unavailable in this host runtime"` in benchmark notes instead of fabricating numbers.
4. **Grade with `agents/grader.md`**: read `agents/grader.md`, prefer deterministic scripts over manual eyeballing whenever assertions are mechanically checkable, and write `grading.json` with exact `expectations` keys (`text`, `passed`, `evidence`).
5. **Aggregate statistics**:
   ```bash
   python3 -B <this-skill>/scripts/aggregate_benchmark.py <workspace>/iteration-<N> --skill-name <name>
   ```
   Produces `benchmark.json` and `benchmark.md` with per-configuration `mean ± stddev` and primary-vs-baseline delta.
6. **Analyst pass with `agents/analyzer.md`**: inspect numbers skeptically before presenting them — flag non-discriminating assertions (100% pass in both configs), high-variance flaky cases, large latency/token regressions, and metric-vs-transcript contradictions.

---

## 3. Review Page & Iterative Feedback Loop

Build a self-contained static HTML review page (no server or network required):

```bash
python3 -B <this-skill>/scripts/build_review.py <workspace>/iteration-<N> \
  --skill-name <name> \
  --benchmark <workspace>/iteration-<N>/benchmark.json \
  --previous-iteration <workspace>/iteration-<N-1> \
  -o <workspace>/iteration-<N>/review.html
```

Present the review page path (or paste an inline Markdown summary in headless/terminal workflows) before making further edits. When the user exports `feedback.json` (or replies with feedback in conversation), feed those concrete complaints back into Phase 1–2 using clean-slate, anti-overfitting rewrites, rerun into `iteration-<N+1>/`, and stop once the user is satisfied, feedback is empty, or two rounds yield no measurable gain.

---

## 4. Blind A/B Version Comparison

Use blind scoring whenever comparing two versions of a skill (especially before/after your own edits):

1. Run both versions on identical cases into anonymous `A/` and `B/` directories without recording which version is which anywhere readable by the comparator.
2. Spawn a comparator subagent using `agents/comparator.md` to score content and structure solely from outputs and commit to a winner.
3. Unblind with `agents/analyzer.md` to identify which instruction differences drove the quality delta and which concrete edits would improve the loser.
4. Report the winner, scores, reasoning, and proposed edits (wait for user confirmation before editing unless pre-authorized).

---

## 5. Cross-Agent Trigger Measurement

Measure whether a skill's `description` actually triggers on realistic requests without overfitting to training queries:

1. **Draft 20 trigger queries** (`trigger-queries.json`): 8–10 should-trigger (including casual phrasing and implicit prompts that never name the skill) and 8–10 **near-miss negatives** sharing keywords with the skill while belonging to neighboring tasks.
2. **Confirm queries with the user**: populate `assets/eval_review.html` (replacing `__EVAL_DATA_PLACEHOLDER__`, `__SKILL_NAME_PLACEHOLDER__`, `__SKILL_DESCRIPTION_PLACEHOLDER__`) into a temp file for browser editing, or present the 20-query table inline in terminal/headless environments.
3. **Run stratified evaluation (60/40 train/test split)**:
   - **Host-agnostic custom router adapter** (works with any Agent CLI or local router wrapper — Codex, Gemini CLI, Cursor, LiteLLM, etc.):
     ```bash
     python3 -B <this-skill>/scripts/run_trigger_eval.py \
       --eval-set <path-to-trigger-queries.json> \
       --skill-path <path-to-skill> \
       --adapter custom --router-cmd "<your-router-wrapper>" \
       --holdout 0.4 --runs 3
     ```
     The script passes `SKILL_NAME`, `SKILL_DESCRIPTION`, `SKILL_PATH`, `TRIGGER_QUERY` (and optional `SKILL_ROUTER_MODEL`) via environment variables without shell expansion and parses `{"triggered": true|false}` from stdout.
   - **Auto / built-in CLI adapter** (automatically uses `--router-cmd` if supplied, or `claude` CLI when on PATH):
     ```bash
     python3 -B <this-skill>/scripts/run_trigger_eval.py \
       --eval-set <path-to-trigger-queries.json> \
       --skill-path <path-to-skill> \
       --holdout 0.4 --runs 3
     ```
     Iterate candidate descriptions (`--description "<candidate>"`) from train failures only, and select the winner strictly by **held-out test score**.
   - **Simulated fallback (exit code 3 — no live router command available)**: split 60/40 deterministically, evaluate each query 3 times from `description` alone without reading the `SKILL.md` body, propose one improved candidate, and explicitly label the report `Method: simulated (router CLI unavailable — directional estimate, not live router measurement)`.
4. **Confirm before writing**: report the method used, train/test pass rates (before and after), and `current vs proposed` `description`; wait for explicit approval before editing frontmatter.

---

## 6. Grade-Only Mode

When outputs already exist from prior runs or manual tests: point at the workspace directory, grade against assertions in each `eval_metadata.json` via `agents/grader.md` (preferring deterministic scripts), run `scripts/aggregate_benchmark.py`, and optionally build the review page via `scripts/build_review.py`.

---

## 7. Cross-Host Environment Adaptations

Adapt gracefully without locking to one host ecosystem:

- **No subagents**: run cases serially in isolated temporary workspaces, skip baseline claims of independence (state serial limitation explicitly in the report), and still catch wasted loops or broken steps.
- **No token telemetry from host**: record wall-clock seconds only and mark token columns as unavailable in `benchmark.json` notes rather than failing or guessing.
- **No browser / headless terminal**: present the 20 trigger queries and benchmark/output summaries inline in Markdown while still saving `review.html` on disk if requested.
- **No live router CLI**: `run_trigger_eval.py` exits with code 3; either supply `--router-cmd` for your host's CLI or fall back to description-only simulated trigger evaluation with an explicit directional-estimate label.
