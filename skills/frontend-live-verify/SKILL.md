---
name: frontend-live-verify
description: "Run live, read-only runtime frontend verification on a running or packaged app (macOS Tauri v2 WKWebView desktop and Web/PWA, extensible via platform profiles), defaulting to change-focused verification of recent UI diffs plus 1-hop regression with full-app fallback. Combines headless AX/DOM traversal, safe reversible probes (slash/mention/search inputs, popovers, keyboard focus traps, narrow-window resize, i18n locale and dark/light theme toggles), raw unannotated visual audits (project design baseline, WCAG contrast, typography, media/SVG, ergonomics, Canvas/terminal black boxes, before/after or prototype diff), and mandatory source/persistence truth checks. Use to verify UI changes, visual polish, accessibility, responsive/locale/theme parity, or when the user says 「验收打包好的应用」「验收最近改动的界面」「实机走查前端」「检查视觉和对比度」「体验交互和审美」「对比设计稿还原度」. Do not use for static audits (product-bug-audit), fix loops (review-loop), PrizmKit stages (prizmkit-taste-review), or test authoring."
compatibility: "Requires a running or locally launchable UI target, its matching driver CLI and prerequisite driver skill(s) (such as agent-desktop + agent-desktop-macos on macOS desktop, or playwright-cli for Web/PWA, with built-in install guidance and first-invocation skill update in Phase 1), plus read-only access to the target codebase and git history for Phase 2 and Phase 4."
---

# Frontend Live Verify

Verify a running or packaged frontend application through its real rendered UI—prioritizing recently developed features and UI changes plus their 1-hop regression surfaces—combining headless structural snapshots, safe reversible interactive/state probes, and baseline-anchored visual quality audits, then cross-checking every finding against source code and local runtime state.

## Scope and Operating Principles

This skill stays read-only toward source files, build outputs, and persisted user data: it scopes recent UI changes from git or feature context, runs safe reversible live probes, captures temporary raw screenshots, verifies truth against repository code and local persistence in read-only mode, restores drafts and views cleanly, and outputs a graded report. It never edits application code, never silently installs missing CLIs, packages, or skills without user approval (the only permitted preflight write outside OS temp is updating already-installed skill definitions being invoked in the current run once on first invocation per `references/prerequisite-skills.md`), and never submits mutating or destructive actions.

Follow four operating rules throughout every run:

- **Default to change-focused verification with full-app fallback.** When recent feature or UI changes exist (or are named by the user), map and verify every modified UI surface plus 1-hop coupled interactions so nothing shipped in the latest work goes unverified. Fall back to a full-app sweep only when no recent UI changes exist or when the user explicitly requests one.
- **Prefer headless structural inspection over physical cursor input.** Moving the real cursor or activating foreground windows interrupts the user and triggers incidental hover events; keep driver actions headless unless the user explicitly asks for foreground interaction.
- **Derive safe reversible probes from the live UI, and judge visuals only from raw unannotated screenshots.** Passive screen viewing misses real interaction, state-continuity, and geometry flaws; derive probes from the target's actual rendered controls (treating examples as non-exhaustive seeds rather than a closed checklist), never submit mutating actions, and never judge layout from bounding-box overlay images that can shift by titlebar height.
- **Verify every live verdict against code or persistence, and restore the UI cleanly.** Live anomalies can stem from old pre-fix rows in local storage, resting-cursor hover events, or OS conventions. Redact observed secrets (`[REDACTED:<type>]`), clear every temporary draft, close only overlays opened during inspection (never click tab-close buttons), and restore original window dimensions, locale, and theme cleanly.

## Six-Phase Verification Pipeline

### Phase 0 — Classify App Shape and Load One Profile

Inspect repository manifests (such as desktop shell configs, package manifests, or build files) to identify the target's rendering engine, runtime mode (packaged bundle vs dev server), and multi-process structure (such as bundled sidecars).

1. Read `references/app-routing-matrix.md` to map the rendering channel to its primary driver and fallback rules.
2. Load only the single matching profile under `references/profiles/` (`references/profiles/tauri-macos.md` or `references/profiles/web-pwa.md`).
3. If the target uses a platform without an authored profile yet (such as Electron, Windows/Linux native, or iOS/Android), report the gap explicitly, offer a safe read-only fallback if available, and point to `references/profiles/_template.md` rather than inventing untested CLI commands.

### Phase 1 — Preflight Prerequisite Skills, Environment, and Target Lock

Read `references/prerequisite-skills.md` and run the selected profile's preflight checks before interacting with the target app:

1. **Prerequisite skill & driver CLI check (guide on miss)**: verify both the active profile's prerequisite skill(s) and driver CLI are installed. If either is missing, stop before Phase 2, display the exact install commands from `references/prerequisite-skills.md`, and ask the user for approval before installing (never silently install missing CLIs, packages, or skills).
2. **First-invocation skill version update**: once per session on first use, update only the already-installed skill(s) actually invoked in this run (`frontend-live-verify` itself plus the active profile's prerequisite skill(s), and `screenshot` only when single-screen fallback is invoked) to their latest version, matching each skill's install scope (`skills-lock` project/global vs CLI-managed) and skipping local dev checkouts. If any invoked skill changed on disk, re-read its updated `SKILL.md` (and active profile if `frontend-live-verify` changed) before continuing; if offline or timed out, log a warning and continue with the installed version.
3. **Driver version, OS permissions, build freshness, and target handle lock**: verify driver CLI version, required OS permissions (for example macOS Accessibility and Screen Recording—if missing, stop and give the exact System Settings path; never bypass or spoof OS permission checks), and exact target handle lock (window ID, PID, or reachable non-production URL) so multi-process or sidecar bundles do not cause ambiguous-target failures. When verifying a packaged bundle or static preview in `change-focused` mode, compare the running binary or `dist/` build timestamp against the commits or diffs under verification; if the running target is older than the inspected changes, stop before Phase 2, disclose any active child/sidecar processes, and ask the user whether to rebuild/restart or switch to a live dev server rather than auditing a stale build.

### Phase 2 — Scope Changes and Derive Live Verification Map

Read `references/change-scoping.md` to choose `change-focused` vs `full-app` mode and derive a target-specific verification map before clicking anything:

1. **In `change-focused` mode**: discover recent UI changes in priority order (user-named feature/range, then uncommitted plus branch diff, then recent UI commits or feature plans), build an executable `CHG-NNN` checklist covering every direct UI change plus its 1-hop coupled regression surfaces, and explicitly account for any non-UI or unreachable changes so zero edits are silently skipped.
2. **In `full-app` mode**: take an initial structural snapshot and enumerate the primary safe views, routes, tabs, drawers, and modals.
3. **Derive live primitives and state axes (both modes)**: inventory the **interaction primitives** actually rendered on the target (inputs, filters/tables, forms/wizards, overlays, mode switches, embedded canvases) and the **reversible state axes** it exposes (viewport bounds, locale, theme, empty/query/offline states, collapsible bars) so Phase 3 tests what this app actually has rather than forcing a fixed feature checklist.
4. **Load project visual baseline and enforce exclusions**: load repository design rules, theme tokens, brand guidance, or user-supplied prototypes/screenshots as the Phase 3 bar; never click controls that delete data, close user tabs, reset identity, clear history, submit payments, send real messages/emails, overwrite credentials, or flip irreversible host policies.

### Phase 3 — Surface-Derived Probing and Visual Audit (6 Orthogonal Lenses)

Read `references/interactive-and-aesthetic-probes.md` and `references/visual-audit-checklist.md` to interrogate every Phase 2 target across three complementary layers using the six orthogonal failure lenses (**Geometry/Containment**, **Interaction/State Continuity**, **Keyboard/Semantic A11y**, **Boundary/State-Axis Stress**, **Multi-Environment Parity**, and **Visual Hierarchy/Restraint**—treating all listed examples as non-exhaustive cross-domain seeds):

1. **Structural layer:** capture the accessibility or DOM snapshot with element bounds where supported. Verify each `CHG-NNN` expectation and inspect layout bounds, offscreen actions, focusability, accessible labels, and status coherence (without mistaking sparse Canvas, WebGL, or terminal subtrees for missing UI).
2. **Surface-derived behavioral and state probes:** exercise safe reversible probes derived from Phase 2's actual interaction primitives and state axes (trigger feedback, overlay stacking and scroll-through, mode round-trips, keyboard focus traps, bounded extreme/placeholder inputs, narrow/locale/theme/compound worst-case states) without submitting or mutating, and run the **Anti-Premature-Stop check** before leaving Phase 3.
3. **Visual quality audit:** capture raw unannotated screenshots (stored in the OS temp directory) across visited routes, modals, and popovers; evaluate against the Phase 2 visual baseline across viewport ratio, geometry/overlay collision, WCAG AA contrast (including alpha compositing and dynamic colors), typography/media/SVG parity, visual hierarchy and restraint, and black-box surface legibility.

### Phase 4 — Mandatory Truth-Verification Gate

Read `references/truth-verification-gate.md` and adjudicate every `CHG-NNN` outcome, interactive finding, and visual critique from Phase 3 before writing the report:

1. **Raw-image check:** verify visual, Canvas/terminal redraw, and before/after or prototype claims on clean unannotated captures at matching viewports.
2. **Source-code check:** open the exact UI component, style/token definition, i18n catalog, or backend handler (`file:line`) to confirm contrast ratios, focus/stacking logic, and root cause while ruling out hover/focus side effects; when a live finding confirms a systemic pattern, run one bounded sibling-pattern sweep and fold matching sites into the same `VER-NNN`.
3. **Persistence freshness check:** read local storage or databases strictly read-only to confirm whether displayed anomalies came from the current build or from stale pre-fix rows.
4. **Convention check:** verify against project design rules and OS-native behavior (such as macOS overlay scrollbars or intentional policy toggles) before classifying a finding.

### Phase 5 — Restore UI and Emit Graded Report

1. Clear all temporary input drafts, restore original window dimensions, locale, and theme, close every modal/drawer/popover opened during Phase 3 (using scoped dialog close targets), and return to the starting view.
2. Read `references/report-template.md` and deliver the final report directly in chat (do not write files unless the user explicitly asks to save the report).
3. Include the Summary (with `Visual Baseline & Matrix` and `Driver, Skills & Permissions`), Change Verification Matrix (for `change-focused` runs), Confirmed Bugs, UX / Visual Ergonomics & Accessibility (with companion skill handoff notes when structural redesign is warranted), Rejected Candidates / Legacy Data, and Needs Manual Verification.

## Concise Worked Example

Input: `"刚做完斜杠输入和账号弹窗改动并打了 macOS Tauri 包，帮我实机体验交互和视觉审美，核对源码列出问题，别动我鼠标也别改代码。"`

Expected run behavior:
- Phase 0–1 detects macOS Tauri v2 (`WKWebView`) with a bundled sidecar, loads `references/profiles/tauri-macos.md` and `references/prerequisite-skills.md`, verifies `agent-desktop` CLI + `agent-desktop`/`agent-desktop-macos` skills (updating already-installed invoked skills once on first use), checks `agent-desktop status`, and locks `window-id` via `list-windows`.
- Phase 2 loads `references/change-scoping.md`, inventories the target's rendered interaction primitives and state axes, scopes recent UI diffs into `CHG-001` (Composer `/` guidance + 1-hop popover close) and `CHG-002` (Account modal + 1-hop topbar trigger), and tags a backend-only file as `Non-UI`.
- Phase 3–4 runs headless structural snapshots with element bounds, derived safe `/` and search probes plus an anti-premature-stop check, and raw 2x PNG captures via `screenshot --window-id`, confirming missing native CLI `/` command guidance, a cramped side-button composer squeezing the textarea, and an offscreen Save footer (`ModalDialog.tsx`), while rejecting a mouse-hover selection and stale pre-fix SQLite rows.
- Phase 5 clears drafts, restores the starting view, and outputs the report from `references/report-template.md` with companion skill handoff notes (`prizm-intro` / `frontend-design`) for composer redesign.

## Bundled Resources

- `references/app-routing-matrix.md` — cross-platform rendering-channel routing table, fallback paths, and disallowed visual-overlay patterns. Load in Phase 0.
- `references/prerequisite-skills.md` — active-profile prerequisite skill & CLI matrix, read-only availability detection, missing-dependency installation guidance, and once-per-session first-invocation skill update protocol. Load in Phase 1 before running profile preflight commands.
- `references/profiles/tauri-macos.md` — Wave 1 operational playbook for macOS Tauri v2 (`WKWebView`) desktop bundles with optional sidecars. Load in Phase 0 when targeting Tauri on macOS.
- `references/profiles/web-pwa.md` — Wave 1 operational playbook for Web and Mobile PWA targets via `playwright-cli`. Load in Phase 0 when targeting browser/PWA apps.
- `references/profiles/_template.md` — extension template for authoring future platform profiles (Electron, Windows/Linux desktop, iOS/Android). Reference only when an unsupported platform is encountered or extended.
- `references/change-scoping.md` — dual-mode selection (`change-focused` vs `full-app`), ordered git/feature discovery, live interaction-primitive and state-axis derivation, `CHG-NNN` + 1-hop regression mapping, and coverage accounting. Load in Phase 2.
- `references/interactive-and-aesthetic-probes.md` — surface-derived behavioral, focus, and state-axis probing (Lenses 2–4 with cross-domain non-exhaustive seeds), anti-premature-stop check, anti-damage/restoration contract, and companion skill handoff matrix. Load in Phase 3 for live behavioral probing.
- `references/visual-audit-checklist.md` — baseline-anchored visual and structural lenses (Lenses 1, 3/5, and 6: geometry/containment/overlay collision, WCAG AA alpha-composited contrast, typography/media/i18n/theme parity, visual restraint, black-box Canvas/terminal surfaces, and prototype comparison). Load in Phase 3 for visual inspection.
- `references/truth-verification-gate.md` — four-gate false-positive elimination protocol and severity rubric. Load in Phase 4.
- `references/report-template.md` — mandatory output contract (Change Verification Matrix plus four graded sections) for Phase 5 delivery. Load in Phase 5.
