---
name: "skill-optimizer"
description: "Optimize, expand, refactor, and behaviorally evaluate an existing skill in one closed loop—diagnosing failures or bloat, adding sections/references/agents/scripts/assets/examples, splitting for progressive disclosure, rewriting unclear or overfitted rules, fixing broken resources, tuning descriptions, and verifying real outcomes via baseline evals, benchmarks, blind A/B comparisons, review pages, and cross-agent trigger measurement. Use whenever someone asks to optimize, debug, expand, trim, split, fix triggering, test whether a skill works, run evals, benchmark pass-rate/latency, compare two skill versions, or says 「优化/重构/精简/拆分这个 skill」「测一下这个 skill」「跑个 eval」「对比两个版本」「触发不准」「加个章节/脚本」, even without saying 'optimizer'. Do not use to create a brand-new skill from scratch or perform a read-only static spec audit with no edits or live runs."
---

# Skill Optimizer

Improve and empirically verify one existing skill in a single self-contained loop — moving directly from diagnosis and plan confirmation into clean-slate edits (`add`, `extract`, `rewrite`, `delete`, `fix`), structural verification, controlled baseline evals, blind version comparisons, and cross-agent trigger measurement without external skill dependencies or unrequested edits.

Bundled scripts live under this skill's own `scripts/` directory. Resolve `<this-skill>` to this skill's directory, never the target project, and run Python with `-B` so no `__pycache__` artifacts are written.

## Invocation & Authorized Scope

The user names a skill directory (or its `SKILL.md`) and describes what failed, what to change, or what to test. Map natural-language constraints to an authorized scope before proposing edits or running evals (scopes can combine, e.g., `description-only + fix`):

- **Optimization scopes**:
  - `"just diagnose it, don't change anything"` → `diagnose-only` (Phase 1 only, then stop)
  - `"don't modify existing text"` / `"only add X"` → `add-only` (lock to `add` actions and enforce `insert-only` check)
  - `"refactor/trim without adding new features"` → `refactor-only` (`extract`, `rewrite`, `delete`, `fix`; no `add`)
  - `"only fix the description"` → `description-only` (frontmatter `description` only)
  - `"split the body but leave my wording alone"` → `disclosure-only` (`extract` only, no instruction rewrites)
  - Default optimization → `all actions` (combine `add`, `extract`, `rewrite`, `delete`, `fix` + Phase 2 verification)
  - Explicit pre-authorization (e.g., `"无需确认，直接执行并验证"`): output the Phase 1 change list and line-budget math for traceability, then proceed straight into Phase 2 without pausing (still never auto-modifying `description` unless `description` edits are explicitly authorized).
- **Direct evaluation scopes** (enter `§Direct Evaluation Modes` directly; load `references/eval-playbook.md` and `references/eval-schemas.md`, then loop back into Phase 1–2 only if eval feedback warrants edits):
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

## Phase 1 — Diagnose & Confirm Plan

*(Skip directly to `§Direct Evaluation Modes` when authorized scope is `eval-only`, `compare`, `trigger-eval`, or `grade-only`.)*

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
- When scope is locked to `add-only` or `disclosure-only`, stop before planning overrides, quote the conflicting line, and ask the author to either keep the lock and narrow the change or expand scope.
- List any orphan file under `references/`, `agents/`, `scripts/`, or `assets/` in the Phase 1 table (`delete` vs `wire a conditional pointer`) for resolution before Phase 2.

**New-content outlines** *(include only when the list contains `add` items)*: Outline what each addition covers and cite the reference standard justifying its placement and shape.

**Proposed `description` update** *(include whenever an `add` introduces a new capability, mode, trigger scenario, or domain; a `rewrite`/`delete` retires a premise, tool, or term mentioned in metadata; or scope includes `description-only`)*: Consult `references/rewrite-playbook.md` §4 and present `current` vs `proposed` (4-part structure: What, When, Keywords, Near-miss negatives) alongside **4–6 trigger boundary sanity queries** (2–3 realistic should-trigger + 2–3 tricky near-miss negatives) directly inside Phase 1. Never auto-modify `description` without confirmation.

**Line budget math:** Show `current + estimated adds - estimated extracts/deletes = projected total / 500`. If projected total exceeds 500, include the split plan here (routing pointer in `SKILL.md` + details in `references/`).

**Single confirmation gate:** If the list is empty, report that the skill is sound and stop without inventing work. Otherwise pause **once** after Phase 1 for plan approval (covering the change list, orphan choices, and any proposed `description` update). Once confirmed — or immediately when explicitly pre-authorized — proceed directly to Phase 2 and apply edits on disk.

---

## Phase 2 — Apply & Verify

### Apply Approved Edits

1. **Snapshot baseline before writing**: If the target skill has `evals/evals.json` OR core workflow logic or `description` will change, snapshot the unmodified target directory into an isolated temp workspace outside the skill directory so behavioral checks have a clean baseline (`old_skill`).
2. **Write all approved edits directly to disk** following `references/rewrite-playbook.md` (§2–§5), `references/structure-patterns.md` (files outside `SKILL.md`), and `references/addition-checklist.md` (`add` items):
   - **`add`**: Place at the right loading level, satisfy type-specific pre-flight and content standards (setting `+x` on new `.sh` scripts), and match the target skill's tone, heading depth, and numbering without duplicating or contradicting existing rules.
   - **`extract`**: Keep every-run workflow control in `SKILL.md`; move branch-only blocks (>15 procedural lines or domain variants) to `references/<topic>.md` (merging matching topics instead of proliferating thin files) and deterministic or repeated helper logic to `scripts/`. Leave a conditional pointer stating *when* to load or invoke the file.
   - **`rewrite` / `delete`**: Replace bare directives with directive + reason (reserve `MUST`/`ALWAYS`/`NEVER` for genuine safety or scope guardrails), generalize hardcoded specifics and one-off patches into reusable principles in imperative form, cut redundant or token-wasting lines, resolve contradictions toward author intent, and mark fixed output formats explicitly. **Rewrite clean-slate when a premise changes** (`references/rewrite-playbook.md` §3): use one terminology set across `SKILL.md`, `references/`, and `description`; delete revoked sources/tools outright instead of adding `"do not open/call X"` prohibitions and state gaps as current executable fact; keep edit-history rationales out of skill text.
   - **`description` (frontmatter)**: Apply the `description` confirmed in Phase 1. If the run was pre-authorized without explicit authorization to edit `description` (or the user asked to propose first), leave frontmatter `description` untouched and include `current` vs `proposed` plus **4–6 trigger boundary sanity queries** in the Phase 2 report pending confirmation.
   - **`fix`**: Resolve objectively broken items per `references/rewrite-playbook.md` §5 (broken paths, invalid frontmatter, missing `+x` on `.sh`, missing `__init__.py` for Python module imports, reference >300 lines without TOC, Phase 1 orphan choices, unvalidated destructive commands, or obvious >30-line examples).
3. **Summarize disk changes**: Report files changed, added, and removed, line deltas, and whether `description` changed.

### Verify Structure

Verify every item and report `PASS` or `FAIL` with concrete evidence:
- **Lossless completeness** (`extract`) — every active line moved out of the body exists in a bundled file (extractions only, not intentional premise removals)
- **Clean-slate consistency** (`rewrite`/`delete`) — single terminology set across `SKILL.md` and `references/`, zero revoked-source prohibitions, and zero edit-history prose inside skill text; `description` aligned or proposed pending confirmation without auto-editing
- **Pointer integrity** — every path named in the body exists; every bundled file is pointed to from the body with a loading condition (or consumed by a pointed script)
- **No new duplication** — added or extracted content does not duplicate body or other references
- **Standalone readability** — `SKILL.md` reads top-to-bottom as a complete workflow
- **Line budget & frontmatter** — `SKILL.md` under 500 lines, references >300 lines have a TOC, YAML frontmatter parses and `name` matches directory
- **Type-specific post-flight** (`add`) — check each addition against `references/addition-checklist.md` (including read-only AST check for Python scripts, never `py_compile`)
- **Scope adherence** — zero edits outside the approved Phase 1 change list (`insert-only` verified for `add-only`)
- **Generalizability & host portability** — edits did not hardcode single-case paths/assumptions, stack symptom patches, or introduce unannounced single-host dependencies into a general-purpose skill (deliberately vertical skills with explicit declared boundaries are respected)

### Verify Behavior & Verdict

Structural checks prove files agree; only execution proves the skill works better than the pre-edit `old_skill` snapshot. Load `references/eval-playbook.md` and `references/eval-schemas.md` whenever running multi-case benchmarks, review pages, or formal evals:

- If `evals/evals.json` exists: run paired with-skill vs `old_skill` baseline runs in an isolated sibling workspace (`<skill-name>-workspace/iteration-<N>/`), grade with `agents/grader.md` (preferring deterministic scripts), aggregate with `python3 -B <this-skill>/scripts/aggregate_benchmark.py <workspace>/iteration-<N> --skill-name <name>`, review anomalies with `agents/analyzer.md`, and optionally build a static review page with `python3 -B <this-skill>/scripts/build_review.py <workspace>/iteration-<N> --skill-name <name> --benchmark <workspace>/iteration-<N>/benchmark.json --previous-iteration <workspace>/iteration-<N-1> -o <workspace>/iteration-<N>/review.html`.
- If no `evals/evals.json` exists and core logic or `description` changed: propose **2 realistic smoke-test prompts** (plus **4–6 trigger boundary queries** if `description` changed and not already shown in Phase 1) and offer a before/after baseline check. If skipped (or edits were mechanical health fixes), state **behavior unverified** directly in the verdict line.

Verdict for optimization runs is strictly one of three:
- **PASS** — structure holds and behavior was re-checked against baseline (via evals, benchmarks, or smoke/trigger checks)
- **STRUCTURAL PASS, BEHAVIOR UNVERIFIED** — structure holds, behavioral checks were skipped or not run
- **NEEDS WORK** — list the specific failing items and offer to fix them

---

## Direct Evaluation Modes

Use this section directly when authorized scope is `eval-only`, `compare`, `trigger-eval`, or `grade-only`. Load `references/eval-playbook.md` and `references/eval-schemas.md`, and loop back into Phase 1–2 only if evaluation feedback warrants edits:

- **`eval-only` / `grade-only`**: follow `references/eval-playbook.md` §1–§3 and §6 (launch paired `with_skill` vs `without_skill`/`old_skill` runs in an isolated sibling workspace, grade via `agents/grader.md`, aggregate via `scripts/aggregate_benchmark.py`, analyze via `agents/analyzer.md`, render via `scripts/build_review.py`).
- **`compare`**: run both versions into anonymous `A/` and `B/` directories, score blind via `agents/comparator.md`, then unblind via `agents/analyzer.md` (`references/eval-playbook.md` §4).
- **`trigger-eval`**: confirm 20 positive + near-miss negative queries (`assets/eval_review.html` in browser or inline Markdown table), then run `python3 -B <this-skill>/scripts/run_trigger_eval.py --eval-set <queries.json> --skill-path <target> --holdout 0.4 --runs 3` (pass `--adapter custom --router-cmd "<cmd>"` for any host router CLI, or `--description "<candidate>"` when testing candidates; exit code 3 falls back to clearly labeled description-only simulation; see `references/eval-playbook.md` §5).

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

- `references/rewrite-playbook.md` — thresholds, line budget math, progressive disclosure, anti-overfitting, clean-slate rewrites, description construction, health fixes, verification checklist. Load in Phase 1 and keep open through Phase 2.
- `references/structure-patterns.md` — directory anatomy, reference/agent/script/asset templates, domain-variant pattern, naming conventions. Load in Phase 1 or Phase 2 when adding or extracting files outside `SKILL.md`.
- `references/addition-checklist.md` — pre-flight, content standards, and post-flight checklists per addition type. Load in Phase 1 and Phase 2 whenever the change list includes `add` items.
- `references/eval-playbook.md` — controlled baseline evals, grading, benchmarking, review page loop, blind A/B comparison, cross-agent trigger measurement, grade-only mode, and cross-host adaptations. Load in Phase 2 for formal evals or directly in `§Direct Evaluation Modes`.
- `references/eval-schemas.md` — host-neutral JSON schemas (`evals.json`, `eval_metadata.json`, `timing.json`, `grading.json`, `benchmark.json`, `comparison.json`, `analysis.json`, `feedback.json`, `trigger-queries.json`). Load whenever reading or emitting eval JSON files.
- `agents/grader.md` — assertion grading and weak-assertion critique protocol. Load when grading eval runs in Phase 2 or `§Direct Evaluation Modes`.
- `agents/comparator.md` — blind A/B output scoring protocol. Load in `compare` mode (`§Direct Evaluation Modes`).
- `agents/analyzer.md` — post-hoc unblinded comparison analysis and benchmark anomaly analysis. Load after `agents/comparator.md` or `scripts/aggregate_benchmark.py`.
- `assets/eval_review.html` — interactive browser template for reviewing trigger queries before running `trigger-eval`. Load in `trigger-eval` mode (`§Direct Evaluation Modes`) when browser review is preferred.
- `scripts/aggregate_benchmark.py` — aggregates `grading.json` runs into `benchmark.json` and `benchmark.md` (`mean ± stddev`, delta). Run in Phase 2 behavioral verification or `eval-only` / `grade-only` modes.
- `scripts/build_review.py` — builds a standalone two-tab static HTML review page (`Outputs` + `Benchmark`) with `feedback.json` export. Run after benchmark aggregation when human review is needed.
- `scripts/run_trigger_eval.py` — cross-agent stratified trigger evaluation supporting `--adapter custom --router-cmd` or built-in CLI adapter (exit code 3 signals simulated fallback; exit code 1 reports runtime router errors without counting failed runs as negative passes). Run in `trigger-eval` mode (`§Direct Evaluation Modes`).
- `design.md` — design philosophy and guardrails. Read before and after reviewing, optimizing, or modifying this skill; do not load during routine execution.

**Windows PowerShell 5.1 notes**: Use `python` or `py -3` if `python3` is absent, pass `--router-cmd` as a JSON argv array (for example `'["python","router.py"]'`) to preserve paths and quoting, avoid `&&`/`<<EOF` (use `;` and `$LASTEXITCODE`), and run `git update-index --chmod=+x <script.sh>` when fixing `.sh` execute bits on Windows.
