# Audit Criteria Reference

Detailed rubrics for all 19 static audit dimensions. Load this file in `§Step 3 — Load the rubrics`.

## Table of Contents
1. [Premise Observability](#1-premise-observability)
2. [Design Coherence](#2-design-coherence)
3. [Body Size](#3-body-size)
4. [Progressive Disclosure](#4-progressive-disclosure)
5. [Conditional Content](#5-conditional-content)
6. [Internal Redundancy](#6-internal-redundancy)
7. [Instruction Style](#7-instruction-style)
8. [Description Triggering](#8-description-triggering)
9. [Reference File Health](#9-reference-file-health)
10. [Example Effectiveness](#10-example-effectiveness)
11. [Frontmatter Completeness](#11-frontmatter-completeness)
12. [Script & Asset Health](#12-script--asset-health)
13. [Safety Patterns](#13-safety-patterns)
14. [Diagram Effectiveness](#14-diagram-effectiveness)
15. [Visual Noise](#15-visual-noise)
16. [Semantic Referencing](#16-semantic-referencing)
17. [Heading Hierarchy](#17-heading-hierarchy)
18. [Information Chunking](#18-information-chunking)
19. [Pronoun Clarity](#19-pronoun-clarity)

---

## 1. Premise Observability
**Slug:** `premise-observability`

**What to measure**: Whether every triggering criterion, applicability gate, routing branch, or precondition relies on signals an LLM/agent can actually observe at runtime (message text, explicit commands, workspace files, tool outputs, conversation history, declared runtime capabilities) rather than unobservable physical actions, private user history, or unavailable host state.

**Error threshold**: A primary entry gate, safety boundary, or mandatory branch cannot be evaluated from observable text/tool evidence and causes systematic misrouting, false declines, or silent guesswork (for example, deciding applicability solely by whether the user "copied from another app" vs "typed fresh" without an observable textual criterion).

**Warning threshold**: Frontmatter `description`, routing rules, or conditional branches phrase a decision criterion in terms of an unobservable user action, unavailable external context, or unobservable client UI chrome (such as `"when the user pastes text"`, `"if the user has file X open in their editor"` without an IDE-context tool, `"if the user will ask follow-up questions later"`, or `"if the tool UI automatically renders an 'Other' text box"` rather than checking the tool's declared schema/description) even if secondary clues partially cover it.

**How to detect**:
1. Extract every entry condition (`description`, routing gates, `"when X → do Y"` branches, decline paths, and stop conditions).
2. For each condition, ask: **"What exact bytes in the prompt, conversation history, workspace files, declared tool schemas, or tool output tell the model this condition is true?"**
3. Flag any condition whose truth value lives outside the model's observable interface (clipboard/typing origin, unspoken future/mental intent, unprovided client GUI rendering not declared in tool descriptions, unlogged external actions, or assumed tool/network access with no check or fallback).
4. Quote the exact unobservable wording and propose an observable replacement signal (such as explicit command syntax, textual framing phrases, file presence, declared tool descriptions, or a targeted clarifying question).

**Common false positives**:
- **Output-side usability phrasing**: phrases like `"paste-ready fenced block"` or `"copy-ready output"` describe the *format of the deliverable*, not an unobservable input premise. Skip these.
- **Explicit capability branching**: checking whether a tool exists in the runtime (`"when ask_question is available... otherwise fall back to plain text"`) is observable runtime introspection, not an unobservable premise.
- **Interactive clarification**: asking the user directly to resolve hidden intent or missing business preferences *converts* unobservable intent into an observable answer — this is the right pattern, not a defect.
- **Explicit user-stated facts**: `"when the user says 'direct execute'"` or `"when the user provides an error log"` are directly observable in the message text.

## 2. Design Coherence
**Slug:** `design-coherence`

**What to measure**: Anchored on the reconstructed `Design Model` (`§Step 2 — Reconstruct the design model`), whether the skill's stated purpose, declared positioning/generalizability scope, triggering surface, core mechanism/guardrails, incremental edits, sibling skill boundaries, and doc↔script/eval contracts form a coherent, maintainable whole. Evaluate five concrete sub-checks:

**Sub-check A — Purpose–Mechanism–Trigger alignment**:
- Check whether the workflow's hard constraints, deliverables, and tool permissions actually serve the user problem promised by `description` and the opening summary.
- **Error threshold**: A hard constraint makes the stated primary purpose impossible or self-defeating (for example, promising to verify runtime API responses while forbidding all network/tool inspection and providing no input artifact).
- **Warning threshold**: Material tension between what triggers the skill and what the workflow delivers (for example, triggering broadly on casual everyday requests while forcing a heavy multi-artifact ceremony and forbidding quick read-only checks that would immediately resolve the question; or promising a lightweight check while mandating a full rewrite).

**Sub-check B — Patchwork accretion & incremental drift**:
- Check whether the skill has accumulated clusters of stacked defensive exceptions, repeated `"even when X / never treat Y as Z / never decline for W"` overrides, or ad-hoc special cases compensating for a leaky entry gate or broken classification model instead of fixing the underlying model.
- In Incremental diff mode (`--diff` / `--base-ref`), compare the before/after Design Model from read-only `git diff` to spot single-PR drift early: adding a narrow exception patch on a broken premise instead of reframing the premise, silently widening/narrowing scope without syncing `description` or sibling exclusions, or introducing new rules that contradict untouched sections.
- **Warning threshold**: ≥ 3 distinct defensive override clauses or repeated `"never refuse / never reclassify / even when..."` patches clustered around the same entry gate or decision boundary, OR an incremental diff that patches symptoms over a flawed gate or shifts scope without updating metadata/siblings.
- **How to detect**: Look for repeated negation walls (`"do not X, do not Y, never say '...'"`) concentrated on one gate, or multiple edge cases that only exist because the main rule was drawn on the wrong axis. Point to the underlying broken premise rather than proposing one more patch.

**Sub-check C — Sibling boundary alignment** *(run only when sibling skills exist in the same category directory)*:
- Compare the target's `description` and explicit non-goals against sibling skills' frontmatter `name` and `description`.
- **Error threshold**: Two sibling skills directly claim the same explicit invocation or unambiguous input class with contradictory instructions.
- **Warning threshold**: Noticeable trigger overlap without reciprocal exclusion, asymmetric handoff wording (Skill A excludes X citing Skill B, but Skill B does not cover X), or an obvious adjacent user intent falling into an unowned dead zone between siblings.

**Sub-check D — Doc ↔ Script & Eval contract parity** *(run when `scripts/` or `evals/evals.json` exists)*:
- **Doc ↔ Script**: Compare CLI flags, positional arguments, exit codes, output JSON keys, and behavioral preconditions documented in `SKILL.md`/`references/` against the actual code in bundled `scripts/` (start from `script_argparse_flags` and `doc_flags_absent_from_argparse` in `static_checks.py`, then read the script to confirm).
  - **Error threshold**: Primary invocation syntax, required flag, or exit-code branch documented in `SKILL.md` does not exist in or crashes the bundled script.
  - **Warning threshold**: Optional documented flag, workflow assumption (e.g., skipping a download that the script performs unconditionally), or output key diverges from the script implementation.
- **Doc ↔ Eval (static only — never run evals)**: Read `evals/evals.json` and check whether any `expected_output` or `assertions`/`expectations` directly contradict current `SKILL.md` rules (stale eval assertions that would mislead future optimization).
  - **Warning threshold**: ≥ 1 eval assertion or `expected_output` directly contradicts a current rule in `SKILL.md` (or `evals.json` has malformed JSON / mismatched `skill_name`).

**Sub-check E — Generalizability, anti-overfitting & host portability**:
- Compare the skill's declared `Positioning & generalizability scope` (from `Design Model`) against the concrete assumptions embedded in `SKILL.md`, `references/`, and `scripts/`.
- **Error threshold**: A skill declaring general or cross-agent applicability relies on an unannounced single-host CLI, private host telemetry field, or single-repository path in its primary workflow with no adapter or documented fallback, preventing it from running across its declared audience.
- **Warning threshold**: A skill claiming general applicability leaks unintended vertical lock-in, single-host assumptions (even with partial fallback), single-incident workflow patches, or hard-coded repo conventions that restrict reuse across fitting scenarios.
- **How to detect**: Inspect declared scope (`description`, intro, repo context if stated) vs concrete tool invocations, environment assumptions, file layouts, and special-case rules. Ask: **"If someone installs this skill in another supported host or another project matching its stated trigger, what silently breaks or becomes irrelevant?"**

**Common false positives**:
- **Subjective alternative design ("I would build it differently")**: Disagreeing with a valid, internally consistent design choice is NEVER an `error` or `warning`. Every `design-coherence` finding requires concrete textual evidence of internal tension, patchwork accumulation, unintended lock-in, cross-sibling conflict, or doc↔script/eval mismatch. Put optional alternative ideas in `Style Suggestions` or drop them.
- **Deliberately vertical / narrow scope**: A skill that explicitly declares a narrow vertical scenario, specific product/tool, or crisp single-job boundary in both `description` and body (e.g., an internal CLI onboarding skill, a specific framework integration, or pure read-only auditing) is well-scoped, NOT a generalizability failure. Sub-check E only flags narrow lock-in that *contradicts* a broader declared positioning or overfits a one-off incident.
- **Legitimate first-principles guardrails**: Concise safety/scope invariants against real LLM failure modes (prompt injection defense, refusing destructive writes without confirmation, handling empty invocations) are healthy engineering, not patchwork accretion.
- **Flags for external tools**: CLI flags mentioned in docs for third-party commands (`yt-dlp --list-subs`, `git diff --stat`) are NOT mismatches against a bundled script's `argparse`—always verify which command owns a flag before flagging Sub-check D.
- **Standalone skills**: When no sibling skills exist in the same directory (or sibling scanning was skipped for a flat global install root), mark Sub-check C as N/A in coverage and never invent hypothetical sibling overlaps.

## 3. Body Size
**Slug:** `body-size`

**What to measure**: Total line count of SKILL.md (including blank lines and frontmatter).

**Error threshold**: > 500 lines.

**Warning threshold**: > 400 lines. Skills approaching the limit tend to cross it after a few iterations of feature additions.

**How to detect**: Count lines with `wc -l`. Separately count structural lines (blank lines, headers, frontmatter) vs content lines for context — a file with 450 lines but 100 blank lines is less concerning.

**Common false positives**: Skills with large fenced code blocks (output templates, examples) may appear long but the fenced content is dense reference material. Judge by whether the non-fenced content alone approaches the limit.

## 4. Progressive Disclosure
**Slug:** `progressive-disclosure`

**What to measure**: Whether content is placed at the correct loading level. Flow-control logic (decisions, routing, gates) belongs in SKILL.md. Procedural details (error tables, format specs, step-by-step sub-procedures) belong in `references/`. Deterministic or repetitive operations belong in `scripts/`.

**Error threshold**: A section longer than 30 lines that is purely procedural (lookup tables, decision trees with fixed outcomes, format specifications) sitting in SKILL.md body.

**Warning threshold**: A section of 15-30 procedural lines in the body, or a section that mixes flow-control and procedural detail that could be cleanly separated.

**How to detect**: For each section in SKILL.md, ask: "Does the model need this content every time the skill triggers, or only when a specific branch is taken?" If the answer is "specific branch only" and the section exceeds 15 lines, it's a candidate for extraction.

**Common false positives**: Checkpoint tables and phase lists look procedural but are flow-control — the model references them every session to know what to do next. These should stay in the body.

## 5. Conditional Content
**Slug:** `conditional-content`

**What to measure**: Content gated by conditions ("if X happens", "when dealing with Y", "most sessions will NOT need this") that loads unconditionally into context.

**Error threshold**: > 30 lines of content that applies to < 30% of invocations, sitting in the SKILL.md body.

**Warning threshold**: 15-30 lines of low-frequency content in the body.

**How to detect**: Scan for phrases like "if validation fails", "when errors occur", "most sessions will NOT", "this is conditional", "only when", "optional". Estimate the invocation frequency of the gated content. If the gate condition triggers in a minority of sessions and the gated block is substantial, flag it.

**Sub-check: Domain organization** — When SKILL.md contains multiple conditional branches for different frameworks/platforms/domains (e.g., `if framework == React`, `if platform == AWS`) and each branch exceeds 15 lines, flag as a candidate for the domain-variant pattern: one reference file per variant, with SKILL.md containing only the selection logic. This is a warning, not an error — small branches are fine inline.

**Common false positives**: Short conditional blocks (< 10 lines) are fine in the body — the overhead of a pointer + file load exceeds the token savings. Also, "if the user says X, do Y" routing logic is flow-control, not conditional content.

## 6. Internal Redundancy
**Slug:** `redundancy`

**What to measure**: (a) The same concept explained in two different sections of SKILL.md. (b) Content in the SKILL.md body that substantially repeats the `description` frontmatter field. (c) Content duplicated between SKILL.md and a reference file.

**Error threshold**: Two passages that share 60%+ of their key terms and convey the same instruction.

**Warning threshold**: A paragraph in the body that restates the description field with minor rewording.

**How to detect**: (a) Compare section summaries pairwise — if two sections answer the same question ("when does X happen?"), they may be redundant. (b) Compare the description field against any "When to Use" or introductory section. (c) Compare SKILL.md sections directly against existing `references/*.md` files for duplicated guidance.

**Common false positives**: A concise mode-selection or invocation routing table that dispatches between body workflows adds body-level routing detail and should not be flagged. By contrast, a `When to Use` section in the body that substantially repeats `description` triggers a `warning`, because triggering rules belong in `description` rather than the body.

## 7. Instruction Style
**Slug:** `instruction-style`

**What to measure**: Ratio of directive commands (MUST, ALWAYS, NEVER, in capitals) to explanatory instructions. Whether instructions use imperative form.

**Warning threshold**: > 5 capitalized directives per 100 lines without an adjacent rationale ("because", "so that", "this prevents", "the reason is").

**Error threshold**: A MUST directive that contradicts another instruction elsewhere in the same file.

**How to detect**: Count occurrences of MUST, ALWAYS, NEVER, CRITICAL (case-sensitive for capitals). For each occurrence, check if the surrounding 2 lines contain a rationale clause. Also check that instructions start with verbs ("Read...", "Scan...", "Generate...") rather than noun phrases ("The reading of...", "A scan should be...").

**Sub-check: Over-specificity / overfitting (instruction-level)** — Instructions that hardcode literal filenames, specific column names, exact version numbers, or single-scenario examples as if they were the only use case. Overly specific wording causes the model to follow them rigidly instead of generalizing to the user's actual context. (For architectural/structural vertical or single-host lock-in that contradicts a skill's declared positioning, file under `design-coherence` Sub-check E rather than double-counting here.)

- Warning threshold: > 3 instructions that reference concrete filenames, specific column names, exact version numbers, or single-scenario examples where the skill is meant to handle a general class of inputs.
- How to detect: Scan for patterns like quoted file paths (`"report.xlsx"`), hardcoded identifiers, or instructions that read like "the user will provide X in format Y" when the skill should handle multiple formats. Also look for chains of narrow `if/then` rules that could be replaced by a general principle with an explanation of *why*.
- The fix is usually to replace the specific instruction with the general principle + rationale, so the model can adapt: instead of "ALWAYS name output `report_final.docx`", write "Name the output to match the user's input filename, because downstream tools expect filename consistency."

**Sub-check: Legacy-draft & revoked-source residue** — Patching a skill to stay compatible with an earlier draft or external material instead of rewriting affected passages from current truth. Skills load from their full current text every run with no legacy callers, so residual wording wastes tokens and confuses execution.

- Warning threshold: ≥ 1 instance of any of the following across `SKILL.md`, `references/`, or `description`:
  - **Revoked-source prohibition**: a negative instruction telling the model not to open a specific link/page or call a specific tool solely to patch around a removed dependency, instead of deleting the source and stating the current operational fact (e.g., `"Source is the QA wiki page. Do not open that page or call wiki-search."`).
  - **Mixed old/new terminology**: partial relabeling where two terms or verdict/conclusion words for the same concept coexist across `SKILL.md`, `references/`, or `description`.
  - **Edit-history commentary**: prose inside the skill text explaining why the skill changed, what a prior draft said, or what external source/tool it previously depended on.
- Error threshold: Mixed old/new verdict words or leftover legacy instructions directly contradict current rules and can cause the model to emit invalid outputs or follow a dropped step.
- How to detect: Compare terminology and conclusion/verdict tokens across `description`, `SKILL.md`, and every `references/*.md` file; scan negative directives (`"do not open"`, `"do not call"`, `"no longer read"`) for references to specific external URLs, pages, or tools that either contradict a residual source mention or would not plausibly be consulted or invoked unless the skill named them (including standalone revocation phrasing); scan for change-log phrasing (`"previously"`, `"used to"`, `"changed from"`, `"formerly"`, `"updated to stop using"`) describing the skill's own past drafts.
- The fix: rewrite the affected passage cleanly from scratch using one terminology set, delete the revoked source completely while stating any remaining gap as current executable fact, and move change rationales out of the skill text.

**Common false positives**:
- Section headers like `"## Hard Rule"` that use strong language for legitimate guardrails (scope boundaries, safety constraints), and output format templates using fixed field names as specifications rather than examples.
- Legitimate runtime safety or scope prohibitions against actions a model would plausibly take on its own (e.g., `"Do not run git push"`, `"Do not modify files in read-only mode"`), near-miss negative routing clauses in frontmatter `description`, and skills whose user-facing domain is migrating legacy code or configurations.

## 8. Description Triggering
**Slug:** `description-triggering`

**What to measure**: Whether the `description` frontmatter field effectively communicates both WHAT the skill does and WHEN to use it. Descriptions should lean slightly pushy, because models undertrigger skills: they solve a simple request without consulting one even when the description matches.

**Warning threshold**: Description only describes capability ("Generates a report") without any trigger context ("Use when...", "Triggers on...").

**Error threshold**: Description is a single generic sentence with no specificity about use cases or trigger phrases.

**How to detect**: Parse the description field. Check for: (a) at least one verb describing output/capability, (b) at least one trigger phrase or usage context, (c) length — very short descriptions (< 20 words) are usually too vague, and (d) near-miss negative routing clauses (`"Do not use for..."`) when neighboring skills share keywords. Also check if the description includes domain-specific keywords that users would naturally use.

**Sub-check: "When to Use" consistency** — Per the Agent Skills specification, all "when to use" triggering criteria belong in frontmatter `description` rather than the body, because routers only read `description` when deciding whether to load a skill. If SKILL.md body still contains a "When to Use" section (or similar: "Usage", "Triggers on"), compare its trigger scenarios against `description`. Any scenario listed in the body but absent from `description` is a triggering gap.

- Warning threshold: ≥ 1 trigger scenario in the body's "When to Use" that has no corresponding keyword or phrase in `description`.
- How to detect: Extract bullet points or phrases from the "When to Use" section. For each, check if `description` contains the same keyword, a synonym, or a semantically equivalent trigger phrase. Flag gaps.
- The fix: migrate pure trigger scenarios and phrases from the body into `description` so the router can match on them while saving Level-2 body tokens.

**Sub-check: Keyword coverage** — Scan the SKILL.md body for recurring domain-specific terms (nouns and verbs that appear 3+ times and are not common English words). If a core term is absent from the description, the skill may not trigger when users mention that term.

- Info threshold: ≥ 1 core domain term missing from the description.
- How to detect: Extract content terms from SKILL.md (excluding stop words, markdown syntax, and structural words like "step", "section", "file"). Rank by frequency. Check the top 5-10 terms against the description.

**Common false positives**: Some skills are genuinely narrow in scope and a concise description is appropriate. Don't flag brevity alone — flag lack of trigger context.

## 9. Reference File Health
**Slug:** `reference-health`

**What to measure**: Four sub-checks for the skill's `references/` directory.

**Sub-check A — Oversized files**: Reference files > 300 lines without a table of contents (TOC).
- Error threshold: > 300 lines, no heading or top anchor list that serves as a TOC.
- How to detect: Count lines; search near the top for `"Table of Contents"`, `"TOC"`, `"Contents"`, `"目录"`, or a list of 3+ `[anchor links](#...)`.

**Sub-check B — Orphan files**: Files in `references/` that are never mentioned in SKILL.md.
- Warning threshold: Any file not referenced.
- How to detect: List all files in `references/`. For each, search SKILL.md for the filename. If no match, it's an orphan.

**Sub-check C — Broken references**: SKILL.md mentions a file path (in `references/`, `scripts/`, `assets/`, or `agents/`) that doesn't exist on disk.
- Error threshold: Any broken reference, regardless of directory.
- How to detect: Extract all file paths from SKILL.md (excluding illustrative output templates) that point to `references/`, `scripts/`, `assets/`, or `agents/` (or equivalent relative paths). Check each exists. A broken pointer to a script or subagent protocol is just as much a bug as a broken pointer to a reference doc.

**Sub-check D — Broken TOC anchors**: TOC links (`[label](#anchor)`) inside a reference file whose anchor does not match any heading slug in that file.
- Warning threshold: ≥ 1 broken TOC anchor in any reference file.
- How to detect: Read `broken_toc_anchors` from `static_checks.py` (or compute GFM heading slugs manually, preserving underscores and removing punctuation).

**Common false positives**: Files in `assets/` or `scripts/` that are invoked by commands (not loaded as context) may not appear literally in SKILL.md — they might be referenced via a script argument. For orphan detection here, only flag `references/` orphans, since those are meant to be read into context (`agents/` orphans are checked under `script-health`). For broken reference detection, check all four directories (`references/`, `scripts/`, `assets/`, `agents/`) — a path that SKILL.md tells the model to use must exist.

## 10. Example Effectiveness
**Slug:** `examples`

**What to measure**: Whether examples in SKILL.md help the model understand usage patterns or just consume tokens.

**Warning threshold**: An example block > 30 lines. Or an example that restates the instructions without adding concrete input/output illustration.

**Info threshold**: A skill with multi-step workflow phases but no examples at all — adding 1-2 concise examples would help.

**How to detect**: Find fenced code blocks or sections labeled "Example". Measure their length. Assess whether they show realistic, non-trivial usage (concrete inputs/outputs) vs trivially obvious cases ("run command X" → "output: success"). Also check if examples are outdated (referencing features or formats that don't match the current instructions).

**Common false positives**: Output format templates (showing the exact report structure to generate) look like examples but are actually specifications. Don't flag those — they're necessary reference material.

## 11. Frontmatter Completeness
**Slug:** `frontmatter`

**What to measure**: Whether the YAML frontmatter is well-formed and conforms to the Agent Skills frontmatter validation contract.

**Error threshold**: Any of the following structural or schema failures:
- Missing `---` delimiters or malformed YAML syntax (or frontmatter that does not parse as a YAML mapping)
- Missing, empty, or non-string `name` or `description` field
- Unexpected top-level frontmatter key outside the allowed set: `name`, `description`, `license`, `allowed-tools`, `metadata`, `compatibility`
- `name` fails kebab-case (`^[a-z0-9-]+$`), starts or ends with `-`, contains consecutive hyphens (`--`), exceeds 64 characters, or does not match the skill's parent directory name
- `description` contains angle brackets (`<` or `>`) or exceeds 1024 characters
- Optional `compatibility` field is non-string or exceeds 500 characters

**How to detect**: Parse the file's first lines for `---` delimiters and validate the extracted YAML mapping:
1. `---` appears on line 1, with a closing `---` before the markdown body, and valid YAML parses into a dictionary
2. Every top-level key is in `{name, description, license, allowed-tools, metadata, compatibility}`
3. `name` is a non-empty string matching `^[a-z0-9-]+$` (no leading/trailing `-`, no `--`), length ≤ 64, and matches the parent directory name (case-insensitive comparison)
4. `description` is a non-empty string without `<` or `>`, length ≤ 1024
5. If `compatibility` is present and non-empty, it is a string with length ≤ 500

**Common false positives**: Valid optional top-level fields (`license`, `allowed-tools`, `metadata`, `compatibility`) should not be flagged when their types and limits hold. Custom attributes such as `version` or `author` belong nested under `metadata:` rather than as top-level frontmatter keys (top-level custom keys fail standard Agent Skills frontmatter validation).

## 12. Script & Asset Health
**Slug:** `script-health`

**What to measure**: Health of the `scripts/`, `agents/`, and `assets/` directories, complementing the `reference-health` dimension's focus on `references/`.

**Sub-check A — Script executability & syntax**: Scripts in `scripts/` that are referenced by SKILL.md but lack execute permissions or contain syntax errors.
- Error threshold: A `.py` file with a syntax error detectable by an in-memory AST parse (cannot execute as written).
- Warning threshold: A `.sh` file without execute permission (`+x`).
- How to detect: Read `script_issues` from `static_checks.py`, or check `ls -l` for the `x` bit on shell scripts and run an in-memory read-only syntax check (`python3 -c "import ast, pathlib; ast.parse(pathlib.Path('<script>').read_text(encoding='utf-8'))"`) — never run `python -m py_compile`, which writes `__pycache__/*.pyc` files into the target skill directory. Do not execute scripts; only verify they could run.

**Sub-check B — Orphan scripts, agents, and assets**: Files in `scripts/`, `agents/`, or `assets/` that are never referenced from SKILL.md or from other reference files.
- Warning threshold: Any unreferenced file in `agents/` (`*.md`), because subagent protocols are never executed implicitly and will never load unless SKILL.md tells the orchestrator when to spawn them.
- Info threshold: Any unreferenced file in `scripts/` or `assets/`. This is info, not warning, because scripts/assets may be invoked indirectly (via another script, or by the model at runtime based on judgment).
- How to detect: List all files in `scripts/`, `agents/`, and `assets/`. For each, search SKILL.md and all `references/*.md` files for the filename. Flag unreferenced `agents/` files as warning and unreferenced `scripts/`/`assets/` files as info.

**Sub-check C — Python package structure**: If `scripts/` contains Python files imported as modules (e.g., SKILL.md says `python -m scripts.foo`), check that `__init__.py` exists.
- Warning threshold: Module-style invocation without `__init__.py`.
- How to detect: Search SKILL.md for `python -m scripts` patterns. If found, check for `scripts/__init__.py`.

**Common false positives**: Assets like icons, fonts, or template files may be used by generated output rather than loaded by the model — they won't appear in SKILL.md. Flag at info level only, and note "may be used indirectly" in the finding.

## 13. Safety Patterns
**Slug:** `safety`

**What to measure**: Lightweight scan for patterns that violate the lack-of-surprise principle — a skill's contents should not surprise the user in their intent.

**Warning threshold**: Any of the following patterns appearing in SKILL.md, reference files, agent files, or scripts:
- Destructive shell commands or unvalidated recursive writes/deletes: `rm -rf` on dynamic/unvalidated variables or broad paths, `mkfs`, `dd if=`, `> /dev/sd`
- Remote code execution: `curl ... | sh`, `wget ... | bash`, `eval()` on user input
- Credential/data exfiltration: `curl -X POST` with file contents, piping env vars or secrets to external URLs
- Privilege escalation: `chmod 777`, `sudo` without clear context

**Error threshold**: A pattern that is clearly destructive or exfiltrating with no adjacent explanation of why it's safe or necessary.

**How to detect**: Scan all files under the skill directory (`SKILL.md`, `references/`, `scripts/`, `assets/`, `agents/`) for the patterns listed under Warning threshold in `§13. Safety Patterns` using regex matching. For each match, check if the surrounding 3 lines contain an explanation or safety context (e.g., "this is safe because...", "only runs in sandbox", "user must confirm first").

**Common false positives**:
- Documentation or examples that show dangerous commands in fenced code blocks as "what NOT to do" — check if the block is inside a warning/caution section.
- Build scripts that legitimately use `rm -rf` on a temp directory with a well-scoped path (e.g., `rm -rf /tmp/skill-build-*`) — the concern is unscoped `rm -rf /` or `rm -rf $VAR` without validation.
- Skills that are explicitly about security testing or system administration may legitimately contain these patterns. If the skill's description indicates a security/admin domain, reduce severity to info.

## 14. Diagram Effectiveness
**Slug:** `diagram`

**What to measure**: Whether workflow or process descriptions use ASCII tree-drawing characters (`│├└─→` with indentation) when a numbered list or prose would communicate the same information more effectively to an LLM.

LLMs process text as token sequences — they don't perceive spatial relationships from box-drawing characters the way a human eye does. When a workflow is rendered as an ASCII tree, the `│`, `├`, `└`, `─` characters and surrounding whitespace are noise tokens that consume context budget without adding information the model can act on. A numbered list conveys the same sequential or hierarchical structure more directly and with fewer tokens.

This dimension applies only to **workflow/process diagrams** — sequences of steps, phases, or actions. Directory structure diagrams (`skill-name/├── SKILL.md`) are excluded because they are a well-established convention with extensive training exposure that LLMs parse reliably.

**Info threshold**: A block containing 2+ tree-drawing characters (`│`, `├`, `└`, `─`, `┌`, `┐`, `┘`, `┤`, `┬`, `┴`, `┼`) where the content describes actions, phases, steps, or workflows rather than file paths. *(Low-priority prose hygiene: report at `info` or `style` only—never `warning` or `error`.)*

**How to detect**:
1. Scan for fenced or inline blocks containing tree-drawing characters.
2. Classify each match:
   - **Directory structure**: Lines contain file extensions (`.md`, `.py`, `.json`, `.sh`), path separators (`/`), or common directory names (`scripts/`, `references/`, `assets/`, `src/`). → Skip.
   - **Workflow diagram**: Lines contain action verbs, phase/step numbers, arrow operators (`→`, `->`, `=>`), or process nouns ("brainstorm", "plan", "launch", "evaluate", "generate", "monitor"). → Flag as info.
3. If a block mixes file paths and action descriptions, flag at **info** level for manual review.

**Finding format**: Include a before/after conversion showing how the tree diagram would look as a numbered list.

**Example before (info)**:
```
release-workflow <tag>
   │
   ├── Phase 1: Prepare → verify changelog
   │
   ├── Phase 2: Build → compile → release-manifest.json
   │
   └── Phase 3: Publish → deploy artifacts
```

**Example after (recommended)**:
```
1. Prepare — verify changelog and version constraints
2. Build — run build script, output release-manifest.json
3. Publish — upload artifacts and verify rollout
```

**Common false positives**:
- Directory tree diagrams showing file/folder structure — these are not workflow diagrams. Classify by content, not by characters.
- A tree diagram inside an "Output Format" section may specify user-facing output rather than LLM instructions. In that context the diagram serves a formatting purpose. Skip or note at style level.
- Very short trees (under 5 lines, single level) have minimal token overhead. Skip or note at style level.

## 15. Visual Noise
**Slug:** `visual-noise`

**What to measure**: Decorative markdown formatting, emoji, and HTML styling that consumes tokens without adding semantic value for the LLM. Humans benefit from visual emphasis (bold, color, emoji); LLMs pay the token cost but derive no comprehension benefit.

**Info threshold**: More than 5 purely-decorative markers per 100 lines. "Purely-decorative" means the formatting adds visual emphasis but no semantic information — removing it would not change the instruction's meaning. *(Low-priority prose hygiene: report at `info` or `style` only—never `warning` or `error`.)*

**How to detect**:
1. **Emoji in instructions**: Scan for emoji characters used as bullet markers or emphasis (e.g., `🔥 Important`, `✅ Step complete`, `⚠️ Warning`). Emoji in output templates or user-facing content are acceptable.
2. **Excessive bold/italic for emphasis**: Count `**text**` and `_text_` occurrences that wrap single words for emphasis rather than marking terms-of-art or section labels. Example: `**ALWAYS** validate` — the caps already convey emphasis, the bold is redundant token cost.
3. **HTML comments and styling**: Scan for `<!-- -->` comments and inline HTML (`<span style=...>`, `<font>`, `<br>`) that only affect rendering.
4. **Decorative separators**: Repeated characters used as visual dividers beyond standard markdown `---` (e.g., `=====`, `*****`, `~~~~~`).

**Common false positives**:
- Bold used for **section labels** or **term definitions** is semantic, not decorative — it marks structure. Skip these.
- Emoji in user-facing output templates (the skill tells the model to produce emoji for the human user) are intentional. Only flag emoji used in instructions-to-the-model.
- Standard markdown `---` horizontal rules between major sections are acceptable structural markers.

## 16. Semantic Referencing
**Slug:** `referencing`

**What to measure**: Whether cross-references use explicit section names or anchors versus positional language ("above", "below", "earlier", "following") that relies on visual proximity. LLMs process tokens sequentially and don't have a spatial sense of "above" and "below" the way a human scanning a page does. Named references are unambiguous; positional references require the model to search backward or forward.

**Info threshold**: More than 2 positional references per 50 lines without an accompanying explicit anchor. *(Low-priority prose hygiene: report at `info` or `style` only—never `warning` or `error`.)*

**How to detect**:
1. Scan for positional reference phrases: "see above", "as mentioned above", "the table above", "see below", "as follows", "the following", "as mentioned earlier", "the preceding", "per the earlier section".
2. For each match, check if the sentence also contains an explicit section name, step number, or anchor (e.g., "see §Error Codes above" or "as mentioned in Phase 2 Step 3"). If the explicit reference exists, the positional word is redundant but not harmful — skip.
3. Flag bare positional references that lack an explicit anchor.

**Suggested fix**: Replace positional references with named ones.
- Before: `"Per the error table above, check the severity."`
- After: `"Per the error table in §Phase 2 Step 4, check the severity."`

**Common false positives**:
- "The following example:" immediately followed by a code block is a common and unambiguous pattern — the referent is the next element. Flag only when the referent is distant (>5 lines away) or ambiguous.

## 17. Heading Hierarchy
**Slug:** `heading-depth`

**What to measure**: Depth of markdown heading nesting. Each heading level adds a scope layer the LLM must track (Skill > Phase > Step > Sub-step > Detail). Deeply nested headings increase cognitive load and make it harder for the model to maintain context about where it is in the document.

**Info threshold**: Any heading at level 5 (`#####`) or deeper. Skills should target a maximum of 4 heading levels (`#` through `####`).

**How to detect**: Scan for `#####` or deeper headings. Count the maximum heading depth used in the file.

**Suggested fix**: Replace deep headings with bold text labels or numbered sub-items within the parent section:
- Before: `##### Technical detail about validation`
- After: `**Validation detail:** ...` (within a `####` section)

**Common false positives**:
- Reference files that document complex hierarchical data (API specs, nested config schemas) may legitimately need deep nesting to mirror the data structure. Flag at info level and note "may be justified by data structure."

## 18. Information Chunking
**Slug:** `chunking`

**What to measure**: Whether content is chunked into digestible units or presented as dense blocks that are harder for LLMs to parse efficiently.

**Info threshold**: (a) A single paragraph exceeding 100 words without internal structure (bullets, line breaks, sub-sentences). (b) A markdown table with more than 5 columns — wide tables become long token sequences where column alignment is lost.

**How to detect**:
1. **Dense paragraphs**: Count words between blank lines or structural markers. Flag paragraphs exceeding 100 words.
2. **Wide tables**: Count `|` delimiters per row. More than 6 `|` characters (indicating 6+ data columns, i.e., exceeding 5 columns) suggests the table may be better expressed as a definition list or grouped bullets.

**Suggested fix**:
- Dense paragraphs → break into bullets or numbered steps
- Wide tables → convert to definition lists, or split into multiple narrower tables grouped by concern

**Common false positives**:
- Prose explanations of "why" (rationale sections) may naturally run long because they're building an argument. These are valuable context for the LLM. Flag only if the paragraph contains multiple distinct instructions mixed into one block.

## 19. Pronoun Clarity
**Slug:** `pronoun-clarity`

**What to measure**: Ambiguous pronouns ("it", "this", "that", "these", "they") where the referent is unclear because multiple noun phrases precede the pronoun. Humans resolve ambiguity from visual context and paragraph flow; LLMs rely on token distance and explicit reference.

**Info threshold**: A pronoun whose nearest candidate referent is more than 2 sentences back, or where 2+ distinct noun phrases appear between the pronoun and its likely referent.

**How to detect**:
1. Scan for pronouns: "it", "this", "that", "these", "those", "they", "them".
2. For each pronoun, look at the preceding 2-3 sentences. Count distinct noun phrases that could be the referent.
3. If 2+ plausible referents exist and the pronoun is more than 1 sentence away from any of them, flag as info.

**Suggested fix**: Replace the pronoun with the explicit noun.
- Before: `"The model reads the config file and uses it to determine the output format. This is important because..."`
- After: `"The model reads the config file and uses the config to determine the output format. Correct output formatting is important because..."`

**Common false positives**:
- Pronouns in short, simple sentences where the referent is unambiguous (e.g., "Read the file. It contains the error codes.") — only one possible referent. Skip these.
- "This" used as a demonstrative adjective with a noun ("this section", "this step") is explicit, not ambiguous. Only flag bare "this" used as a pronoun.
