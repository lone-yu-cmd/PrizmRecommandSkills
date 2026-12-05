# Verification Report Template

Load this template in Phase 5 and deliver the report directly in the conversation (write a file only if the user explicitly asks). Match the user's language for narrative prose while keeping IDs, severities, and `file:line` citations exact.

```markdown
# Frontend Live Verification Report

## Summary
- Target: <App name and build/runtime mode>
- Mode & Change Scope: <change-focused (<source and commit/feature window>) | full-app>
- Profile: <references/profiles/<name>.md>
- Driver & Permissions: <CLI version; permissions state; headless/viewport mode>
- Surfaces Inspected: <comma-separated list of views, modals, drawers, and tabs walked>
- Adjudication Totals: Changes <N> (Pass <N> / Fail <N> / Manual <N> / Non-UI <N>) · Confirmed Bugs <N> (Critical <N> / High <N> / Medium <N> / Low <N>) · Polish/A11y <N> · Rejected/Legacy <N>

## Change Verification Matrix

| Change / Feature | Surface & 1-Hop Scope | Verdict & Evidence |
| --- | --- | --- |
| CHG-001 · <Short title> | <Direct view/control + 1-hop entry/close regression> | PASS / FAIL (VER-001) / Needs Manual / Non-UI · <raw PNG or snapshot + `file:line`> |

## A. Confirmed Bugs

| ID | Severity & Surface | Finding, Runtime Evidence & Source Root Cause |
| --- | --- | --- |
| VER-001 | High · <View/Modal> | **Symptom:** <what was observed on raw screenshot or AX/DOM tree>. **Evidence:** <raw PNG path or snapshot state>. **Source:** `path/to/file.tsx:L10-L20` (<brief root cause>). |

## B. Polish & Accessibility

- **<Surface> — <Short title>**: <concise description> (`path/to/file.tsx:L10-L20`).

## C. Rejected Candidates & Legacy Data

| Candidate | Disposition | Verification Basis |
| --- | --- | --- |
| <Initial suspicion> | Rejected (Tool Artifact / Hover Side Effect / Legacy Data / Intentional Design) | <exact raw screenshot, SQLite/storage timestamp, or `file:line` proof> |

## D. Needs Manual Verification

- **<Item>**: <why headless/read-only verification cannot close it and the exact manual check step>.

## Coverage & Not Checked
- **Restored state**: <confirm overlays closed and window returned to starting view>.
- **Not checked**: <destructive actions skipped, non-UI files noted in matrix, uninspected platforms/viewports, or skipped live mutations>.
```

## Redaction & Formatting Rules

1. Never include raw API keys, auth tokens, session cookies, or private credentials anywhere in the report; replace with `[REDACTED:<type>]`.
2. Keep tables to 3 columns so narrow terminal and mobile renderers preserve readability.
3. Omit empty tables by writing one concise line (for example `None observed.`) rather than padding with filler rows; omit `Change Verification Matrix` only in `full-app` mode.
4. Keep every Confirmed Bug actionable for downstream tracking (such as `/bug-planner` or direct repair) by always pairing the live symptom with its verified `file:line` location and, when applicable, its `CHG-NNN` reference.
