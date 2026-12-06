# Truth-Verification Gate

Load this file in Phase 4 before emitting any finding. Every candidate observation collected in Phase 3 starts as an **unverified lead** and must pass all four gates to be promoted into `Confirmed Bugs`.

## Gate 1 — Raw-Image Artifact Elimination

Applies to every visual candidate (overlap, clipping, color inversion, misalignment, missing borders, unreadable contrast).

1. Confirm the observation on a **raw unannotated PNG** captured directly from the target window or viewport.
2. Never promote a visual claim that appears only on an annotated screenshot, a downscaled thumbnail, or a window capture taken while another overlay partially covered the target.
3. Check whether the apparent flaw is an OS-level visual convention (for example macOS overlay scrollbars hidden until scroll, or translucent window vibrancy).
4. **Black-box rendering check (Canvas / WebGL / terminal / chart)**: judge legibility, clipping, and resize redraws directly from raw PNGs and container bounds rather than claiming missing DOM or AX child nodes.
5. **Before/After and prototype parity check**: confirm compared raw captures share matching viewport width/height, theme, locale, and scale factor before attributing spacing or wrapping differences to a visual regression.

If the visual defect disappears on the raw capture, classify the lead as **Rejected (Tool / Capture Artifact)** and record why.

## Gate 2 — Source-Code Attribution

Applies to every structural, interactive, copy, state, and visual candidate.

1. Locate the exact rendering component, stylesheet, i18n catalog entry, or backend state producer (`file:line`).
2. Confirm the defect is caused by shipped code rather than a verification side effect:
   - **Hover / pointer side effect**: check `onMouseEnter` / `:hover` handlers before claiming wrong initial selection (a modal opening under the resting physical cursor fires `mouseenter`).
   - **Color / contrast / QR polarity**: compute WCAG AA contrast ratios from resolved CSS tokens or computed foreground/background RGB values and inspect exact `fill`/polarity in code instead of guessing from compressed pixels.
   - **Duplicate or mis-enabled controls**: inspect the exact JSX conditional predicates (`disabled={...}`, `showX`, `needsY`) and ARIA attributes (`aria-label`, `aria-hidden`, `tabIndex`).
   - **Focus, stacking, and scroll-lock**: inspect `tabIndex`, focus-trap/focus-return handlers, `z-index`/portal layers, and body scroll-lock styles before blaming browser quirks.
   - **Locale and media defects**: inspect i18n catalog keys for missing translations or untranslated fallbacks, and verify image/SVG `src`, aspect constraints, and `viewBox` definitions.
3. Record exact `file:line` citations for every promoted finding so downstream fixes need zero guesswork.
4. **Bounded sibling-pattern sweep**: once Phase 3 + Gate 2 confirms a live finding stems from a systemic frontend pattern (such as low-contrast token misuse, undersized touch targets, missing modal focus traps, unsanitized preview strings, or native control height lock), run one bounded source search across adjacent routes, **same-component sibling data slots/sections** (for example multiple preview or list sections inside the same modal or card sharing a formatting pipeline), sibling blocks, and non-default states to fold matching sites into the same `VER-NNN` entry. Label live-observed sites separately from source-matched sibling sites, and keep the sweep strictly anchored to verified live patterns rather than expanding into an open-ended static code audit (`product-bug-audit`).
5. **Change-focused linkage**: for every `CHG-NNN` item from `references/change-scoping.md`, confirm both that the live UI matches the shipped code change and that any unexpected failure on the changed surface is actually caused by the new code rather than a hover side effect or stale persisted data.

## Gate 3 — Runtime Persistence and Build-Freshness Check

Applies whenever a finding involves displayed history, transcripts, cards, error banners, or cached lists.

1. Inspect the backing local persistence strictly in **read-only mode** (such as `sqlite3` with `mode=ro`, read-only browser Storage/IndexedDB read, or log inspection).
2. Compare record timestamps against the current build or test run timestamp:
   - **Produced by the current build**: keep as an active defect and cite the record ID/timestamp alongside the responsible code path.
   - **Legacy pre-fix data**: check whether current source code has already fixed the producer (for example a parser sanitizer added in a later commit). If current code already fixes it and only old persisted rows still render, classify under **Rejected / Legacy Data** (unless the app is missing a required read-time migration, in which case file the missing migration specifically).
3. Verify action ordering from persisted timestamps before claiming out-of-order rendering (for example repeated user submissions can look out-of-order in a single viewport slice).

## Gate 4 — Specification and Design-Intent Check

Applies to behavioral or policy findings (enabled controls, visible hidden files, kill-switch wording, warning banners).

1. Check host project rules, architecture docs, or adjacent code comments to see whether the observed behavior is an explicit requirement or deliberate trade-off.
2. Examples of deliberate design choices to keep out of `Confirmed Bugs`:
   - Policy kill-switches that remain toggleable even while a cloud relay is offline.
   - Emergency interrupt buttons (such as `Stop` / `Ctrl+C`) kept clickable for hung subprocesses unless explicitly specified as disabled in idle states.
   - Directory browsers intentionally listing dotfiles unless security rules require hiding them.

## Final Adjudication Categories and Severity

Assign each adjudicated lead to exactly one bucket:

- **Confirmed Bug (`VER-NNN`)**: verified by live evidence plus source code (and build-freshness check where persisted data is involved).
  - `Critical`: crash, blank/broken core view, data loss, secret exposure, or blocked primary workflow.
  - `High`: broken interaction, unreachable primary submit/save button (e.g., offscreen non-sticky footer), severe layout collision, corrupted live output, unreadable WCAG AA contrast on primary text or actions, broken modal focus-trap/scroll-lock blocking keyboard users, or contradictory operational status.
  - `Medium`: duplicate controls, major truncation at standard or narrow viewport widths, horizontal overflow on mobile/narrow viewports, multi-locale clipping or mixed-language leaks, broken images or clipped icons/SVGs, missing `focus-visible` indicators, undismissable persistent error banners, or unlocalized raw runtime strings.
  - `Low`: minor copy duplication, version-prefix formatting glitches, or minor visual inconsistency.
- **Polish & Accessibility**: verified real code gaps with low operational risk (such as missing per-row `aria-label` context, unvirtualized long DOM lists, or minor terminology polish).
- **Rejected / Legacy**: disproved leads (tool overlay artifacts, cursor-hover side effects, pre-fix persisted data, or intentional design choices), listed briefly with evidence so the user sees what was already vetted.
- **Needs Manual Verification**: paths blocked by OS-native file pickers, physical mobile QR scanning, or destructive state boundaries that read-only headless runs cannot safely execute.
