---
name: session-retro
description: "Distill concrete corrections and tool-evidenced rework from the current conversation directly back into the root-cause skill or project document in its current correct form, without creating retrospective files or preserving legacy compatibility. Invoke ONLY when the user explicitly calls /session-retro or explicitly asks to write this session's corrections back into skills or docs—such as 「把这次会话纠正的内容写回 skill」「沉淀一下刚才的纠错」「把刚才踩的坑更新回文档」「跑一下 session-retro」. Never trigger automatically mid-task merely because the user corrects an answer or says 「不对/重做」. Do not use to generate standalone retrospective or postmortem documents, edit business source code, or perform standalone skill linting or benchmarking."
---

# Session Retro

Turn real corrections and hard-won rework from the active conversation directly into clean, in-place updates on the skill or document that caused them—so the next session gets it right on the first try without accumulating retro notes or legacy patches.

Keep this workflow lightweight, fast, and completely self-contained without depending on or invoking external skills.

## Scope and Hard Guardrails

- **Manual or explicit distillation only**: mid-task pushback (`"不对"`, `"换个做法"`, `"改一下"`) is ordinary task execution, not a cue to edit skills. Run this workflow only when explicitly invoked or explicitly asked to persist session corrections back into skills or documents.
- **Allowed edit targets**:
  1. Skills actually invoked or read during this session (`SKILL.md`, `references/`, `scripts/`, etc.).
  2. Project documents actually read or referenced during this session (`docs/`, SOPs, runbooks, `README.md`, etc.).
  3. Existing project-level agent instruction files (`AGENTS.md`, `CLAUDE.md`, etc.) when the root cause is a recurring project-wide convention rather than a defect in a reusable skill.
- **Forbidden targets and side effects**:
  - Never create any new retrospective, postmortem, changelog, or summary file; every write must land inside an existing target skill or document.
  - Never edit business source code.
  - Never force an edit when no real root-cause file can be verified—report the unlocatable item plainly to the user instead.

---

## Step 1 — Scan the Session for Evidence-Backed Signals

Review only what actually occurred in this conversation. Never fabricate issues or speculate about unstated preferences.

Extract two signal types and label every entry's origin explicitly:

1. **`[用户纠正]` (Explicit user correction)** — places where the user corrected an output, stopped a wrong direction, pointed out wasted rework, or explicitly stated a new constraint or preference.
2. **`[执行实证返工]` (Tool-evidenced doc/skill misdirection)** — observable detours backed by concrete command or tool failures in this session caused by stale or inaccurate skill/doc instructions (such as an invalid CLI flag, moved file path, or outdated step that forced retries).

Skip speculative "implicit style preferences" that the user never stated and no tool failure proved. If the session contains no actionable corrections or misdirections, report that briefly and stop without inventing edits.

---

## Step 2 — Locate Root Causes and Verify Real Paths

Read each candidate target file to verify why the mistake happened: missing constraint, ambiguous phrasing, incorrect or outdated instruction, or a project-specific convention misplaced in a general skill. Load `references/rewrite-and-routing-rules.md` whenever routing between a reusable skill and project instructions (`AGENTS.md` / `CLAUDE.md`) or deciding how aggressively to rewrite a section.

### Real-Path Resolution and External-Copy Guard

Before proposing any write, resolve the canonical filesystem path (follow symlinks, e.g., via `realpath` or `readlink`, so edits target the real source file):

- **In-workspace or symlinked local source repo**: treat as a normal editable target and show the resolved real path.
- **Outside current workspace / global installed copy / third-party skill** (for example, a non-symlink copy under `~/.agents/skills/` or `~/.claude/skills/`): editing an installed copy can be overwritten on the next update or drift from upstream source. Flag it prominently in `§Step 3 — Lightweight Single Confirmation` as **`[工作区外 / 全局安装副本 — 更新可能覆盖]`**, letting the user choose whether to edit in place, redirect to a local source repo path, or skip.

### Clean-Slate Rewrite vs Anti-Overfitting

Distinguish two root-cause shapes so edits stay crisp without narrowing reusable skills:

- **The existing rule itself is wrong, ambiguous, or superseded**: rewrite the affected section cleanly into the current correct form. **Keep zero legacy compatibility**—replace outdated wording directly instead of keeping transitional versions or appending `"不要再用旧方案 X"` patches.
- **The correction holds only for this specific project or narrow scenario**: either express it as a clear applicability condition inside the skill, or route it to the project's existing instruction file (`AGENTS.md` / `CLAUDE.md`) rather than hardcoding one-off project constraints into a general skill.
- **No root-cause file can be verified** (or no existing project instruction file exists to absorb a project rule): place the item under `无法定位根源（不修改）` with a concise explanation instead of forcing an edit or creating a new file.

---

## Step 3 — Lightweight Single Confirmation

Present one concise, decision-ready plan before modifying any file. Include:

1. **Proposed changes table** (4 columns):

```markdown
| # | 问题与会话依据 | 根源文件与真实路径 | 改写前后要点（Before → After） |
|---|----------------|--------------------|-------------------------------|
| 1 | `[用户纠正]` 用户指出发布步骤漏了环境变量检查，导致返工 | `/abs/path/to/docs/deploy.md`（缺少前置约束） | Before: 直接执行部署命令 → After: 整段重写为先校验必需环境变量再执行部署 |
| 2 | `[执行实证返工]` 按 skill 文档传 `--legacy` 报错退出 | `/abs/path/to/.agents/skills/foo/SKILL.md` `[工作区外 / 全局安装副本 — 更新可能覆盖]` | Before: 示例与步骤要求传 `--legacy` → After: 直接替换为当前有效参数 `--mode=v2`，不保留旧参数说明 |
```

2. **Skill `description` sync (only when affected)**: if a proposed edit changes a skill's capability, scope, or triggering boundary, display the proposed `description` before/after right here in the same confirmation step. Never mutate frontmatter `description` silently.
3. **Unlocatable items (if any)**: list under `无法定位根源（不修改）` with why no file edit is proposed.

Wait for the user's single confirmation. Support approving all items, dropping/skipping specific rows, redirecting a global-copy path to a local source repo, or adjusting wording.

---

## Step 4 — Rewrite In Place, Sanity-Check, and Report

Apply only the confirmed edits directly to the approved existing files.

### Lightweight Consistency Check

Immediately inspect each edited file to verify:

- **No stale residue**: obsolete wording, old parameter names, or contradictory lines adjacent to the rewritten section are gone.
- **Link integrity**: any relative file paths referenced inside the edited section still resolve.
- **Zero extra files**: confirm no new retro, summary, or note file was created.
- **Frontmatter parity**: if a skill's workflow boundary changed, confirm `description` matches (or note unconfirmed drift without editing it silently).

### Closing Report

Report concisely in the user's language, mapping each modified file back to the session issue it fixed:

```markdown
## 会话纠错沉淀结果

### 已更新文件
- `/abs/path/to/file1.md`
  - 改动：...
  - 对应会话问题：#1（`[用户纠正]` ...）

### 未修改 / 跳过项（如有）
- 项 #X：用户选择跳过 / 无法定位根源（原因）

### 轻量一致性自检
- 旧表述清理 / 内部一致性 / 引用路径 / 零新增复盘文件：通过（或列出具体提醒）
```

---

## Concise Example

**Trigger:** After a work session where the user corrected an agent twice—(1) the invoked `release-notes` skill still referenced an outdated `--draft-v1` flag that errored out in terminal, and (2) the user reminded the agent that this specific repo always formats PR titles in Chinese—the user runs `/session-retro`.

**Step 1–3:** Scans the session, labels #1 as `[执行实证返工]` (resolves symlink to `/workspace/skills/release-notes/SKILL.md`, proposes clean-slate replacement of `--draft-v1` with current `--format=md` without leaving a "do not use `--draft-v1`" note) and #2 as `[用户纠正]` (recognizes it as a repo-specific convention rather than a global skill rule, routes to existing `/workspace/AGENTS.md`). Shows one 4-column table with Before → After and waits for confirmation.

**Step 4:** Applies the two confirmed edits directly to those existing files, verifies no stale `--draft-v1` remains and no extra retro doc was created, and reports each file mapped to its session issue.

---

## Resources

- `references/rewrite-and-routing-rules.md` — root-cause routing matrix (reusable skill vs project doc vs `AGENTS.md`/`CLAUDE.md` vs unlocatable), clean-slate rewrite vs anti-overfitting examples, and symlink/global-copy handling patterns. Load in `§Step 2 — Locate Root Causes and Verify Real Paths` when routing ambiguous corrections or rewriting multi-branch skill rules.
- `design.md` — design philosophy and guardrails. Read before and after reviewing, optimizing, or modifying this skill; do not load during routine execution.

**Windows PowerShell 5.1 notes**: Where `realpath`/`readlink` are unavailable, resolve symlink or junction targets via `(Get-Item <path>).ResolvedTarget` or `python -c "import os; print(os.path.realpath(r'<path>'))"`, avoid `&&`/`<<EOF` (use `;` and `$LASTEXITCODE`), and use `curl.exe` instead of PowerShell's `curl` alias if invoking curl.
