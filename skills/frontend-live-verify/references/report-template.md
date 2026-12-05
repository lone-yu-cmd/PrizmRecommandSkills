# Verification Report Template

Load this template in Phase 5 and deliver the report directly in the conversation (write a file only if the user explicitly asks). Match the user's language for narrative prose while keeping IDs, severities, and `file:line` citations exact.

```markdown
# Frontend Live Verification Report

## Summary
- Target: <App name and build/runtime mode>
- Mode & Change Scope: <change-focused (<source and commit/feature window>) | full-app>
- Profile: <references/profiles/<name>.md>
- Driver, Skills & Permissions: <CLI version; invoked skills status (updated / up-to-date / local dev / offline fallback); permissions state; headless/viewport mode>
- Visual Baseline & Matrix: <design rules/tokens or prototype baseline used; viewports, locales, and themes verified>
- Surfaces & Probes Executed: <views/modals/tabs walked; reversible input, focus, resize, locale, and theme probes tested and restored>
- Adjudication Totals: Changes <N> (Pass <N> / Fail <N> / Manual <N> / Non-UI <N>) · Confirmed Bugs <N> (Critical <N> / High <N> / Medium <N> / Low <N>) · UX/Ergonomics/A11y <N> · Rejected/Legacy <N>

## Change Verification Matrix

| Change / Feature | Surface & 1-Hop Scope | Verdict & Evidence |
| --- | --- | --- |
| CHG-001 · <Short title> | <Direct view/control + 1-hop entry/close regression> | PASS / FAIL (VER-001) / Needs Manual / Non-UI · <raw PNG, before/after or prototype diff, or snapshot + `file:line`> |

## A. Confirmed Bugs

| ID | Severity & Surface | Finding, Runtime Evidence & Source Root Cause |
| --- | --- | --- |
| VER-001 | High · <View/Modal> | **Symptom:** <what was observed on raw screenshot, interactive probe, or AX/DOM tree>. **Evidence:** <raw PNG path or probe state>. **Source:** `path/to/file.tsx:L10-L20` (<brief root cause>). |

## B. UX, Visual Ergonomics & Accessibility

- **<Surface> — <Short title>**: <concrete contrast, typography, media/SVG, layout/composer geometry, responsive/i18n/theme parity, keyboard focus, Canvas legibility, or interactive guidance issue + actionable direction> (`path/to/file.tsx:L10-L20`).
- **Companion Skill Handoff** *(only when structural visual/UX redesign is recommended)*: <concise routing note, e.g., `prizm-intro` + `frontend-design` for brand-aligned composer/workbench redesign>.

## C. Rejected Candidates & Legacy Data

| Candidate | Disposition | Verification Basis |
| --- | --- | --- |
| <Initial suspicion> | Rejected (Tool Artifact / Hover Side Effect / Legacy Data / Intentional Design) | <exact raw screenshot, SQLite/storage timestamp, or `file:line` proof> |

## D. Needs Manual Verification

- **<Item>**: <why headless/read-only verification cannot close it and the exact manual check step>.

## Coverage & Not Checked
- **Restored state**: <confirm temporary drafts cleared, opened overlays closed without touching user tabs, original window dimensions, locale, and theme restored, and app returned to starting view>.
- **Not checked**: <destructive actions skipped, non-UI files noted in matrix, uninspected platforms/viewports, or skipped live mutations>.
```

## Redaction & Formatting Rules

1. Never include raw API keys, auth tokens, session cookies, or private credentials anywhere in the report; replace with `[REDACTED:<type>]`.
2. Keep tables to 3 columns so narrow terminal and mobile renderers preserve readability.
3. Omit empty tables by writing one concise line (for example `None observed.`) rather than padding with filler rows; omit `Change Verification Matrix` only in `full-app` mode.
4. Keep every Confirmed Bug and UX/Ergonomics item actionable for downstream planning or redesign by pairing live evidence with exact `file:line` locations and, when applicable, `CHG-NNN` references.
