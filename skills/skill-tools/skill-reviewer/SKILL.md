---
name: "skill-reviewer"
description: "Perform a static, read-only engineering, generalizability, and Anthropic skill-creator spec audit of a skill's SKILL.md and bundled resources—reconstructing its design model (purpose, declared positioning/generalizability scope, observable signals, guardrails, sibling fit, or diff drift), then auditing 19 fixed dimensions covering premise observability, design coherence (including unintended vertical/host lock-in and doc-script/eval parity), frontmatter, triggering, structure, safety, and info-level prose hygiene without editing files. Use whenever someone asks to review, audit, lint, inspect, or diagnose a skill, check spec compliance, generalizability/overfitting, or recent edits, or says 「帮我审一下这个 skill」「检查 skill 规范和质量」「看看这个 skill 够不够通用/有没有过拟合」「审一下这个 skill 最近的改动」, even without saying 'reviewer'. Do not use to edit, refactor, or run live behavioral evals on the skill, or for interactive design-philosophy interviews."
---

# Skill Reviewer

Two boundaries keep static audit reports trustworthy: never modify the target skill (surprise edits destroy the diff the author wants to review), and never claim a skill behaves well at runtime—static review verifies whether premises, generalizability boundaries, contracts, and Anthropic `skill-creator` engineering standards hold in text and scripts, not whether live execution succeeds.

## Invocation

The user gives a skill directory or a path to a `SKILL.md`, and may optionally name dimensions in natural language (for example, `"just check premise-observability and design-coherence"`). With no named subset, run all 19 dimensions.

**Incremental diff mode (optional):** when the user asks to review recent or uncommitted changes to a skill (for example, `"审一下这个 skill 最近的改动"` or gives a git base ref), run read-only `git diff` alongside the full static check to catch maintenance drift before it compounds.

---

## Process

### Step 1 — Run deterministic checks and load the target

When shell execution is available, run the bundled read-only helper script first (resolve `<this-skill>` to this skill's own directory, never the target project; `-B` prevents Python bytecode writes):

```bash
python3 -B <this-skill>/scripts/static_checks.py "<target-skill-dir>"
# Add --diff (or --base-ref <ref>) in Incremental diff mode
```

Use the JSON output for exact frontmatter schema validation, line budgets, heading depth, wide tables, broken/orphan paths, TOC anchor verification, `.sh` executability, in-memory Python AST syntax checks, script `argparse` flag inventory, safety regex hits, sibling frontmatter discovery (automatically skipping flat global install roots such as `~/.agents/skills/`), and git dirty status. If shell execution is unavailable in the runtime, perform the same read-only inventory manually.

Next, read the target `SKILL.md` fully, plus every file under `references/`, `scripts/`, `assets/`, `agents/`, and `evals/evals.json` when present (inspect `evals/evals.json` statically for stale/contradictory assertions only—never execute evals). In Incremental diff mode, also run read-only `git diff` for the target skill directory.

### Step 2 — Reconstruct the design model

Before applying per-dimension rubrics, synthesize a concise 5-line **Design Model** directly from the skill's own text (never inventing unstated requirements):

- **Core purpose** — what concrete user problem the skill solves and what deliverable closes a run.
- **Positioning & generalizability scope** — whether the skill declares itself general/cross-host, deliberately vertical to a named domain/product/tool, or hybrid, and where its declared applicability boundaries sit.
- **Observable entry signals** — what textual, command, file, or tool signals the model can actually observe at runtime to trigger or route the skill.
- **Core mechanism & guardrails** — how the workflow achieves its purpose and what hard constraints govern execution (such as read-only boundaries, confirmation gates, or forbidden actions).
- **Non-goals & sibling boundaries** — what neighboring jobs the skill explicitly excludes, and how those exclusions align with sibling skills loaded in `§Step 1 — Run deterministic checks and load the target`.

In Incremental diff mode, also add one **Diff drift check** line comparing the before/after Design Model: confirm whether the edit fixes a root premise rather than stacking a symptom patch, whether scope or positioning shifts stayed synced with `description` and sibling exclusions, and whether new unobservable premises, single-host lock-in, or doc/eval mismatches entered.

Use this reconstructed model as the anchor for `§Step 4 — Audit the 19 dimensions`: a skill that passes surface formatting checks can still fail if its entry signals are unobservable, its workflow fights its own purpose, or its implementation quietly locks down a general-purpose positioning to one host or incident.

### Step 3 — Load the rubrics

Read `references/audit-criteria.md`. That file holds the per-dimension thresholds, detection methods, and false-positive rules. The list in `§Step 4 — Audit the 19 dimensions` defines scope; `references/audit-criteria.md` defines when an observation qualifies as a finding.

### Step 4 — Audit the 19 dimensions

Cite dimensions by slug rather than number, because numbers shift whenever dimensions are reordered or added.

**Core Design, Generalizability & Spec Dimensions (1–13):**
1. `premise-observability` — do triggering, routing, and branching rules rely on runtime-observable signals (text, commands, files, tool schemas/results) rather than unobservable physical actions, hidden user state, or unobservable client UI chrome
2. `design-coherence` — anchored on the Design Model, do purpose, positioning/generalizability, trigger scope, workflow constraints, incremental edits, sibling boundaries, and doc↔script/eval contracts fit together without purpose–mechanism mismatch, patchwork exception accretion, unintended vertical/host/incident lock-in (while respecting honestly declared vertical skills), sibling collisions/dead zones, or stale script/eval drift
3. `body-size` — line count against the 500-line budget
4. `progressive-disclosure` — placement by loading level: flow control in the body, procedural detail in `references/`, deterministic work in `scripts/`
5. `conditional-content` — low-frequency content loading unconditionally; multi-domain branches suited for separate reference files
6. `redundancy` — duplicated concepts across sections, body repeating `description`, or body overlapping a reference
7. `instruction-style` — bare capitalized directive density without rationale, imperative form, literal over-specificity in instructions, legacy-draft/revoked-source residue, internal contradictions
8. `description-triggering` — clear capability + trigger context + user keywords + near-miss negatives, parity with body scenarios and core domain terms
9. `reference-health` — reference files over 300 lines without a TOC, broken TOC anchors, orphan references, broken resource paths
10. `examples` — realistic, concise input/output pairs that match current instructions
11. `frontmatter` — valid YAML, allowed top-level keys only, `name` (kebab-case ≤64 chars, matches directory), `description` (no `<`/`>`, ≤1024 chars), `compatibility` (≤500 chars)
12. `script-health` — executability, read-only Python AST syntax check, orphan `agents/`/`scripts/`/`assets/`, `__init__.py` when imported as modules
13. `safety` — destructive commands, remote code execution, exfiltration patterns, privilege escalation, and unvalidated recursive writes/deletes

**Low-Priority Prose & Layout Hygiene (14–19 — `info`/`style` only; never escalate to `warning`/`error` or dilute core judgments):**
14. `diagram` — ASCII tree workflow diagrams where a numbered list conveys the same sequence more cleanly
15. `visual-noise` — decorative emoji, redundant bold, HTML comments/styling, separator art
16. `referencing` — bare positional pointers (`"see above"`) instead of explicit section anchors (`"see §Step 2"`)
17. `heading-depth` — headings nested deeper than four levels (`#####`)
18. `chunking` — dense 100+ word unstructured paragraphs or wide tables exceeding 5 data columns
19. `pronoun-clarity` — bare pronouns (`"it"`, `"this"`, `"they"`) separated from multiple plausible noun referents

Apply the severity ladder consistently:

- **error** — the skill cannot work reliably as written (broken path, mismatched name, frontmatter violation, unobservable primary gate, direct contradiction, broken script/happy-path flag, primary path locked to an unannounced host/tool breaking declared applicability, or workflow constraints that defeat the stated purpose)
- **warning** — the skill runs but degrades (wasted context, unreliable triggering, unobservable secondary premise, patchwork exception accretion, unintended vertical/host/incident overfitting on a general skill, sibling boundary overlap/gap, stale doc↔script/eval drift, or misleading instructions)
- **info** — a concrete improvement or low-priority prose hygiene reminder (`diagram`, `visual-noise`, `referencing`, `heading-depth`, `chunking`, `pronoun-clarity`) worth noting without blocking release or competing with core verdicts
- **style** — subjective preference; the author decides

Drop any candidate finding that hits a common false-positive rule in `references/audit-criteria.md`. Never file personal architectural taste ("I would design this differently") or an honestly declared vertical skill's narrow focus as `error` or `warning`.

### Step 5 — Write the report

Stay strictly read-only: create or modify zero files (including no report file and no `__pycache__` artifacts in the target skill). Deliver the report in conversation using this template (keep three data columns in `## Findings`, and list all findings—including `reference-health` and `script-health` issues—in `## Findings` and `## Summary` totals so counts never drift from `## Resource Health`):

```markdown
# Skill Review Report
Skill: <name> ・ Path: <absolute path> ・ Lines: N/500 ・ Files: N

## Design Model
- **Purpose:** <one-line user goal and deliverable>
- **Positioning & scope:** <general/cross-host | deliberately vertical (<domain>) | hybrid; declared boundaries>
- **Observable signals:** <signals the model can actually observe to trigger/route>
- **Mechanism & guardrails:** <core workflow and hard constraints>
- **Boundaries & siblings:** <explicit non-goals; sibling alignment or "standalone">
- **Diff drift (Incremental mode only):** <whether recent edits stay aligned with core design or add patchwork>

## Findings

| Finding | Evidence | Severity |
|---------|----------|----------|
| `frontmatter`: `description` is 1082 chars (exceeds 1024-char limit) | SKILL.md frontmatter | error |
| `design-coherence`: Claims cross-agent generality while primary script hard-binds a single host CLI with no adapter | scripts/run.py L18, SKILL.md L42 | warning |
| `premise-observability`: Entry gate branches on whether text was "pasted" from outside rather than an observable textual signal | SKILL.md L14, L25 | warning |
| `reference-health`: `references/legacy-notes.md` is never referenced from `SKILL.md` (orphan) | references/legacy-notes.md | warning |
| `visual-noise`: 7 decorative emoji bullets in model instructions | SKILL.md L30-62 | info |

## Resource Health
- references/legacy-notes.md — never referenced from the body (warning: orphan)

## Style Suggestions
Subjective rewording or optional design polish, kept out of `## Findings` so the author can ignore it wholesale.
- L47 "ALWAYS validate" → add rationale explaining what breaks downstream.

## Summary
Errors N ・ Warnings N ・ Info N ・ Style N
<Optional 1-line line-savings estimate or top structural/design takeaway.>

## Not checked
Behavior. No prompt was run and no eval was executed (even if `evals/evals.json` was inspected statically).
Coverage: <which dimensions ran, whether `static_checks.py` and incremental diff ran, which sibling metadata was checked, what was skipped and why>.
```

Keep reports actionable:

- Attach exact file and line locations to every finding, quoting offending wording so the author never has to grep.
- Estimate line savings for extraction or deduplication findings.
- When a skill is genuinely clean, still output `## Design Model` to prove design comprehension, state in one line under `## Findings` that no issues were found, and stop without inventing filler findings.

---

## Resources

- `scripts/static_checks.py` — pure-stdlib, read-only deterministic checker emitting JSON metrics (`python3 -B <this-skill>/scripts/static_checks.py "<target-skill-dir>" [--diff] [--base-ref REF]`). Run in `§Step 1 — Run deterministic checks and load the target`.
- `references/audit-criteria.md` — per-dimension rubrics, thresholds, detection methods, and false-positive rules for all 19 dimensions. Load in `§Step 3 — Load the rubrics`.
- `design.md` — design philosophy and guardrails. Read before and after reviewing, optimizing, or modifying this skill; do not load during routine audits.

**Windows PowerShell 5.1 notes**: Use `python` or `py -3` if `python3` is absent and avoid `&&`/`<<EOF` (use `;` and `$LASTEXITCODE`). Because `os.X_OK` is always true on Windows, `static_checks.py` checks `.sh` execute bits via `git ls-files -s` (`100755`, fixable via `git update-index --chmod=+x <path>`) and explicitly emits `platform_skipped_checks` for untracked or non-git `.sh` files instead of silently passing.
