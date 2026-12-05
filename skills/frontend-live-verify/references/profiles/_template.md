# Profile Template: `<Platform / Runtime Name>`

Copy this file to `references/profiles/<platform-slug>.md` when extending `frontend-live-verify` to a new application shape (such as Electron, Windows native, Linux GTK/Qt, iOS, or Android), and register the new file in `references/app-routing-matrix.md` and `SKILL.md` §Bundled Resources.

## 1. Platform Characteristics

- Rendering engine and observability channel (for example Chromium CDP, Windows UIA, Linux AT-SPI, XCUITest/AX, Android UIAutomator).
- Multi-process, WebView, or sandbox quirks that affect window targeting or capture.

## 2. Primary and Fallback Toolchain

- **Primary driver**: exact CLI and default non-intrusive mode (headless / background preferred).
- **Prerequisite skills**: skill name(s), install commands, and update method registered in `references/prerequisite-skills.md`.
- **Fallback**: read-only minimal capture path when the primary driver is unavailable.
- **Disallowed default tools**: tools known to cause visual overlay drift, focus theft, or unreliable captures on this platform, with concrete reasons.

## 3. Phase 1 Preflight and Target Lock

```bash
# Exact read-only commands to verify CLI availability, OS permissions, and exact target handle
```

- Prerequisite skill & CLI availability check, missing-dependency install guidance, and first-invocation update pointer (`references/prerequisite-skills.md`).
- Permission prerequisites and user-facing remediation path (never bypass OS permissions).
- Exact handle lock strategy (window ID, PID, simulator UDID, or loopback port).

## 4. Phase 3 Structural and Visual Walkthrough

```bash
# Minimal copy-ready commands for snapshot, safe read-only navigation, and raw screenshot capture
```

- Platform-specific defect patterns to inspect in structural snapshots and raw PNGs.

## 5. Phase 4 Runtime Persistence Hooks

- Default local storage / database / log locations on this platform and safe read-only inspection commands to separate current-build bugs from legacy data.

## 6. Known Platform False Positives to Filter

- OS-native behaviors, expected permission prompts, or framework quirks that must be excluded rather than reported as confirmed bugs.
