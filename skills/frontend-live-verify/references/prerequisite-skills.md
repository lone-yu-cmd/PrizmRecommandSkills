# Prerequisite Skills: Detection, Install Guidance, and First-Invocation Update

Load this file in Phase 1 after Phase 0 selects the active platform profile. It ensures every invoked skill (`frontend-live-verify` itself plus the active profile's prerequisite driver skill(s)) is present—guiding installation without silent auto-installs when missing—and updated to the latest version once on first invocation.

## 1. Prerequisite Matrix by Active Profile

Check and update **only** the rows matching the active Phase 0 profile (never install or bulk-update unrelated platform skills):

| Scope | Required CLI | Prerequisite Skill(s) | Skill Install Command | CLI Install Command |
| --- | --- | --- | --- | --- |
| Always (self) | — | `frontend-live-verify` | `npx skills add lone-yu-cmd/PrizmRecommandSkills --skill frontend-live-verify -g` | — |
| `tauri-macos` | `agent-desktop` | `agent-desktop`, `agent-desktop-macos` | `npx skills add vercel-labs/agent-desktop -g` | `brew install agent-desktop` (or `npm install -g agent-desktop`) |
| `tauri-macos` (single-screen fallback only) | — | `screenshot` | `npx skills add openai/skills --skill screenshot -g` | — |
| `web-pwa` | `playwright-cli` (or local `playwright >= 1.59`) | `playwright-cli` | `playwright-cli install --skills=agents -g` (or `--skills` for `.claude/skills`, or `npx skills add microsoft/playwright-cli --skill playwright-cli -g`) | `npm install -g @playwright/cli@latest` (or `brew install playwright-cli`) |

Omit `-g` from `npx skills add` or `playwright-cli install --skills` if the user prefers project-local installation.

## 2. Read-Only Availability Detection

Check both skill availability and driver CLI availability read-only before running any update or app probe:

1. **Check prerequisite skill(s)**:
   - First check whether each required skill appears in the host agent's available skill catalog.
   - If unlisted or if the host hides its catalog, run a best-effort read-only check for `<skill>/SKILL.md` across project paths (`.agents/skills/`, `.claude/skills/`) and global paths (`~/.agents/skills/`, `~/.claude/skills/`, `~/.cursor/skills/`, `~/.gemini/skills/`, `~/.codex/skills/`), silently skipping any sandbox-unreadable directory outside the workspace.
   - Determine each installed skill's tracking source by reading `./skills-lock.json` (project) and `~/.agents/.skill-lock.json` (global) when readable: classify as `project-locked`, `global-locked`, `local-dev` (`sourceType == "local"`), or `cli-managed / untracked`.
2. **Check driver CLI**:
   - `tauri-macos`: `command -v agent-desktop` and `agent-desktop --version`.
   - `web-pwa`: `command -v playwright-cli`; if absent, check local Playwright `>= 1.59` via `npx --no-install playwright --version` (usable via `npx playwright cli`).

## 3. Missing Prerequisite Guidance (No Silent Installs)

Never silently install a missing CLI binary, npm/Homebrew package, or missing skill package without explicit user approval.

1. **If the driver CLI is missing** (and no local fallback such as `npx playwright cli` applies):
   - Stop Phase 1 cleanly, name the missing CLI and active profile, print the exact CLI + skill install commands from §1, and ask whether the user wants to run them or authorizes you to install them before continuing.
2. **If the driver CLI is installed, but the prerequisite skill is missing**:
   - Report which prerequisite skill(s) are missing, print the exact skill install command(s) from §1, and ask the user whether to install them now.
   - **Profile-specific read-only notes**:
     - For `tauri-macos`, note that the `agent-desktop` CLI ships version-matched docs inside the binary (`agent-desktop skills get desktop` and `agent-desktop skills get platform`) which can serve as a temporary read-only fallback if the user chooses to proceed without installing the skill files right now.
     - For `web-pwa`, note that once `playwright-cli` is installed, running `playwright-cli install --skills=agents -g` (or `--skills` for Claude Code layout) installs the CLI-matched `playwright-cli` skill immediately without cloning GitHub.
     - For `screenshot`, only gate or prompt when the run actually selects the zero-interaction single-screen fallback.

## 4. First-Invocation Version Update Protocol

When the required skill(s) for this run are already installed, update **only** the skill(s) actually being invoked—**once per session on their first invocation**—so Phase 3 runs against current commands and platform workarounds without repeating network calls on later steps:

1. **Target set**: `frontend-live-verify` itself plus the active profile's installed prerequisite skill(s) (`agent-desktop` and `agent-desktop-macos` for `tauri-macos`; `playwright-cli` for `web-pwa`; plus `screenshot` only if single-screen fallback is invoked). Never run bare `npx skills update` across all unrelated skills.
2. **Match each skill's install scope**:
   - **`local-dev` (`sourceType == "local"` in lockfile, e.g., developing inside the skill repository)**: skip remote update cleanly and record `local dev source (remote update skipped)`.
   - **`project-locked` (present in `./skills-lock.json`)**: run `npx skills update <skill...> -p -y`.
   - **`global-locked` (present in `~/.agents/.skill-lock.json`)**: run `npx skills update <skill...> -g -y`.
   - **`cli-managed / untracked` `playwright-cli` skill** (installed by `playwright-cli install --skills`, so absent from `skills-lock`): refresh the skill files to match the installed CLI using the same scope/layout where it lives (e.g., `playwright-cli install --skills=agents -g` for `~/.agents/skills/playwright-cli`, or `playwright-cli install --skills` for `.claude/skills/playwright-cli`). If `playwright-cli` prints a newer CLI version notice, report the optional CLI upgrade command (`npm install -g @playwright/cli@latest` or `brew upgrade playwright-cli`) to the user without silently upgrading global binaries.
   - **`untracked` non-CLI skill**: report that it is untracked in `skills-lock` and show the matching `npx skills add ...` command if the user wants lockfile-managed updates.
3. **Re-read after update**: if an update changed files on disk for any invoked skill (including `frontend-live-verify` itself), re-read that skill's updated `SKILL.md` (and the active profile file if `frontend-live-verify` updated) before proceeding to Phase 2/3 so the active session uses the new instructions.
4. **Resilience and security boundaries**:
   - Bound network wait and never let a slow GitHub clone block verification indefinitely: if offline, timed out, or rate-limited, record `update skipped (offline/timeout; using installed version)` in the Phase 5 report summary and proceed with the installed skill files.
   - If `npx skills update` emits a `skills.sh` security audit warning, stop and show the finding/review link to the user; never suppress it automatically with `--bypass-audit`.
   - Never silently upgrade global CLI binaries (`brew upgrade`, `npm install -g`) during skill updates; only report CLI/skill version drift and ask user approval when a CLI upgrade is needed.

## 5. Optional Downstream Companion Skill Hints (Phase 5 Only)

Downstream redesign skills listed in `references/interactive-and-aesthetic-probes.md` §6 (`prizm-intro`, `frontend-design`, `design-taste-frontend`, `prizmkit-taste-review`) are **not** Phase 1 runtime prerequisites—never block or auto-update them during Phase 1. Only when Phase 5 Section B recommends handing off a structural redesign and a recommended public companion skill is absent locally, append its install hint alongside the handoff note (`npx skills add anthropics/skills --skill frontend-design -g`, `npx skills add Leonxlnx/taste-skill --skill design-taste-frontend -g`).
