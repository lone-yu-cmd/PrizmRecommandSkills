# Rewrite and Routing Rules

Reference guide for `session-retro` during `§Step 2 — Locate Root Causes and Verify Real Paths`.

## 1. Root-Cause Routing Matrix

Route each session correction to the narrowest true owner so reusable skills stay clean and project rules land in project files:

| Observed Correction / Rework | Root Cause Owner | Action |
|---|---|---|
| Invoked skill's step, command flag, or constraint directly caused the wrong behavior across general use | Invoked skill (`SKILL.md`, `references/`, or `scripts/`) | Clean-slate rewrite in the skill |
| Project SOP, runbook, or `docs/*.md` read in the session had stale steps or missing preconditions | That existing project doc | Clean-slate rewrite in that doc |
| User corrected a repo-specific convention (naming, commit style, local build quirk) unrelated to a reusable skill | Existing `AGENTS.md` / `CLAUDE.md` (if present) | Update the relevant section in that existing project instruction file |
| Correction reflects a one-off preference for a single task with no reusable rule, or target instruction file does not exist | No verified root-cause file | Report under `无法定位根源（不修改）`; do not create a new file |
| Bug in application source code discovered during the session | Business code (out of scope) | Exclude from `session-retro`; do not edit business code |

## 2. Clean-Slate Rewrite vs Legacy Patching

When an existing rule in a skill or document is genuinely wrong or superseded, replace it cleanly so future runs see only one unambiguous source of truth:

- **Avoid legacy patches (bad)**:
  `"Run deploy.sh --v1 (Note: deprecated — do not use --v1 anymore; use deploy.sh --v2 instead for new runs)."`
- **Clean-slate rewrite (good)**:
  `"Run deploy.sh --v2."`

Apply the same cleanup across adjacent examples, parameter tables, and constraints in the same file so old and new rules never coexist.

## 3. Anti-Overfitting: General Rule vs Scoped Condition

Do not delete valid branches of a reusable skill merely because one session only exercised a single scenario:

- **Universal flaw (replace outright)**: a skill says `"always skip tests on docs changes"` and the session proved docs include executable code snippets that break CI → rewrite the rule cleanly.
- **Scoped condition (preserve valid branches)**: a reusable skill supports both Node and Python repos, and this session's Node repo needed `pnpm` instead of `npm` → do not overwrite the skill to say `"always use pnpm"`. Either state the detection rule (`"respect the repo's lockfile: pnpm-lock.yaml → pnpm"`) or place `"use pnpm in this repo"` into the project's existing `AGENTS.md`.

## 4. Handling Symlinks and Global Installed Copies

Many agent runtimes load skills from global directories (such as `~/.agents/skills/<name>/SKILL.md` or `~/.claude/skills/<name>/SKILL.md`):

1. **Resolve symlinks first**: check whether the loaded path is a symlink pointing into a local git repository. If it resolves to a local source repo, target that resolved source path and display it in the confirmation table.
2. **Detect standalone global copies**: if the resolved real path still sits inside a global install root outside the current workspace (e.g., `~/.agents/skills/` as a plain copied directory), treat it as an external installed copy.
3. **Never silently overwrite external copies**: mark the row clearly with `[工作区外 / 全局安装副本 — 更新可能覆盖]` in `§Step 3 — Lightweight Single Confirmation` and let the user decide among three clean options:
   - Edit the global copy directly,
   - Provide the local source repository path to edit instead, or
   - Skip editing that skill.
