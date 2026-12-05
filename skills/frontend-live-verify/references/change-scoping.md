# Change Scoping and Live Surface Derivation

Load this file in Phase 2 to choose `change-focused` vs `full-app` mode, derive what this specific application actually renders, and produce a leak-proof verification map before clicking anything.

## 1. Dual-Mode Selection (Auto Change-Focused Default)

Select the verification mode before interacting with the live UI:

- **`change-focused` (default when recent UI changes exist)**: activated automatically whenever the user names a feature, PR, spec, or commit range, or when read-only git inspection finds recent frontend/UI changes in the workspace or branch. Focuses verification on every modified UI surface plus its 1-hop coupled regression surfaces.
- **`full-app`**: activated when the user explicitly requests a full-package or whole-app walkthrough (for example "整包全量走查" or "sweep every page"), or when no recent frontend/UI changes are detected in the workspace or recent commit window.

State the chosen mode and exact inspected change window in the final report summary.

## 2. Ordered Change-Discovery Hierarchy (Read-Only)

Discover changed files strictly in priority order and stop widening once a clear target set is established:

1. **User-specified scope (highest priority)**: explicit feature name, spec/plan reference, PR/issue ID, or commit range (`git diff --name-status <base>..<head>`).
2. **Active workspace and branch delta**: uncommitted tracked/untracked UI files (`git status --short`, `git diff`) combined with branch commits ahead of the default base branch (`git log <base>..HEAD --name-status`).
3. **Recent merged commits or plan records (fallback on a clean default branch)**: inspect the most recent feature/fix commits touching UI files (`git log -n 10 --name-status`) or recent feature/spec summaries when present, explicitly stating the chosen commit range so scope stays transparent.

Filter for frontend-implicated paths: UI components, pages/views, routes, modals/drawers, stylesheets/tokens, client stores/transports, i18n locale catalogs, and desktop shell or PWA wrapper configs.

## 3. Live Surface Derivation (Primitives & State Axes)

In **both** `change-focused` and `full-app` modes, derive Phase 3 probes from what the running application actually renders rather than forcing a static product checklist:

1. **Inventory rendered interaction primitives**: inspect the initial structural snapshot, routes/navigation, and changed components to list every interactive primitive present in scope (for example: text/search/command inputs, filterable/sortable tables or lists, bulk-selection toolbars, multi-step forms/wizards, popovers/drawers/modals, view/mode toggles, or embedded canvases/terminals/media). Probe what exists on this target; never force checks for absent patterns.
2. **Inventory reversible state axes**: record every non-destructive environment or layout dimension exposed by this app (narrow/`minWidth` or mobile viewport, i18n locale switch, dark/light theme, empty/loading/offline or query-parameter states, collapsible banners/panels/toolbars) and schedule at least one **compound worst-case** combination when multiple axes apply.
3. **Interrogate via orthogonal lenses**: pair each inventoried primitive and state axis with the six failure lenses in `references/interactive-and-aesthetic-probes.md` and `references/visual-audit-checklist.md` to generate concrete, target-specific verification hypotheses.

## 4. Mapping Changes to an Executable Checklist (`CHG-NNN`)

Group related file edits into concrete user-facing verification items (`CHG-001`, `CHG-002`, ...) before running Phase 3. Each item records:

- **Changed files / feature**: exact paths or feature title.
- **Direct target surface, entry trigger & primitives**: which screen, route, tab, drawer, modal, or interaction primitive renders the change and how to reach it safely.
- **Expected live behavior**: visible copy, layout, state badge, disabled guard, or interaction outcome that proves the change works.
- **1-hop coupled regression surfaces**: adjacent surfaces directly connected to the change that must also be checked—such as the parent toolbar/button that opens a modified modal, `Escape`/backdrop dismissal after editing a dialog, sibling tabs or status cards reading the same store slice, or locale/viewport parity when labels or layout change.

## 5. Coverage Accounting and Leak Prevention

Every changed item discovered in §2 must land in one explicit bucket—never silently drop a modified file:

- **Direct UI Change (`CHG-NNN`)**: inspected live in Phase 3 and adjudicated in Phase 4.
- **1-Hop Regression Surface**: paired directly onto its parent `CHG-NNN` entry and checked during the same walkthrough.
- **Backend / Non-UI Change**: if a diff file has no direct rendered UI surface, check whether it affects an observable UI contract (such as an error badge, milestone string, or API payload rendered on screen). If it has no live visual trigger, mark it `Non-UI (Skipped with reason)` in the Change Verification Matrix.
- **Unreachable / Mutating-Only Trigger**: if verifying a UI change requires destructive deletion, real payment submission, or an OS-native dialog that headless read-only runs cannot trigger safely, mark it `Needs Manual` and list the exact manual verification step under Section D of the report.

## 6. Per-Change Verdict Codes

After Phase 4 truth verification, assign every `CHG-NNN` row one status:

- **`PASS`**: live structural and raw visual evidence match expected behavior and align with inspected source code.
- **`FAIL (VER-NNN)`**: live evidence plus Phase 4 source/persistence verification confirmed a defect linked to `VER-NNN`.
- **`Needs Manual`**: could not be triggered safely in headless read-only mode; concrete manual check provided.
- **`Non-UI`**: no direct rendered UI surface in this target; reason documented.
