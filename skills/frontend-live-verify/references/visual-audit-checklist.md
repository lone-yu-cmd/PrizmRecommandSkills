# Visual Quality Audit Checklist

Load this reference in Phase 3 alongside `references/interactive-and-aesthetic-probes.md` to evaluate raw unannotated screenshots, computed styles, and rendered visual polish against objective, cross-project criteria.

## 1. Project Visual Baseline Discovery

Establish the target project's own visual standard before judging aesthetics, so findings stay objective rather than imposing an unrelated house style:

1. Check the repository for frontend design rules, design-system tokens/CSS variables, brand skills, or component style guides (for example `AGENTS.md`, theme token files, or `.prizmkit/rules/frontend-rules.md`).
2. When the user supplies a reference design prototype or pre-change baseline screenshots, record them as the comparison bar (see §8).
3. When no house design guide exists, fall back to neutral web/desktop usability and WCAG AA baselines without fabricating brand preferences.

## 2. Color, WCAG Contrast, and Theme Parity

- **WCAG AA contrast**: verify normal body text meets `>= 4.5:1` and large text (`>= 18pt` or `14pt` bold) plus interactive control borders, icons, and focus rings meet `>= 3:1` against their immediate surface; confirm exact ratios from resolved CSS tokens or computed values in Phase 4, compositing `rgba`/semi-transparent backgrounds over their opaque ancestor surface and covering inline or data-driven dynamic colors as well as theme tokens.
- **Dark and light theme parity**: when the app supports theme switching, verify both themes maintain distinct surface elevation, readable secondary/muted copy, clear disabled/warning/error states, and non-inverted media or QR codes (light quiet-zone behind dark modules).

## 3. Typography, Hierarchy, and Content Wrapping

- **Visual hierarchy**: confirm headings, body text, metadata, and monospace code/terminal blocks separate cleanly by scale, weight, and line height rather than collapsing into uniform text walls.
- **Font loading and alignment**: check for failed web-font loads, jarring FOUT/FOUC fallback jumps, and misaligned counters, timestamps, or tables missing `tabular-nums`.
- **CJK-Latin and truncation behavior**: inspect mixed Chinese/English lines for awkward mid-word splits, colliding badges, clipped descenders, or missing/unhelpful ellipsis on single-line labels.

## 4. Media, Icons, and SVG Visual Health

- **Image integrity**: flag broken images (`naturalWidth === 0`), missing alt/fallback placeholders, distorted aspect ratios, or blurry 1x raster assets rendered on HiDPI/Retina displays.
- **Icon and SVG consistency**: flag clipped SVG `viewBox` edges, inconsistent icon stroke weights or optical sizes inside the same toolbar, and icons misaligned vertically with adjacent text.

## 5. Layout, Responsive, and Ergonomics

- **Core workspace viewport ratio**: flag stacked headers, toolbars, undismissable banners, and multi-row composer strips when chrome consumes roughly half or more of a standard desktop viewport and starves the primary content stream.
- **Unified composer and control geometry**: check whether auxiliary input controls (mention, slash, attachment, voice) sit outside the input box and squeeze the text area narrow, instead of integrating cleanly inside a unified composer container with comfortable typing width and proportional spacing.
- **Visual hierarchy and surface restraint**: flag border-on-border clutter (every control wrapped in identical heavy boxes), competing solid primary buttons on one screen, awkward dead space inside cards/drawers, or internal system jargon leaking into user chrome (raw sequence numbers, UUIDs, unlocalized runtime errors).
- **Alignment, sticky footers, and state coherence**: flag titles crushed on wide screens by `shrink-0` sibling strips, non-sticky modal footers pushing `Save` offscreen, duplicate recovery buttons, and status badges contradicting adjacent preview text or banners.
- **Responsive, narrow-window, and overlay-collision integrity**: reuse baseline layout, contrast, touch-target, and overflow checks across every visited route and every opened modal or drawer rather than sampling only the landing screen. Check desktop narrow/`minWidth` bounds and mobile (`390px`) viewports for horizontal overflow (`scrollWidth > clientWidth`), clipped sticky bars, non-backdrop floating controls (`fixed`/`sticky`/`absolute` toolbars, FABs, minimaps) colliding with underlying headings, badges, or first-row content, safe-area clipping, and undersized touch targets below `44x44px`; verify viewport-edge clipping, overlay collisions, and control heights against driver-reported element bounds/boxes when available rather than relying on visual glance alone.
- **i18n text-expansion tolerance**: when switching locales (for example Chinese to English, where labels often grow 30%–80%), check for wrapped button labels breaking toolbar height, clipped pills, untranslated mixed-language strings, and vertical viewport starvation when combined with narrow window bounds or visible banners.

## 6. Dynamic, Loading, and Motion States

- **Non-happy-path visuals**: inspect empty, loading/skeleton, offline/disconnected, and error-recovery states where safely observable so users see clear guidance rather than blank boxes or unstyled fallback strings.
- **Motion and layout stability**: flag jarring layout shifts (CLS) when asynchronous headers/banners mount, and check `prefers-reduced-motion` emulation (where supported) so reduced-motion mode suppresses decorative loops without freezing core transitions or hiding state.

## 7. Non-DOM Black-Box Surfaces (Canvas, WebGL, Terminal, Charts)

Surfaces rendered inside `<canvas>`, WebGL, `xterm.js` terminals, charts, or custom rich-text editors intentionally expose sparse or empty accessibility/DOM subtrees. Never report "empty AX tree" as a defect solely from missing child refs. Instead verify:

1. **Container geometry and overlay clearance**: the surface mounts with non-zero width/height, aligns cleanly inside its pane without clipping adjacent toolbars or scrollbars, and keeps non-backdrop floating controls (zoom bars, minimaps, badges) clear of underlying headings or critical content.
2. **Resize redraw fidelity**: resizing the window or viewport redraws the canvas/terminal cleanly without cropped glyphs, stale ghost lines, or overlapping text.
3. **Raw PNG legibility**: judge contrast, font clarity, and scroll-boundary clipping directly from a raw unannotated screenshot, then confirm resize/render hooks in Phase 4 source code.

## 8. Optional Before/After and Design-Prototype Comparison

When the user provides pre-change screenshots or a reference design prototype in `change-focused` mode:

1. Capture the live build at the matching viewport dimensions, theme, locale, and scale factor whenever possible.
2. Compare layout structure, spacing proportions, typography hierarchy, color contrast, and control states directly on raw unannotated PNGs.
3. Classify each visible difference as an **intentional feature delta**, a **confirmed visual regression** (backed by `file:line`), or an **acceptable implementation variance** (for example OS-native window chrome or live data length differences).
