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

Verify the CLI and target URL reachability before navigating:

```bash
command -v playwright-cli
curl -sfI "<target-url>" | head -n 5
```

1. If `playwright-cli` is unavailable, report the missing CLI and stop rather than silently installing global packages.
2. Confirm the URL is local or non-production. If only a static build directory exists with no running server, ask the user before starting a preview server.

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

# Inspect runtime console errors and failed network calls
playwright-cli console error
playwright-cli network

# Always close the browser session in Phase 5
playwright-cli close
```

High-value Web/PWA signals to inspect:

- **Runtime console and network hygiene**: uncaught JS exceptions, React hydration warnings, 4xx/5xx asset or API failures, and CSP violations.
- **Responsive and touch layout**: horizontal overflow (`scrollWidth > clientWidth`) at 390px mobile width, clipped headers, unreachable offscreen modal footers, and undersized touch targets (<44px on mobile).
- **PWA integrity (when manifest/SW exist)**: valid `manifest.webmanifest`, clean Service Worker registration, and sane offline/empty/disconnected banners without broken-image placeholders.
- **Accessibility semantics**: duplicate `aria-label` values across list rows, unhidden decorative inputs, broken focus traps inside modals, and unlabeled icon-only buttons.

## 5. Phase 4 Runtime Persistence Hooks

When checking stale UI banners, cached tokens, or unexpected state:

- Inspect read-only `localStorage`, `sessionStorage`, and IndexedDB presence/timestamps (redacting any token or credential values immediately) to confirm whether an anomaly comes from stale browser state vs fresh code.
- Trace every visual or console error to its exact source component, stylesheet, or route handler (`file:line`) before marking it confirmed.

## 6. Known Platform False Positives to Filter

- **Expected 401/unauthenticated probes on signed-out landing screens**: verify auth BFF code before treating an expected initial session-check 401 as a broken API bug.
- **Service Worker cache from an earlier local build**: verify whether a stale SW bundle is serving old assets before blaming current source code.
- **Native browser pickers, push permission prompts, and real mobile install banners**: route to `Needs Manual Verification` when headless Chromium cannot faithfully verify OS-level behavior (such as iOS Safari safe-area insets or physical camera QR scanning).
