# Visual and Structural Audit Lenses

Load this reference in Phase 3 alongside `references/interactive-and-aesthetic-probes.md` to evaluate raw unannotated screenshots, driver-reported bounds/boxes, and rendered polish against the project's own baseline. Examples in parentheses are **non-exhaustive cross-domain seeds**—derive exact checks from the target UI's actual layout and controls.

## 1. Project Visual Baseline Discovery

Establish the target project's own visual standard before judging aesthetics so findings stay objective rather than imposing an unrelated house style:

1. Check the repository for frontend design rules, design-system tokens/CSS variables, brand skills, or component style guides (for example `AGENTS.md`, theme token files, or `.prizmkit/rules/frontend-rules.md`).
2. When the user supplies a reference design prototype or pre-change baseline screenshots, record them as the comparison bar (see §6).
3. When no house design guide exists, fall back to neutral web/desktop usability and WCAG AA baselines without fabricating brand preferences.

## 2. Lens 1 — Geometry, Containment & Overlay Clearance

Ask: *Across every visited route, opened overlay, and narrow/compound viewport, do primary content areas and controls stay unstarved, unclipped, aligned, and free of collisions?*

- **Per-route and per-overlay probe reuse**: run baseline layout, overflow, WCAG contrast (including `rgba` alpha compositing and inline/dynamic colors), collision, and control-height checks across **every** visited route and **every** opened modal or drawer—never sample only the landing screen.
- **Core viewport ratio**: flag stacked headers, toolbars, or persistent banners when chrome consumes roughly half or more of a standard viewport and starves the primary content stream.
- **Proportional control geometry & alignment**: flag auxiliary controls squeezing core inputs or data views (rather than integrating cleanly inside a unified container), sibling strips crushing titles/headings, and non-sticky modal/drawer footers pushing primary actions offscreen *(non-exhaustive seeds: embedded vs side-squeezed input toolbars, multi-row filter headers, unpinned Save/Apply footers)*.
- **Bounds, clipping, collision & touch-target integrity**: check narrow/`minWidth` desktop and mobile (`390px`) viewports for horizontal overflow (`scrollWidth > clientWidth`), clipped sticky/bulk/tool bars, non-backdrop floating controls (`fixed`/`sticky`/`absolute` toolbars, FABs, minimaps, floating selection bars) colliding with underlying headings, badges, or first-row content, safe-area clipping, and undersized touch targets below `44x44px`. Verify edge clipping, overlay collisions, and control heights against driver-reported element bounds/boxes when available rather than relying on visual glance alone.

## 3. Lens 3 & Lens 5 — Contrast, Typography, Media & Multi-Environment Parity

Ask: *Do color contrast, typography, media/SVGs, and semantic labels stay legible and consistent across themes, locales, and screen densities?*

- **WCAG AA contrast (alpha-composited & dynamic)**: verify normal body text meets `>= 4.5:1` and large text (`>= 18pt` or `14pt` bold) plus interactive control borders, icons, and focus rings meet `>= 3:1` against their immediate surface; confirm exact ratios from resolved CSS tokens or computed values in Phase 4, compositing `rgba`/semi-transparent backgrounds over their opaque ancestor surface and covering inline or data-driven dynamic colors as well as theme tokens.
- **Theme & i18n parity**: across dark/light themes, verify distinct surface elevation, readable muted/disabled/warning/error states, and non-inverted media or QR quiet-zones. Across locales (where copy often grows 30%–80%), check for wrapped button labels breaking bar height, clipped pills, untranslated leaks, and vertical viewport starvation under compound narrow-window or banner states.
- **Typography, media & SVG health**: verify clean heading/body/metadata/code hierarchy, web-font loading without jarring FOUT/FOUC, `tabular-nums` alignment on counters/timestamps/tables, graceful CJK-Latin wrapping/truncation, intact images (`naturalWidth > 0` after decode guard, no aspect distortion or blurry 1x raster assets on HiDPI), and unclipped, optically consistent SVGs/icons.
- **Accessible naming hygiene**: flag repeated ambiguous row/card action labels lacking entity context in `aria-label`, unlabeled icon-only buttons, and hidden native inputs leaking duplicate controls into the accessibility tree.

## 4. Lens 6 — Visual Hierarchy, Restraint & State Coherence

Ask: *Does the rendered UI establish clear visual hierarchy and surface restraint matching the project's baseline, speak truthfully in user language, and handle non-happy paths cleanly?*

- **Baseline fit, visual hierarchy & surface restraint**: verify clear visual hierarchy separating primary content, controls, and metadata; flag border-on-border clutter, competing solid primary buttons on one screen, awkward dead space inside cards/drawers, duplicate actions, status badges contradicting adjacent preview text or banners, and internal system jargon leaking into user chrome *(non-exhaustive seeds: raw UUIDs, internal sequence numbers, unlocalized runtime errors, raw Markdown or JSON slices)*.
- **Non-happy-path & motion stability**: verify clear empty, loading/skeleton, offline/disconnected, and error-recovery visuals; flag jarring layout shifts (CLS) on async mounts; check `prefers-reduced-motion` emulation (where supported) so reduced-motion suppresses decorative loops without hiding state.

## 5. Non-DOM Black-Box Surfaces (Canvas, WebGL, Terminal, Charts)

Surfaces rendered inside `<canvas>`, WebGL, `xterm.js` terminals, charts, or custom rich-text editors intentionally expose sparse or empty accessibility/DOM subtrees. Never report "empty AX tree" as a defect solely from missing child refs. Instead verify:

1. **Container geometry and overlay clearance**: the surface mounts with non-zero width/height, aligns cleanly inside its pane without clipping adjacent toolbars or scrollbars, and keeps non-backdrop floating controls (zoom bars, minimaps, badges) clear of underlying headings or critical content.
2. **Resize redraw fidelity**: resizing the window or viewport redraws the canvas/terminal cleanly without cropped glyphs, stale ghost lines, or overlapping text.
3. **Raw PNG legibility**: judge contrast, font clarity, and scroll-boundary clipping directly from a raw unannotated screenshot, then confirm resize/render hooks in Phase 4 source code.

## 6. Optional Before/After and Design-Prototype Comparison

When the user provides pre-change screenshots or a reference design prototype in `change-focused` mode:

1. Capture the live build at the matching viewport dimensions, theme, locale, and scale factor whenever possible.
2. Compare layout structure, spacing proportions, typography hierarchy, color contrast, and control states directly on raw unannotated PNGs.
3. Classify each visible difference as an **intentional feature delta**, a **confirmed visual regression** (backed by `file:line`), or an **acceptable implementation variance** (for example OS-native window chrome or live data length differences).
