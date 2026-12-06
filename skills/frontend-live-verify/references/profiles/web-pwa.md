# Profile: Web and Mobile PWA (`playwright-cli`)

Load this profile in Phase 0 when verifying a browser-rendered Web application or installable Mobile PWA served on a non-production localhost or staging URL.

## 1. Platform Characteristics

- Web and PWA applications run inside Chromium/WebKit browser engines with direct access to the DOM, accessibility tree, console logs, network requests, service worker state, and responsive viewport emulation.
- Verification must stay strictly on non-production URLs provided or confirmed by the user; never submit mutating forms or payment flows against production endpoints.

## 2. Primary and Fallback Toolchain

- **Primary driver**: `playwright-cli` (headless Chromium by default) for DOM snapshot navigation, console/network diagnostics, responsive viewport checks, and clean raw PNG screenshots.
- **Fallback**: project-native Playwright runner (`npx playwright test`) when checking scripted E2E flows, keeping live exploratory checks read-only.
- **Disallowed default tools**: do not use OS-level desktop clickers (`agent-desktop`, `peekaboo`, or PyAutoGUI) to inspect ordinary web pages when browser automation can directly read DOM, Console, and Network state.

## 3. Phase 1 Preflight and Target Lock

Complete `references/prerequisite-skills.md` for the `web-pwa` row first (checking `playwright-cli` CLI or local `npx --no-install playwright --version` >= 1.59 plus the `playwright-cli` skill, guiding installation with exact commands if missing without silently installing global packages, and updating already-installed invoked skills once on first invocation—matching `skills-lock` vs CLI-managed `playwright-cli install --skills`). Then verify driver and target URL reachability before navigating:

```bash
command -v playwright-cli || npx --no-install playwright --version
curl -sfI "<target-url>" | head -n 5
```

1. If neither `playwright-cli` nor local Playwright `>= 1.59` (`npx playwright cli`) is available, stop and present the install guidance from `references/prerequisite-skills.md` rather than silently installing global packages.
2. Confirm the URL is local or non-production. If only a static build directory exists with no running server, ask the user before starting a preview server.
3. **Static preview freshness guard (`change-focused` mode)**: when the target URL serves a static build (`vite preview`, `dist/`, or built Service Worker assets) rather than a live HMR dev server, verify that the built output timestamp is not older than the commits or diffs under verification; if stale, stop and ask the user whether to rebuild or switch to the dev server before running Phase 3.

## 4. Phase 3 Structural, Console, and Visual Walkthrough

Inspect both desktop and mobile viewports when verifying responsive or PWA surfaces:

```bash
# Open target headlessly and capture structured snapshot
playwright-cli open "<target-url>"
playwright-cli snapshot

# Navigate safe read-only tabs, drawers, and modals using snapshot refs
playwright-cli click <ref>
playwright-cli snapshot

# Capture clean raw screenshots to temp (desktop and mobile viewport)
playwright-cli screenshot --filename /tmp/verify-web-desktop.png
playwright-cli resize 390 844
playwright-cli screenshot --filename /tmp/verify-web-mobile.png

# Inspect runtime console errors and network requests
playwright-cli console error
playwright-cli requests

# Emulate dark/light color scheme, reduced motion, and contrast (clear after capture)
playwright-cli set-color-scheme light
playwright-cli screenshot --filename=/tmp/verify-web-light.png
playwright-cli set-color-scheme dark
playwright-cli screenshot --filename=/tmp/verify-web-dark.png
playwright-cli clear-color-scheme
playwright-cli set-reduced-motion reduce
playwright-cli clear-reduced-motion
playwright-cli set-contrast more
playwright-cli clear-contrast

# Verify PWA offline/disconnected visuals cleanly, then restore online
playwright-cli network-state-set offline
playwright-cli screenshot --filename=/tmp/verify-web-offline.png
playwright-cli network-state-set online

# Inspect element bounding boxes and keyboard focus / Escape lifecycles
playwright-cli snapshot --boxes
playwright-cli press Tab
playwright-cli press Escape

# Read-only DOM visual metrics with bounded visible-image decode guard (reuse on every visited route and opened modal/drawer)
playwright-cli --raw eval 'async () => { const imgs = [...document.images].filter(i => { const r = i.getBoundingClientRect(); return r.width > 0 && r.height > 0 && r.bottom > 0 && r.top < innerHeight; }); await Promise.race([Promise.allSettled(imgs.map(i => i.decode ? i.decode() : Promise.resolve())), new Promise(r => setTimeout(r, 1800))]); return JSON.stringify({overflowX: document.documentElement.scrollWidth > document.documentElement.clientWidth, brokenImgs: imgs.filter(i => !i.complete || i.naturalWidth === 0).map(i => i.src), fonts: document.fonts ? document.fonts.status : "n/a"}); }'

# Full-page touch-target audit (<44px visible interactive elements; run at 390x844 mobile viewport and inside open drawers/modals)
playwright-cli --raw eval '() => JSON.stringify([...document.querySelectorAll("a, button, [role=button]")].map(el => { const r = el.getBoundingClientRect(); return {label: (el.getAttribute("aria-label") || el.textContent || "").trim().slice(0, 40), w: Math.round(r.width), h: Math.round(r.height)}; }).filter(x => x.w > 0 && x.h > 0 && (x.w < 44 || x.h < 44)))'

# Non-backdrop floating-control collision probe (fixed/sticky/absolute panels overlapping visible headings or content; verify hits on raw PNG)
playwright-cli --raw eval '() => { const hits = []; const floaters = [...document.querySelectorAll("*")].filter(el => { const s = getComputedStyle(el); const r = el.getBoundingClientRect(); return (s.position === "fixed" || s.position === "sticky" || s.position === "absolute") && s.visibility !== "hidden" && Number(s.opacity) > 0 && r.width > 0 && r.height > 0 && r.width < innerWidth * 0.9 && r.height < innerHeight * 0.9; }); const targets = [...document.querySelectorAll("h1, h2, h3, [role=heading], main p, main article")].filter(el => { const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0 && r.top < innerHeight && r.bottom > 0; }); for (const f of floaters) { const fr = f.getBoundingClientRect(); for (const t of targets) { if (f.contains(t) || t.contains(f)) continue; const tr = t.getBoundingClientRect(); const ox = Math.max(0, Math.min(fr.right, tr.right) - Math.max(fr.left, tr.left)); const oy = Math.max(0, Math.min(fr.bottom, tr.bottom) - Math.max(fr.top, tr.top)); if (ox * oy > 64) hits.push({floater: (f.getAttribute("aria-label") || f.tagName).slice(0, 30), target: (t.textContent || "").trim().slice(0, 40), area: Math.round(ox * oy)}); } } return JSON.stringify(hits.slice(0, 20)); }'

# Inspect computed font/color/contrast values on primary text, muted, and surface refs (always sample when checking dark/light theme parity or design prototypes; composite rgba backgrounds over opaque ancestors for WCAG AA)
playwright-cli --raw eval "el => { const s = getComputedStyle(el); const r = el.getBoundingClientRect(); return JSON.stringify({color: s.color, bg: s.backgroundColor, font: s.fontFamily, size: s.fontSize, w: Math.round(r.width), h: Math.round(r.height)}); }" <ref>

# Capture layout-shift entries (CLS) observed during load when supported
playwright-cli --raw eval "JSON.stringify(performance.getEntriesByType('layout-shift').filter(e => !e.hadRecentInput).map(e => ({value: Number(e.value.toFixed(4)), start: Math.round(e.startTime)})))"

# Always close the browser session in Phase 5
playwright-cli close
```

Platform-specific browser / PWA signals to inspect (pair with the universal lenses in `references/visual-audit-checklist.md` and `references/interactive-and-aesthetic-probes.md`):

- **Runtime console, network, and CSP hygiene**: uncaught JS exceptions, framework hydration warnings, 4xx/5xx asset or API failures, and Content-Security-Policy violations.
- **Per-route and per-overlay DOM geometry and contrast sweeps**: reuse the overflow, visible-image decode, `<44px` touch-target, floating-control `DOMRect` collision, and computed style/contrast (`getComputedStyle` with `rgba` alpha compositing and inline/dynamic colors) `eval` snippets above on every visited route and opened drawer/modal (not only the landing view).
- **PWA lifecycle parity (when manifest/SW exist)**: valid `manifest.webmanifest`, clean Service Worker registration, and intact offline/disconnected banners without broken-image placeholders.

## 5. Phase 4 Runtime Persistence Hooks

When checking stale UI banners, cached tokens, or unexpected state:

- Inspect read-only browser storage (`playwright-cli localstorage-list`, `playwright-cli sessionstorage-list`, or read-only IndexedDB queries, redacting any token or credential values immediately) to confirm whether an anomaly comes from stale browser state vs fresh code.
- Trace every visual or console error to its exact source component, stylesheet, or route handler (`file:line`) before marking it confirmed.

## 6. Known Platform False Positives to Filter

- **Expected 401/unauthenticated probes on signed-out landing screens**: verify auth BFF code before treating an expected initial session-check 401 as a broken API bug.
- **Service Worker cache from an earlier local build**: verify whether a stale SW bundle is serving old assets before blaming current source code.
- **Native browser pickers, push permission prompts, and real mobile install banners**: route to `Needs Manual Verification` when headless Chromium cannot faithfully verify OS-level behavior (such as iOS Safari safe-area insets or physical camera QR scanning).
- **Sparse DOM inside `<canvas>`, WebGL, `xterm.js`, or chart containers**: browser snapshots expose only the outer canvas host element rather than drawn pixels or glyphs. Verify container dimensions, resize redraws, and raw PNG legibility instead of reporting an empty subtree.
- **Unscrolled or still-decoding lazy/progressive images**: `<img loading="lazy">` elements below the fold or progressive images inside freshly opened popovers may report `complete === false` or `naturalWidth === 0` immediately on mount; scroll into view and allow a bounded decode wait (`<= 2s`) before classifying a broken image.
