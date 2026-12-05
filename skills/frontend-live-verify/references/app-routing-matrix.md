# App Shape Routing Matrix

Use this reference in Phase 0 to classify the running application by its underlying rendering engine and observability channel, then load exactly one matching profile under `references/profiles/`.

## Primary Routing Table

| App Shape | Rendering / Channel | Primary Driver & Profile |
| --- | --- | --- |
| Tauri v2 / macOS desktop | `WKWebView` + macOS AX tree + window PNG | `agent-desktop` headless + `references/profiles/tauri-macos.md` |
| Web / Mobile PWA | Browser DOM + Chromium CDP | `playwright-cli` + `references/profiles/web-pwa.md` |
| Electron / CEF desktop | Chromium CDP + native OS shell | Planned profile (fallback: `agent-desktop` AX + `--cdp` when explicitly authorized) |
| Windows / Linux desktop | UIA / AT-SPI accessibility tree | Planned profile (fallback: `agent-desktop` headless + OS screenshot) |
| iOS / Android native | Mobile simulator / device AX tree | Planned profile (no desktop driver fallback; report gap) |

## Detection Heuristics

Inspect repository manifests first rather than relying on user shorthand:

1. **Tauri v2 macOS desktop**: presence of `tauri.conf.json`, `src-tauri/Cargo.toml`, or a built `*.app` containing a Tauri binary (often alongside a bundled sidecar binary in `Contents/MacOS/`).
2. **Web / Mobile PWA**: presence of `vite.config.*`, `next.config.*`, `index.html`, `manifest.webmanifest`, or `sw.js` served over a local/staging HTTP(S) URL.
3. **Hybrid monorepos**: when one repository ships both a desktop shell and a web/PWA surface (for example `apps/desktop` plus `packages/mobile-pwa`), ask or infer which packaged/running surface is under verification and load only that surface's profile unless the user explicitly asks to verify both sequentially.

## Fallback and Disallowed Default Patterns

- **Zero-interaction single-screen glance**: when the user only wants a one-frame visual check of an already open macOS window without navigating modals, the `screenshot` skill is an acceptable read-only fallback.
- **Disallowed default — annotated overlay captures for layout judgment**: tools that paint bounding boxes and element labels onto a screenshot (such as `peekaboo see --annotate` on Tauri `WKWebView`) shift overlays by macOS titlebar height, leak scrolled-offscreen controls over headers, and steal foreground cursor focus. Do not use annotated captures to diagnose visual overlap, alignment, or clipping.
- **Disallowed default — coordinate-only physical clickers**: raw coordinate mouse drivers (such as PyAutoGUI wrappers) steal the user's cursor, fail across display scaling changes, and provide no structural element state (`disabled`, `offscreen`, `checked`).
- **Missing profile rule**: when targeting a platform marked "Planned profile" in the Primary Routing Table, tell the user that no verified profile exists yet, explain any safe read-only fallback, and offer to author a new profile using `references/profiles/_template.md` after live confirmation.
