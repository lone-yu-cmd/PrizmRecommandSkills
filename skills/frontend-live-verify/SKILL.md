---
name: frontend-live-verify
description: "Run live, read-only runtime frontend verification on a running or packaged application (starting with macOS Tauri v2 WKWebView desktop apps and Web/PWA, extensible via per-platform profiles), defaulting to change-focused verification around recent features and UI changes (plus 1-hop regression) with automatic fallback to full-app sweeps, combining headless accessibility or DOM inspection, raw unannotated screenshots, and mandatory source-code and runtime-data truth verification. Use whenever the user asks to verify recent UI changes, check a packaged or running app, validate newly built features on screen, or says 「验收打包好的应用」「验收最近改动的界面」「实机走查前端」「看看运行中的界面有没有 bug」「验证刚打的包」「verify recent UI changes」, even without naming a driver tool. Do not use for static-only codebase audits (use product-bug-audit), code-diff fix loops (use review-loop), PrizmKit artifact stages (use prizmkit-taste-review), or test authoring."
compatibility: "Requires a running or locally launchable UI target and its matching driver CLI (such as agent-desktop on macOS desktop or playwright-cli for Web/PWA), plus read-only access to the target codebase and git history for Phase 2 and Phase 4."
---

# Frontend Live Verify

Verify a running or packaged frontend application through its real rendered UI—prioritizing recently developed features and UI changes plus their 1-hop regression surfaces—then cross-check every candidate issue against source code and local runtime state so the report contains only trustworthy, reproducible verdicts.

## Scope and Operating Principles

This skill stays read-only toward source files, build outputs, and user data: it scopes recent UI changes from git or feature context, inspects live surfaces, captures temporary raw screenshots, reads repository code and local persistence in read-only mode to verify truth, restores the UI to its starting view, and outputs a graded verification report. It never edits application code, never auto-installs packages without approval, and never triggers destructive or external-effect actions.

Follow four operating rules throughout every run:

- **Default to change-focused verification with full-app fallback.** When recent feature or UI changes exist (or are named by the user), map and verify every modified UI surface plus 1-hop coupled interactions so nothing shipped in the latest work goes unverified. Fall back to a full-app sweep only when no recent UI changes exist or when the user explicitly requests one.
- **Prefer headless structural inspection over physical cursor input.** Moving the real cursor or activating foreground windows interrupts the user and triggers incidental hover events; keep driver actions headless unless the user explicitly asks for foreground interaction.
- **Judge visuals only from raw unannotated screenshots.** Tools that draw bounding boxes onto screenshots can shift overlays by titlebar height or paint offscreen controls over headers, creating false overlap bugs. Always inspect clean raw captures.
- **Verify every live verdict against code or persistence, and leave the app clean.** Live anomalies can stem from old pre-fix rows in local storage, resting-cursor hover events, or OS conventions. Redact observed secrets (`[REDACTED:<type>]`) and close every overlay opened during inspection.

## Six-Phase Verification Pipeline

### Phase 0 — Classify App Shape and Load One Profile

Inspect repository manifests (such as desktop shell configs, package manifests, or build files) to identify the target's rendering engine, runtime mode (packaged bundle vs dev server), and multi-process structure (such as bundled sidecars).

1. Read `references/app-routing-matrix.md` to map the rendering channel to its primary driver and fallback rules.
2. Load only the single matching profile under `references/profiles/` (`references/profiles/tauri-macos.md` or `references/profiles/web-pwa.md`).
3. If the target uses a platform without an authored profile yet (such as Electron, Windows/Linux native, or iOS/Android), report the gap explicitly, offer a safe read-only fallback if available, and point to `references/profiles/_template.md` rather than inventing untested CLI commands.

### Phase 1 — Preflight Environment and Target Lock

Run the preflight commands defined in the selected profile to verify:

- Driver CLI availability and version.
- Required OS permissions (for example macOS Accessibility and Screen Recording). If a permission is missing, stop and give the user the exact System Settings path; never attempt to bypass or spoof OS permission checks.
- Target liveness and exact handle lock (window ID, PID, or reachable non-production URL) so multi-process or sidecar bundles do not cause ambiguous-target failures.

### Phase 2 — Scope Recent UI Changes and Map Safe Surfaces

Read `references/change-scoping.md` to choose `change-focused` vs `full-app` mode and construct the verification plan before clicking anything:

1. **In `change-focused` mode**: discover recent UI changes in priority order (user-named feature/range, then uncommitted plus branch diff, then recent UI commits or feature plans), build an executable `CHG-NNN` checklist covering every direct UI change plus its 1-hop coupled regression surfaces, and explicitly account for any non-UI or unreachable changes so zero edits are silently skipped.
2. **In `full-app` mode**: take an initial structural snapshot and enumerate the primary safe views, tabs, drawers, and modals.
3. **Explicit exclusions (both modes)**: never click controls that delete data, reset identity, clear history, submit payments, send real messages/emails, overwrite credentials, or flip irreversible host policies.

### Phase 3 — Dual-Channel Evidence Capture

Walk every item on the Phase 2 checklist in order using two complementary channels:

1. **Structural channel first:** capture the accessibility or DOM snapshot. Verify each `CHG-NNN` expectation and record element/ref count, offscreen primary actions (such as non-sticky Save buttons), duplicate or mis-enabled controls, repeated ambiguous labels, error banners, and status-vs-text contradictions.
2. **Visual channel second:** capture a raw unannotated screenshot of every changed view, key modal, and any surface showing layout risk. Read each PNG directly to check truncation, clipping, overlap, alignment, and contrast.

Keep temporary screenshots in the OS temp directory (never inside the target repository).

### Phase 4 — Mandatory Truth-Verification Gate

Read `references/truth-verification-gate.md` and adjudicate every `CHG-NNN` outcome and candidate defect from Phase 3 before writing the report:

1. **Raw-image check:** verify visual claims on a clean unannotated capture.
2. **Source-code check:** open the exact UI component, style, or backend handler (`file:line`) to confirm the mechanism and rule out hover/focus side effects.
3. **Persistence freshness check:** read local storage or databases strictly read-only to confirm whether displayed anomalies came from the current build or from stale pre-fix rows.
4. **Convention check:** verify against project rules and OS-native behavior (such as macOS overlay scrollbars or intentional policy toggles) before calling a behavior a bug.

### Phase 5 — Restore UI and Emit Graded Report

1. Close every modal or drawer opened during Phase 3 and navigate back to the starting view.
2. Read `references/report-template.md` and deliver the final report directly in chat (do not write files unless the user explicitly asks to save the report).
3. Include the Change Verification Matrix (for `change-focused` runs) alongside Confirmed Bugs, Polish and Accessibility, Rejected Candidates / Legacy Data, and Needs Manual Verification, with exact evidence paths and `file:line` citations.

## Concise Worked Example

Input: `"刚做完账号弹窗和文件抽屉的新改动并重新打了 macOS Tauri 包，帮我实机验收一下本次所有界面变更，别动我鼠标，也别改代码。"`

Expected run behavior:
- Phase 0–1 detects macOS Tauri v2 (`WKWebView`) with a bundled sidecar, loads `references/profiles/tauri-macos.md`, checks `agent-desktop status`, and locks `window-id` via `list-windows`.
- Phase 2 loads `references/change-scoping.md`, reads recent branch/workspace UI diffs, builds `CHG-001` (Account modal + 1-hop topbar trigger/close) and `CHG-002` (Files drawer + 1-hop Escape dismissal), and tags a backend-only diff file as `Non-UI`.
- Phase 3–4 walks each target headlessly via `agent-desktop`, captures raw 2x PNGs via `screenshot --window-id`, confirms an offscreen Save footer (`ModalDialog.tsx`) as `CHG-001 FAIL (VER-001)`, marks `CHG-002 PASS`, and rejects a mouse-hover artifact plus stale pre-fix SQLite rows.
- Phase 5 returns to the starting view and outputs the Change Verification Matrix plus all four report sections from `references/report-template.md`.

## Bundled Resources

- `references/app-routing-matrix.md` — cross-platform rendering-channel routing table, fallback paths, and disallowed visual-overlay patterns. Load in Phase 0.
- `references/profiles/tauri-macos.md` — Wave 1 operational playbook for macOS Tauri v2 (`WKWebView`) desktop bundles with optional sidecars. Load in Phase 0 when targeting Tauri on macOS.
- `references/profiles/web-pwa.md` — Wave 1 operational playbook for Web and Mobile PWA targets via `playwright-cli`. Load in Phase 0 when targeting browser/PWA apps.
- `references/profiles/_template.md` — extension template for authoring future platform profiles (Electron, Windows/Linux desktop, iOS/Android). Reference only when an unsupported platform is encountered or extended.
- `references/change-scoping.md` — dual-mode selection (`change-focused` vs `full-app`), ordered git/feature change discovery, `CHG-NNN` + 1-hop regression mapping, and coverage accounting. Load in Phase 2.
- `references/truth-verification-gate.md` — four-gate false-positive elimination protocol and severity rubric. Load in Phase 4.
- `references/report-template.md` — mandatory output contract (Change Verification Matrix plus four graded sections) for Phase 5 delivery. Load in Phase 5.
