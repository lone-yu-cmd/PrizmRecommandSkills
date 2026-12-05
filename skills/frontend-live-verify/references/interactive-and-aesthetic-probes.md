# Interactive, Focus, and Reversible State Probes

Load this reference in Phase 3 alongside `references/visual-audit-checklist.md` to test live behavior beyond passive screen viewing. Passive snapshots miss dead `/` or `@` input triggers, empty onboarding guidance, stuck popovers, broken keyboard focus traps, narrow-window collisions, and locale or theme regressions. Judge the visual quality of captured raw screenshots using `references/visual-audit-checklist.md`.

## 1. Safe Reversible Input and Stress Probes

Before concluding a UI surface works, run non-destructive, reversible probes on every primary input in scope:

1. **Trigger and autocomplete probes**: test prefix triggers inside composers and search bars—such as `/` (checking whether native/built-in commands like `/model`, `/usage`, `/plan`, `/compact` appear alongside user templates rather than an empty state), `@` context/mention pickers, and live search/filter inputs (inspecting snippet formatting for leaked raw Markdown or JSON).
2. **Empty, parameter-driven, and boundary state probes**: observe what a first-time user sees when custom templates, history, or pairings are empty—verify whether the UI provides actionable guidance rather than a dead empty box. On non-production routes driven by query parameters or error/pagination states, use harmless read-only placeholder parameters (such as `?page=999` or `?token=verify-probe`) without submitting forms so client-rendered empty, out-of-range, or recovery states are verified live instead of stopping at the bare entry page.
3. **Extreme-value reversible input stress**: paste or type a bounded long unspaced string (60+ characters) and a mixed CJK + Emoji sample into safe search or composer inputs without submitting, inspect wrapping, horizontal overflow, and caret visibility, then clear the draft completely.

## 2. Overlay, Popover, and Layer-Stacking Probes

1. **Dismissal lifecycles**: open popovers, drawers, and modals via their real triggers; verify a clear close affordance exists and test `Escape` dismissal.
2. **Multi-layer stacking (`z-index`)**: check whether inline popovers remain stuck open behind later modals, or whether nested dialogs, tooltips, and dropdown menus clip behind backdrops or sibling headers.
3. **Background scroll-through**: when a modal or drawer is open over a long scrollable list, confirm scrolling stays confined to the overlay body instead of scrolling the underlying page behind the backdrop.

## 3. Keyboard Navigation and Focus Integrity

1. **Logical `Tab` traversal**: step through primary toolbar, composer, and modal controls with `Tab` / `Shift+Tab` and confirm focus follows visual reading order without skipping interactive controls or landing on hidden elements.
2. **`focus-visible` clarity**: confirm keyboard-focused buttons, tabs, and inputs display a clear focus indicator rather than suppressing outlines with no replacement ring.
3. **Modal focus trap and return**: inside an open modal, confirm `Tab` cycles within the dialog rather than escaping into background controls, and verify closing the modal returns focus to the triggering control instead of dropping focus to the document root.

## 4. Reversible Viewport, Locale, and Theme Probes

Record the exact starting state before toggling any environment or layout setting, capture raw unannotated screenshots during inspection, and restore the initial state before Phase 5 finishes:

1. **Desktop narrow-window / `minWidth` resize**: record original window width and height, resize down to the app's configured `minWidth` or a standard narrow desktop width (such as `900x700`), verify headers, toolbars, modals, and Canvas/terminal redraws, then restore exact original dimensions.
2. **Multi-language / i18n locale toggle**: when the UI exposes a language selector, record the active locale, switch to an alternate locale (for example Chinese to English), inspect button wrapping, badge clipping, and untranslated mixed-language strings, then switch back to the original locale.
3. **Dark and light theme toggle**: when theme switching is supported (via UI toggle or browser color-scheme emulation), inspect core views and modals in both themes against `references/visual-audit-checklist.md` §2, then restore the starting theme.
4. **Loading, offline, and error-recovery states**: where non-destructive toggles exist (such as browser offline emulation), verify offline/disconnected or empty-recovery visuals cleanly and restore online state immediately.
5. **Compound worst-case stress**: when an app combines narrow/`minWidth` bounds with an expanded-copy locale or toggleable banners/secondary bars, inspect at least one combined worst-case state (narrowest width + longest-copy locale + visible banner/collapsible bar) to catch vertical content starvation or bottom-action clipping missed by single-factor checks.
6. **View/mode round-trip continuity**: when a screen switches between alternate representations of the same entity (such as structured/rich view vs raw/code/preview mode), toggle there and back and verify scroll position, active inline action panels, and unsaved draft state do not unexpectedly reset or push active controls offscreen.

## 5. Reversibility and Anti-Damage Contract

- **Never submit or mutate**: never click `Send` / `Submit` / `Save` / `Delete` / `Reset` or press `Enter` on an input probe that dispatches network calls, consumes LLM tokens, or mutates persisted data.
- **Scope close targets narrowly**: never click a close control found via a broad window-wide substring match (such as matching `"关闭"` or `"Close"` globally), because a missing popover close button can accidentally match a tab-close button (`关闭标签页`) and destroy an open user tab. Always scope close actions inside the active dialog container (`--root <dialog_ref>`) or match the exact dialog close button label, or toggle the original opener button.
- **Verify write effects and restore cleanly**: after any `set-value` or `type` probe, inspect `post_state` to confirm the control actually accepted the text (some WebViews ignore headless `AXValue` writes on controlled React `<textarea>` elements; when that occurs, exercise the adjacent toolbar trigger and verify keyboard-trigger logic in Phase 4 source code). Before finishing, confirm every temporary draft is cleared, every opened overlay is closed, and original window dimensions, active locale, and active theme are restored.
- **Detect unexpected mutation on read-only inspection**: compare visible status indicators (and read-only persistence timestamps when applicable) before and after supposedly read-only view/preview toggles; if a read-only view action unexpectedly mutates entity state, record it as a verified defect lead and disclose the observed state shift in Phase 5 rather than running mutating actions to revert it.

## 6. Companion Skill Handoff Matrix

Keep responsibilities separated so verification stays fast and objective while visual redesigns follow proper brand craft:

| Goal | Skill Role | When to Hand Off |
| --- | --- | --- |
| Live bug, UX & aesthetic discovery | `frontend-live-verify` (this skill) | Always first on a running or packaged build; read-only evidence and verified `file:line` diagnosis |
| Product-family brand & UI rules | Brand design system skill (e.g., `prizm-intro`) | When fixing layout/composer/token aesthetics inside an established brand family |
| Distinctive UI redesign craft | `frontend-design` (or `design-taste-frontend` for marketing sites only) | When reshaping visual hierarchy, typography, and proportions; do not apply landing-page hero rules to dense developer workbenches |
| Governed lifecycle UX repair | `prizmkit-taste-review` | When executing a formal PrizmKit requirement stage that permits scoped direct fixes |
