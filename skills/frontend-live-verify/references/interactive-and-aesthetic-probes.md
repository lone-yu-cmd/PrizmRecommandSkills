# Surface-Derived Behavioral, Focus, and State Probes

Load this reference in Phase 3 alongside `references/visual-audit-checklist.md`. Derive concrete probes from the **interaction primitives** and **reversible state axes** inventoried in Phase 2 (`references/change-scoping.md` §3)—never treat the illustrative cross-domain seeds below as a closed checklist.

## 1. Lens 2 — Interaction Contract & State Continuity

Ask: *Does every interactive primitive give clear feedback (including empty/first-use states), close cleanly without stacking conflicts, preserve context across round-trips, and stay free of unintended side effects?*

1. **Trigger feedback and empty/first-use guidance**: exercise safe read-only triggers across every primary interactive primitive present on the target—checking that empty states offer actionable guidance rather than dead boxes and that live results/previews format cleanly without raw markup or serialized fragments *(non-exhaustive cross-domain seeds: table filters and sort controls, multi-step wizard next/back transitions, live search/filter previews, or prefix/autocomplete pickers such as `/` or `@` when the app provides them)*.
2. **Overlay, popover, and layer-stacking lifecycles**: open popovers, drawers, menus, and modals via their real triggers; confirm a clear close affordance and `Escape` dismissal, verify `z-index` stacking (inline popovers dismiss cleanly when higher overlays open and menus/tooltips never clip behind backdrops or sibling headers), and check that scrolling inside an open overlay does not scroll the underlying page behind the backdrop.
3. **View/mode round-trip continuity**: when a screen switches between alternate representations or steps of the same entity *(non-exhaustive seeds: structured vs raw/code/preview mode, table filter to detail drawer and back, wizard step forward and back)*, toggle both ways and verify scroll position, active inline action panels, filter state, and unsaved draft continuity do not unexpectedly reset or bury active controls offscreen.

## 2. Lens 3 — Keyboard Navigation & Focus Integrity

Ask: *Without a mouse, do traversal order, focus visibility, and modal focus containment stay predictable?*

1. **Logical `Tab` traversal**: step through primary toolbars, inputs, table rows/controls, and overlays with `Tab` / `Shift+Tab`, confirming focus follows visual reading order without skipping interactive controls or landing on visually hidden elements.
2. **`focus-visible` clarity**: verify keyboard-focused buttons, tabs, links, and inputs show an unmistakable focus indicator rather than suppressing outlines with no replacement ring.
3. **Modal/drawer focus trap and return**: inside an open dialog or drawer, confirm `Tab` cycles within the overlay rather than escaping to background controls, and verify dismissal returns focus to the triggering control rather than dropping focus to the document root.

## 3. Lens 4 — Boundary, Extreme-Value & State-Axis Stress

Ask: *Under extreme input, non-default parameters, narrow viewports, alternate locales/themes, or multi-factor worst-case stacking, does the UI stay operable and legible?*

1. **Extreme-value and parameter-driven read-only probes**: type or paste a bounded extreme string (60+ unspaced characters plus mixed CJK + Emoji) into safe search, filter, or text inputs without submitting—inspecting wrapping, horizontal overflow, and caret visibility—then clear completely. On non-production routes driven by URL query params or pagination/recovery states, render read-only boundary views via harmless placeholder parameters (such as `?page=999` or `?token=verify-probe`) without submitting forms.
2. **Reversible viewport, locale, theme, and async-state toggles**: record exact starting dimensions, locale, and theme before toggling; verify desktop narrow/`minWidth` resize (for example configured `minWidth` or `900x700`), mobile (`390px`) viewport where applicable, i18n locale switching (catching 30%–80% text expansion, wrapped labels, clipped badges, or mixed-language leaks), dark/light theme switching, and non-destructive loading/offline/error-recovery visuals; restore every setting cleanly afterward.
3. **Compound worst-case stress**: when multiple constraints coexist, inspect at least one combined worst-case state (narrowest width + longest-copy locale + visible banner, sticky/bulk-selection bar, or expanded secondary panel) to catch vertical viewport starvation or clipped primary actions that pass single-factor checks.

## 4. Anti-Premature-Stop Gate (Before Leaving Phase 3)

Do not stop merely because the illustrative seeds above passed. Before advancing to Phase 4, review every interaction primitive and state axis inventoried in Phase 2 and ask: *What primary, high-frequency user flow unique to this application was not named in the seeds above?* Exercise at least one such safe, reversible app-specific flow (and verify its raw screenshot and state restoration) before moving to Phase 4.

## 5. Reversibility and Anti-Damage Contract

- **Never submit or mutate (including implicit-submit controls)**: never click explicit write actions (`Send` / `Submit` / `Save` / `Delete` / `Reset`) or press `Enter` on probes that dispatch mutating network calls, consume paid/LLM quota, or modify persisted data. Treat **implicit-submit primitives**—such as quick-prompt/suggested-action chips, one-click retry/regenerate buttons, or instant-apply cards—as mutating until verified read-only (for example filling a draft rather than dispatching immediately) in source code; skip them if unverified.
- **Match click targets strictly across all controls**: never locate click targets via broad window-wide substrings (such as matching `"关闭"`/`"Close"` or partial toolbar words globally), because a loose match can hit a tab-close button (`关闭标签页`) or an implicit-submit chip and mutate or destroy user state. Always match the exact accessible name, verify `role` and container/bounds before clicking, or scope inside the active overlay (`--root <dialog_ref>`).
- **Verify write effects and restore cleanly**: after any `set-value` or `type` probe, inspect `post_state` to confirm the control actually accepted the text (some WebViews ignore headless `AXValue` writes on controlled React `<textarea>` elements; when that occurs, exercise the adjacent toolbar trigger and confirm keyboard-trigger logic in Phase 4 source code). Before finishing, confirm every temporary draft/filter is cleared, every opened overlay is closed, and original window dimensions, locale, and theme are restored.
- **Detect unexpected mutation on read-only inspection**: compare visible status indicators (and read-only persistence timestamps when applicable) before and after supposedly read-only view/preview toggles; if a read-only view action unexpectedly mutates entity state, record it as a verified defect lead and disclose the observed state shift in Phase 5 rather than running mutating actions to revert it.

## 6. Companion Skill Handoff Matrix

Keep responsibilities separated so verification stays fast and objective while visual redesigns follow proper brand craft:

| Goal | Skill Role | When to Hand Off |
| --- | --- | --- |
| Live bug, UX & aesthetic discovery | `frontend-live-verify` (this skill) | Always first on a running or packaged build; read-only evidence and verified `file:line` diagnosis |
| Product-family brand & UI rules | Brand design system skill (e.g., `prizm-intro`) | When fixing layout/composer/token aesthetics inside an established brand family |
| Distinctive UI redesign craft | `frontend-design` (or `design-taste-frontend` for marketing sites only) | When reshaping visual hierarchy, typography, and proportions; do not apply landing-page hero rules to dense developer workbenches |
| Governed lifecycle UX repair | `prizmkit-taste-review` | When executing a formal PrizmKit requirement stage that permits scoped direct fixes |
