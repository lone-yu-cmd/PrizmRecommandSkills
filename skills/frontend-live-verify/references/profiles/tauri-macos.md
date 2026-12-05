# Profile: macOS Tauri v2 Desktop (`WKWebView`)

Load this profile in Phase 0 when verifying a packaged or locally running macOS Tauri v2 desktop app (`.app` bundle or `tauri:dev`).

## 1. Platform Characteristics

- macOS Tauri v2 renders web UI inside native `WKWebView` rather than Chromium, so Chromium CDP is unavailable and official `tauri-driver` does not support macOS.
- `WKWebView` exposes semantic HTML/ARIA roles, labels, states (`offscreen`, `disabled`, `checked`, `selected`, `focused`), and values through the native macOS Accessibility (`AX`) tree.
- Bundled Tauri apps frequently ship an embedded sidecar binary inside `<App>.app/Contents/MacOS/` that inherits the parent bundle name in macOS LaunchServices, producing multiple process matches for `--app "<App>"`.

## 2. Primary and Fallback Toolchain

- **Primary driver**: `agent-desktop` CLI (with `agent-desktop-macos` conventions), always running **headless by default** (never add `--headed` unless the user explicitly asks for visible foreground input).
  - Structural tree + background navigation: `agent-desktop snapshot`, `find`, `click` (uses `AXPress` semantic API without moving the physical cursor or stealing window focus).
  - Visual capture: `agent-desktop screenshot --window-id <window_id> <temp_path.png>` (produces clean 2x Retina unannotated PNGs without focus theft).
- **Zero-interaction single-screen fallback**: `screenshot` skill (`take_screenshot.py --app "<App>" --mode temp`) only when no modal/tab traversal is needed.
- **Disallowed default tools**:
  - Do not use `peekaboo see --annotate` for visual layout diagnosis: on Tauri `WKWebView`, its bounding boxes shift downward by roughly macOS titlebar height (~28px), paint scrolled-offscreen buttons over headers, mix background workbench controls into open modal element counts, and physically move the user's mouse on `click`.
  - Do not rely on `peekaboo image --app "<App>"` without explicit window targeting: bundled sidecars or tray windows can produce solid black captures.

## 3. Phase 1 Preflight and Window Lock

Complete `references/prerequisite-skills.md` for the `tauri-macos` row first (checking `agent-desktop` CLI and the `agent-desktop` / `agent-desktop-macos` skills, guiding installation if missing without auto-installing, and updating already-installed invoked skills once on first invocation; check `screenshot` only if single-screen fallback is selected). Then run read-only preflight checks before touching the app:

```bash
agent-desktop --version
agent-desktop status
agent-desktop list-windows --app "<AppName>"
```

Verification requirements:

1. Confirm `permissions.accessibility.state == "granted"` and `permissions.screen_recording.state == "granted"`. If either is missing, stop and direct the user to `System Settings > Privacy & Security > Accessibility` or `Screen Recording`; never attempt to bypass TCC.
2. Extract the exact main window identifier (`data[0].id`, for example `w-22873`) from `list-windows` and record the app PID.
3. **Sidecar ambiguity rule**: always pass `--window-id <id>` (never `--app "<AppName>"`) to `agent-desktop screenshot` so multi-process bundles containing a sidecar do not fail with `AMBIGUOUS_TARGET`.

## 4. Phase 3 Structural and Visual Walkthrough

Follow an observe -> act -> verify -> restore loop:

```bash
# 1. Interactive control map with element bounds (prefer --window-id and raised timeout on large WebViews)
agent-desktop snapshot -i --window-id <w-id> --include-bounds --timeout-ms 8000

# 2. Full tree (including static labels, banners, and offscreen controls)
agent-desktop snapshot --window-id <w-id> --timeout-ms 8000

# 3. Semantic headless click on a safe target (re-find or re-snapshot after every UI change)
agent-desktop find --app "<AppName>" --role button --name "<ButtonLabel>"
agent-desktop click '<@snapshot:eN>'

# 4. Raw 2x Retina screenshot of the locked main window
agent-desktop screenshot --window-id <w-id> /tmp/verify-<surface>.png

# 5. Narrow-window / minWidth resize probe (record original width/height from list-windows first)
agent-desktop resize-window --window-id <w-id> --width <narrow_w> --height <narrow_h>
agent-desktop screenshot --window-id <w-id> /tmp/verify-<surface>-narrow.png
agent-desktop resize-window --window-id <w-id> --width <orig_w> --height <orig_h>

# 6. Headless keyboard focus traversal, focus check, and Escape dismissal
agent-desktop press tab --app "<AppName>"
agent-desktop is focused '<@snapshot:eN>'
agent-desktop press shift+tab --app "<AppName>"
agent-desktop press escape --app "<AppName>"

# 7. Check non-DOM container bounds (e.g., embedded canvas/terminal pane)
agent-desktop get bounds '<@snapshot:eN>'
```

When Settings or the top bar exposes locale or theme switches, record the starting selection before toggling, capture raw PNGs of the affected surfaces, and restore the original locale and theme cleanly before finishing.

High-value Tauri `WKWebView` defect signals to inspect in snapshots and raw PNGs:

- **Offscreen primary actions in modals**: `Save` / `Cancel` buttons reporting `states: ["offscreen"]` inside tall dialogs usually mean `overflow-y-auto` was placed on the outer dialog panel instead of the inner scrollable body.
- **DOM non-virtualization**: unusually large `ref_count` (150+ refs) filled with `states: ["offscreen"]` repeated row/message action buttons.
- **Duplicate hidden inputs**: `sr-only` `<input type="file">` controls lacking `tabIndex={-1}` or `aria-hidden="true"` appear as a second adjacent upload button in the AX tree.
- **Ambiguous repeated labels**: row actions (`Preview`, `Download`, `Default Model`, `Enable`) lacking row/entity names in `aria-label`.
- **Header/banner compression**: wide desktop windows where `shrink-0` action strips crush titles or undismissable warning banners starve the main scroll viewport.
- **Viewport-edge clipped controls**: interactive controls whose `bounds.x + bounds.width` exceeds the locked window right edge (frequent in non-wrapping `overflow-x-auto` toolbars where macOS hides scrollbars).
- **WKWebView native control height lock**: native form controls (such as `<select>`) ignoring CSS `min-height` under WebKit native appearance, rendering ~20–26px tall alongside taller sibling controls and breaking touch-target parity.
- **Duplicate recovery controls and stale state text**: status badges (`Idle`, `Stalled`) contradicting last-activity preview text or persistent "running" banners.

## 5. Phase 4 Runtime Persistence Hooks

Read the bundle identifier from `tauri.conf.json` (`identifier`, for example `com.example.app`), then locate the default macOS data directory:

```text
~/Library/Application Support/<identifier>/
```

When verifying displayed history, transcripts, milestones, or cached status cards:

- Open SQLite databases strictly read-only (`sqlite3` URI `file:<path>?mode=ro`) to check record creation/update timestamps against the current build's run window.
- Never print raw tokens, auth secrets, or private keys found in runtime manifests (such as sidecar runtime JSON files) or database tables; redact every secret field immediately.

## 6. Known Platform False Positives to Filter

- **Hidden scrollbars in modals**: macOS hides overlay scrollbars until active scrolling; absence of a visible scrollbar track is OS default behavior, not a missing-scrollbar bug.
- **Command palette / menu item pre-selected mid-list**: verify `onMouseEnter` handlers before filing an initial-selection bug, because a centered modal opening over the user's resting cursor triggers mouse hover.
- **Native Save / Open dialogs and system tray menus**: macOS system sheets and tray clicks may require foreground `--headed` interaction; classify them under `Needs Manual Verification` rather than forcing headed mode unasked.
- **Controlled React `<textarea>` and headless `set-value`**: macOS `WKWebView` may accept `AXValue` (`set-value`) on single-line `<input>` elements while returning unchanged `post_state.value == ""` on controlled React `<textarea>` inputs. Always check `post_state`; if headless text injection does not trigger React `onChange`, test the adjacent toolbar trigger button and confirm keyboard-trigger behavior directly in Phase 4 source code.
- **Hidden/tray window (`window_without_accessibility_element`)**: if the user hides the Tauri window to the tray or moves it off-screen, `snapshot` returns `ACTION_NOT_SUPPORTED (window_without_accessibility_element)`. Report the state and ask the user to show the window instead of forcing foreground activation.
- **Strict close-button scoping**: never search for close buttons with a broad window-wide substring like `"关闭"` or `"Close"`, because an inline popover lacking a close button will cause the selector to hit a tab-close button (`关闭标签页`) and destroy an open tab. Always scope clicks to `--root <dialog_ref>`, exact dialog-close labels, or the popover's own toggle button.
- **Sparse AX subtree inside `<canvas>`, WebGL, or `xterm.js` panes**: native `WKWebView` does not expose canvas pixels or terminal buffer cells as individual AX nodes. Do not treat sparse child refs inside a terminal or canvas pane as a missing-UI defect; inspect container bounds (`agent-desktop get bounds`), narrow-window resize redraw behavior, and raw 2x Retina screenshots instead.
