# Interactive Probes and Visual Ergonomics Lens

Load this reference in Phase 3 to go beyond passive screen viewing. Passive snapshots catch static truncation, but they routinely miss dead `/` or `@` input triggers, empty onboarding guidance, stuck inline popovers, cramped composer geometry, and stacked-chrome viewport starvation.

## 1. Safe Reversible Interactive Probes

Before concluding a UI surface works, run non-destructive, reversible probes on every primary input and overlay in scope:

1. **Trigger and autocomplete probes**: test prefix triggers inside composers and search bars—such as `/` (checking whether native/built-in commands like `/model`, `/usage`, `/plan`, `/compact` appear alongside user templates rather than an empty state), `@` context/mention pickers, and live search/filter inputs (inspecting snippet formatting for leaked raw Markdown or JSON).
2. **Overlay and popover lifecycle probes**: open popovers, drawers, and modals via their real triggers; verify a clear close affordance exists, test `Escape` dismissal, and check whether inline popovers remain stuck open behind later modals.
3. **Empty and boundary state probes**: observe what a first-time user sees when custom templates, history, or pairings are empty—verify whether the UI provides actionable guidance rather than a dead empty box.

### Reversibility and Anti-Damage Contract

- **Never submit or mutate**: never click `Send` / `Submit` / `Save` / `Delete` / `Reset` or press `Enter` on an input probe that dispatches network calls, consumes LLM tokens, or mutates persisted data.
- **Scope close targets narrowly**: never click a close control found via a broad window-wide substring match (such as matching `"关闭"` or `"Close"` globally), because a missing popover close button can accidentally match a tab-close button (`关闭标签页`) and destroy an open user tab. Always scope close actions inside the active dialog container (`--root <dialog_ref>`) or match the exact dialog close button label, or toggle the original opener button.
- **Verify write effects and restore cleanly**: after any `set-value` or `type` probe, inspect `post_state` to confirm the control actually accepted the text (some WebViews ignore headless `AXValue` writes on controlled React `<textarea>` elements; when that occurs, exercise the adjacent toolbar trigger and verify keyboard-trigger logic in Phase 4 source code). Always clear every temporary draft and verify the input returns empty before finishing.

## 2. Visual Aesthetics and Layout Ergonomics Lens

Inspect raw unannotated screenshots against project design rules, brand guidelines, and modern application ergonomics—translating every visual critique into an objective, actionable flaw rather than vague taste commentary:

1. **Core workspace viewport ratio**: flag stacked headers, toolbars, undismissable banners, and multi-row composer strips when chrome consumes roughly half or more of a standard desktop viewport and starves the primary content stream.
2. **Unified composer and control geometry**: check whether auxiliary input controls (mention, slash, attachment, voice) sit outside the input box and squeeze the text area narrow, instead of integrating cleanly inside a unified composer container with comfortable typing width and proportional spacing.
3. **Visual hierarchy and surface restraint**: flag border-on-border clutter (every control wrapped in identical heavy boxes), competing solid primary buttons on one screen, awkward dead space inside cards/drawers, or internal system jargon leaking into user chrome (raw sequence numbers, UUIDs, unlocalized runtime errors).
4. **Alignment, truncation, and state coherence**: flag titles crushed on wide screens by `shrink-0` sibling strips, non-sticky modal footers pushing `Save` offscreen, duplicate recovery buttons, and status badges contradicting adjacent preview text or banners.

## 3. Companion Skill Handoff Matrix

Keep responsibilities separated so verification stays fast and objective while visual redesigns follow proper brand craft:

| Goal | Skill Role | When to Hand Off |
| --- | --- | --- |
| Live bug, UX & aesthetic discovery | `frontend-live-verify` (this skill) | Always first on a running or packaged build; read-only evidence and verified `file:line` diagnosis |
| Product-family brand & UI rules | Brand design system skill (e.g., `prizm-intro`) | When fixing layout/composer/token aesthetics inside an established brand family |
| Distinctive UI redesign craft | `frontend-design` (or `design-taste-frontend` for marketing sites only) | When reshaping visual hierarchy, typography, and proportions; do not apply landing-page hero rules to dense developer workbenches |
| Governed lifecycle UX repair | `prizmkit-taste-review` | When executing a formal PrizmKit requirement stage that permits scoped direct fixes |
