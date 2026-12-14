---
name: "skill-optimizer"
description: "Optimize, expand, refactor, and behaviorally evaluate an existing skill in one closed loop—diagnosing failures or bloat, adding sections/references/agents/scripts/assets/examples, splitting for progressive disclosure, rewriting unclear or overfitted rules, fixing broken resources, tuning descriptions, and verifying real outcomes via baseline evals, benchmarks, blind A/B comparisons, review pages, and cross-agent trigger measurement. Use whenever someone asks to optimize, debug, expand, trim, split, fix triggering, test whether a skill works, run evals, benchmark pass-rate/latency, compare two skill versions, or says 「优化/重构/精简/拆分这个 skill」「测一下这个 skill」「跑个 eval」「对比两个版本」「触发不准」「加个章节/脚本」, even without saying 'optimizer'. Do not use to create a brand-new skill from scratch or perform a read-only static spec audit with no edits or live runs (use skill-reviewer)."
---

# Skill Optimizer

Improve and empirically verify one existing skill in a single self-contained loop — moving smoothly from failure diagnosis and clean-slate edits (`add`, `extract`, `rewrite`, `delete`, `fix`) into controlled baseline evals, blind version comparisons, and cross-agent trigger measurement without external skill dependencies or unrequested edits.

Bundled scripts live under this skill's own `scripts/` directory. Resolve `<this-skill>` to this skill's directory, never the target project, and run Python with `-B` so no `__pycache__` artifacts are written.

## Invocation & Authorized Scope

The user names a skill directory (or its `SKILL.md`) and describes what failed, what to change, or what to test. Map natural-language constraints to an authorized scope before proposing edits or running evals (scopes can combine, e.g., `description-only + fix`):

- **Optimization scopes**:
  - `"just diagnose it, don't change anything"` → `diagnose-only` (Phase 1 only, then stop)
  - `"don't modify existing text"` / `"only add X"` → `add-only` (lock to `add` actions and enforce `insert-only` check)
  - `"refactor/trim without adding new features"` → `refactor-only` (`extract`, `rewrite`, `delete`, `fix`; no `add`)
  - `"only fix the description"` → `description-only` (Group 4 only)
  - `"split the body but leave my wording alone"` → `disclosure-only` (Group 2 only, no instruction rewrites)
  - Default optimization → `all actions` (combine `add`, `extract`, `rewrite`, `delete`, `fix` + Phase 3 verification)
  - Explicit pre-authorization (e.g., `"无需二次确认，直接执行并验证"`): output the Phase 1 change list and line-budget math for traceability, then proceed through Phase 2 and Phase 3 without pausing (still never auto-modifying `description` unless explicitly authorized).
- **Direct evaluation scopes** (enter `§Phase 3 — Verify & Evaluate` directly; load `references/eval-playbook.md` and `references/eval-schemas.md`, then loop back into Phase 1–2 only if eval feedback warrants edits):
  - `"test if this skill works"` / `"run evals & benchmark"` → `eval-only` (design/run baseline evals, grade, aggregate, review)
  - `"compare these two versions"` → `compare` (blind A/B comparison with `agents/comparator.md` and `agents/analyzer.md`)
  - `"just measure triggering"` / `"为什么不触发"` → `trigger-eval` (20-query stratified trigger measurement)
  - `"grade what we already ran"` → `grade-only` (grade existing outputs, aggregate benchmark, build review page)

**Examples:**
```text
/skill-optimizer skills/my-skill "这次跑出来跳过了校验还绕了远路，帮我修一下"
/skill-optimizer skills/data-validator "别动现有的东西，只加一个 agents/schema-checker.md"
/skill-optimizer skills/my-skill "跑个 eval 对照基线测一下有没有变好"
/skill-optimizer skills/my-skill "只测触发准确率，看看为什么不触发"
```

Record the authorized scope first; everything outside it is out of scope for the run.

---

## Phase 1 — Diagnose & Change List

*(Skip directly to `§Phase 3 — Verify & Evaluate` when authorized scope is `eval-only`, `compare`, `trigger-eval`, or `grade-only`.)*

Read the target's `SKILL.md` fully, plus every file under `references/`, `agents/`, `scripts/`, and `assets/` if present. Always load `references/rewrite-playbook.md`; load `references/structure-patterns.md` when adding or extracting files outside `SKILL.md` or splitting domain variants; load `references/addition-checklist.md` when any `add` action is planned.

Diagnose on two tracks, prioritizing real execution evidence whenever available:

1. **Evidence-first diagnosis**: If the user reports a failure, shares bad outputs or transcripts, or the target has failing `evals/evals.json` cases, trace root causes first — skipped steps, misleading rules, token-wasting loops, or repeated ad-hoc helper code that belongs in `scripts/`. Bind each proposed edit to the observed failure and run an **anti-overfitting check** so one-off incident fixes generalize into reusable principles rather than brittle single-case patches or host-specific lock-in.
2. **Structure & expansion diagnosis**: For explicit additions, bloated bodies (>500 lines), broken resources, or triggering gaps, classify edits into five atomic actions: `add` (tag type: `section` / `reference` / `agent` / `script` / `asset` / `example`), `extract` (move to a bundled file), `rewrite` (same place, better text), `delete` (redundant or token-wasting), `fix` (objectively broken path, permission, frontmatter, TOC, or missing `__init__.py`).

```markdown
**Authorized scope:** <all actions | add-only | refactor-only | description-only | disclosure-only | diagnose-only>

| # | Action | Target / Type | Location | Summary & Rationale |
|---|--------|---------------|----------|---------------------|
| 1 | add | section | SKILL.md (after Output Format) | Add Fix Suggestions for error-level findings; requested by user |
| 2 | extract | reference | SKILL.md L345-411 → references/<topic>.md | 67 lines only needed on validation failure; move to on-demand loading |
| 3 | rewrite | instruction | SKILL.md L83 | Generalize hardcoded manifest rule to input-matching principle |
| 4 | delete | redundant text | SKILL.md L120-124 | Restates default behavior, adds no behavioral signal |
| 5 | fix | script health | scripts/check.sh | Missing execute bit (`chmod +x`) |
```

**Conflict, premise-removal & orphan handling:**
- If a requested `add` contradicts or invalidates an existing line, pair it with an explicit `rewrite` or `delete` explaining the causal link.
- When a premise, external source, tool, or term is dropped or replaced, plan clean-slate `rewrite`/`delete` items across every affected surface (`SKILL.md`, `references/`, `description`, and verdict/conclusion terms) rather than minimal-diff patches.
- When scope is locked to `add-only` or `disclosure-only`, stop before drafting, quote the conflicting line, and ask the author to either keep the lock and narrow the change or expand scope.
- List any orphan file under `references/`, `agents/`, `scripts/`, or `assets/` in the Phase 1 table (`delete` vs `wire a conditional pointer`) for resolution before Phase 2.

**New-content outlines** *(include only when the list contains `add` items)*: Outline what each addition covers and cite the reference standard justifying its placement and shape.

**Line budget math:** Show `current + estimated adds - estimated extracts/deletes = projected total / 500`. If projected total exceeds 500, include a split plan right here (routing pointer in `SKILL.md` + details in `references/`).

**Adaptive confirmation gate:** If the list is empty, report that the skill is sound and stop without inventing work. For **small, targeted edits** (1–2 files, no conflicting deletions, no new agents/scripts or cross-file splits), draft the changes and combine Phase 1 with the Phase 2 unified preview into **one single confirmation gate**. For **larger or higher-risk edits** (cross-file splits, new agents/scripts, rule conflicts, or multi-group refactors), stop after Phase 1 for plan approval before drafting, then confirm once more at the unified preview.

---

## Phase 2 — Apply

Draft all authorized groups in order, collecting Group 3 `before → after` pairs and Group 4 `current vs proposed` diffs into the single **Preview, then write** gate rather than pausing multiple times mid-Phase 2.

### Group 1 — Add new content (`add`)

1. Classify each addition (`section`, `reference`, `agent`, `script`, `asset`, or `example`) and place it at the right loading level per `references/rewrite-playbook.md` §2.
2. Follow `references/addition-checklist.md` (Pre-flight and Content standards) for the content type, and `references/structure-patterns.md` when creating files under `references/`, `agents/`, `scripts/`, or `assets/`.
3. Match the target skill's tone, heading levels, and Phase/Step numbering; verify new content neither duplicates nor contradicts existing instructions.

### Group 2 — Split by loading level (`extract`)

Decide per block whether the model needs it every run or only on one branch:
- Every run → keep in `SKILL.md` body
- One branch only (>15 procedural lines, or substantial per-domain variant) → `references/<topic>.md`
- Deterministic or repeatedly written helper logic across runs → `scripts/`, invoked from `SKILL.md`

Leave a conditional pointer naming *when* to load the file ("Read `references/<topic>.md` when a validation error occurs in Step 3", not "See references/ for details"). Merge into an existing reference file when the topic matches instead of proliferating thin files.

### Group 3 — Rewrite instructions (`rewrite`)

For each `rewrite` item:
1. Replace bare directives with directive + reason so the model can generalize. Reserve `MUST`/`ALWAYS`/`NEVER` for genuine safety or scope guardrails where deviation causes real damage.
2. Generalize hardcoded specifics, single-host assumptions, and one-off incident patches into reusable principles; use imperative form.
3. Delete guidance that changes nothing or wastes tokens without improving output (default model behavior, repeated emphasis, negligible edge cases).
4. Resolve contradictions — keep the one reflecting author intent and drop the other, or ask when genuinely ambiguous.
5. Treat output format definitions as fixed specifications, not variable examples.
6. **Rewrite clean-slate when a premise changes** (patterns in `references/rewrite-playbook.md` §3): never preserve compatibility with a prior draft — use one terminology set across `SKILL.md`, `references/`, and `description`; delete revoked sources/tools outright instead of adding `"do not open/call X"` prohibitions and state any gap as current executable fact; keep edit-history rationale in the Preview gate rather than inside skill text.

Include `before → after` pairs in the Preview gate so the author can accept or reject each rewrite; author intent outranks style rules.

### Group 4 — Update or rewrite description (`rewrite` frontmatter)

Build `description` in four parts: what the skill does, when to use it (including body scenarios missing from metadata), natural user keywords, and near-miss negatives. Keep it slightly pushy to counter undertriggering without overselling onto unrelated tasks.

When an `add` introduces a new capability, mode, trigger scenario, or domain — or a `rewrite`/`delete` retires a premise, tool, or term mentioned in metadata — consult `references/rewrite-playbook.md` §4 and include a proposed description update in the Preview gate. Always show `current` vs `proposed` alongside **4–6 trigger boundary sanity queries** (2–3 realistic should-trigger + 2–3 tricky near-miss negatives) and wait for confirmation — never auto-modify `description`.

### Group 5 — Health fixes (`fix` / `delete`)

Resolve objectively broken items per `references/rewrite-playbook.md` §5: broken paths, invalid frontmatter, missing `+x` on `.sh`, missing `__init__.py` for Python module imports, reference >300 lines without TOC, orphan references (apply Phase 1 choice), unvalidated destructive commands, or obvious >30-line examples.

### Preview, then write

Before touching disk, display a unified preview grouped by file using `references/rewrite-playbook.md` §6. Wait for go-ahead (merged with Phase 1 for small targeted edits, or skipped when explicitly pre-authorized). Before writing, if the target skill has `evals/evals.json` OR core workflow logic or `description` will change, snapshot the unmodified target directory into an isolated temp workspace outside the skill directory so Phase 3 has a clean baseline (`old_skill`). Apply approved edits (setting `+x` on new `.sh` scripts) and summarize files changed, added, removed, line deltas, and whether `description` changed.

---

## Phase 3 — Verify & Evaluate

### Structure (always after Phase 2 edits)

Verify every item and report PASS or FAIL with concrete evidence:
- **Lossless completeness** (`extract`) — every active line moved out of the body exists in a bundled file (extractions only, not intentional premise removals)
- **Clean-slate consistency** (`rewrite`/`delete`) — single terminology set across `SKILL.md` and `references/`, zero revoked-source prohibitions, and zero edit-history prose inside skill text; `description` aligned or proposed in Group 4 without auto-editing
- **Pointer integrity** — every path named in the body exists; every bundled file is pointed to from the body with a loading condition (or consumed by a pointed script)
- **No new duplication** — added or extracted content does not duplicate body or other references
- **Standalone readability** — `SKILL.md` reads top-to-bottom as a complete workflow
- **Line budget & frontmatter** — `SKILL.md` under 500 lines, references >300 lines have a TOC, YAML frontmatter parses and `name` matches directory
- **Type-specific post-flight** (`add`) — check each addition against `references/addition-checklist.md` (including read-only AST check for Python scripts, never `py_compile`)
- **Scope adherence** — zero edits outside the approved change list (`insert-only` verified for `add-only`)
- **Generalizability & host portability** — edits did not hardcode single-case paths/assumptions, stack symptom patches, or introduce unannounced single-host dependencies into a general-purpose skill (deliberately vertical skills with explicit declared boundaries are respected)

### Behavior & Formal Evaluation (self-contained)

Structural checks prove files agree; only execution proves the skill works better than the baseline (`without_skill` for new skills, or the pre-edit `old_skill` snapshot after Phase 2). Load `references/eval-playbook.md` and `references/eval-schemas.md` whenever running multi-case benchmarks, blind comparisons, review pages, or trigger evaluation:

- **Post-edit verification**:
  - If `evals/evals.json` exists: run paired with-skill vs `old_skill` baseline runs in an isolated sibling workspace (`<skill-name>-workspace/iteration-<N>/`), grade with `agents/grader.md` (preferring deterministic scripts), aggregate with `python3 -B <this-skill>/scripts/aggregate_benchmark.py <workspace>/iteration-<N> --skill-name <name>`, review anomalies with `agents/analyzer.md`, and optionally build a static review page with `python3 -B <this-skill>/scripts/build_review.py <workspace>/iteration-<N> --skill-name <name> --benchmark <workspace>/iteration-<N>/benchmark.json --previous-iteration <workspace>/iteration-<N-1> -o <workspace>/iteration-<N>/review.html`.
  - If no `evals/evals.json` exists and core logic or `description` changed: propose **2 realistic smoke-test prompts** (plus **4–6 trigger boundary queries** if `description` changed) and offer a before/after baseline check. If skipped (or edits were mechanical health fixes), state **behavior unverified** directly in the verdict line.
- **Direct evaluation modes** (`eval-only`, `compare`, `trigger-eval`, `grade-only`):
  - `eval-only` / `grade-only`: follow `references/eval-playbook.md` §1–§3 and §6 (launch paired runs, grade via `agents/grader.md`, aggregate via `scripts/aggregate_benchmark.py`, analyze via `agents/analyzer.md`, render via `scripts/build_review.py`). Feed human feedback back into Phase 1–2 if another iteration is requested.
  - `compare`: run both versions into anonymous `A/` and `B/` directories, score blind via `agents/comparator.md`, then unblind via `agents/analyzer.md` (`references/eval-playbook.md` §4).
  - `trigger-eval`: confirm 20 positive + near-miss negative queries (`assets/eval_review.html` in browser or inline Markdown table), then run `python3 -B <this-skill>/scripts/run_trigger_eval.py --eval-set <queries.json> --skill-path <target> --holdout 0.4 --runs 3` (pass `--adapter custom --router-cmd "<cmd>"` for any host router CLI, or `--description "<candidate>"` when testing candidates; exit code 3 falls back to clearly labeled description-only simulation; see `references/eval-playbook.md` §5).

Verdict for optimization runs is strictly one of three:
- **PASS** — structure holds and behavior was re-checked against baseline (via evals, benchmarks, or smoke/trigger checks)
- **STRUCTURAL PASS, BEHAVIOR UNVERIFIED** — structure holds, behavioral checks were skipped or not run
- **NEEDS WORK** — list the specific failing items and offer to fix them

---

## Failure Modes

- Overfitting a one-off failure into a brittle, case-specific rule or single-host assumption instead of a reusable principle
- Preserving compatibility with a prior draft via minimal diffs, revoked-source prohibitions, or edit-history prose inside skill text
- Running behavioral evals without a baseline (`without_skill` or pre-edit `old_skill`), or keeping non-discriminating assertions that pass in both configs
- Selecting a candidate `description` by training score instead of held-out test score, or auto-modifying `description` without confirmation
- Silently editing conflicting lines under `add-only` / `disclosure-only` scope, or touching files outside the approved change list
- Reporting `PASS` from structural checks alone without running behavioral checks

---

## Resources

- `references/rewrite-playbook.md` — thresholds, line budget math, progressive disclosure, anti-overfitting, clean-slate rewrites, description construction, health fixes, preview format, verification checklist. Load in Phase 1 and keep open through Phase 3.
- `references/structure-patterns.md` — directory anatomy, reference/agent/script/asset templates, domain-variant pattern, naming conventions. Load in Phase 1 or Phase 2 when adding or extracting files outside `SKILL.md`.
- `references/addition-checklist.md` — pre-flight, content standards, and post-flight checklists per addition type. Load in Phase 2 and Phase 3 whenever the change list includes `add` items.
- `references/eval-playbook.md` — controlled baseline evals, grading, benchmarking, review page loop, blind A/B comparison, cross-agent trigger measurement, grade-only mode, and cross-host adaptations. Load in Phase 3 for formal evals or directly in `eval-only` / `compare` / `trigger-eval` / `grade-only` modes.
- `references/eval-schemas.md` — host-neutral JSON schemas (`evals.json`, `eval_metadata.json`, `timing.json`, `grading.json`, `benchmark.json`, `comparison.json`, `analysis.json`, `feedback.json`, `trigger-queries.json`). Load whenever reading or emitting eval JSON files.
- `agents/grader.md` — assertion grading and weak-assertion critique protocol. Load when grading eval runs in Phase 3 or `grade-only` mode.
- `agents/comparator.md` — blind A/B output scoring protocol. Load in `compare` mode.
- `agents/analyzer.md` — post-hoc unblinded comparison analysis and benchmark anomaly analysis. Load after `agents/comparator.md` or `scripts/aggregate_benchmark.py`.
- `assets/eval_review.html` — interactive browser template for reviewing trigger queries before running `trigger-eval`. Load in `trigger-eval` mode when browser review is preferred.
- `scripts/aggregate_benchmark.py` — aggregates `grading.json` runs into `benchmark.json` and `benchmark.md` (`mean ± stddev`, delta). Run in Phase 3 / `eval-only` / `grade-only`.
- `scripts/build_review.py` — builds a standalone two-tab static HTML review page (`Outputs` + `Benchmark`) with `feedback.json` export. Run after benchmark aggregation when human review is needed.
- `scripts/run_trigger_eval.py` — cross-agent stratified trigger evaluation supporting `--adapter custom --router-cmd` or built-in CLI adapter (exit code 3 signals simulated fallback). Run in `trigger-eval` mode.
