# Heuristic Risk Profiling & Orthogonal Audit Directions

Load `§1` in Phase 2 to build a repo-native risk profile and full entry/module inventory, then load `§2–§3` in Phase 3 before running partitioned reverse-audit passes.

---

## 1. Repo-Native Risk Profiling (Before Applying Any Direction)

Do **not** force a repository into a narrow preset of web-app boxes. Software takes many shapes—Web/SaaS, Mobile, Desktop/IPC (Electron/Tauri/native), CLI/Build Tool/Compiler, API/SDK/Library, AI Agent/Workflow Orchestrator, Background Worker/Queue, Browser Extension, Realtime/Streaming service, Storage Engine, or Hybrids.

Build four concrete artifacts from the codebase before hunting for bugs:

1. **Delivery Surface & Runtime Model**: how real users, operators, or downstream callers interact with this software (UI views, CLI flags/stdin/exit codes, HTTP/RPC/IPC endpoints, webhooks, hooks/plugins, background loops, file formats) and where it executes (browser, local OS, server, container, distributed workers).
2. **Full Entry & Module Inventory (Coverage Denominator)**: enumerate every top-level entry surface and core subsystem from directory layout, routers, command registries, exports, or job schedules. Carry this inventory forward so Phase 3 can partition cleanly and `## Coverage & Not Checked` accounts for what was deep-read versus skimmed.
3. **3–5 Repo-Native Invariants**: derive the core rules this specific product must never violate, grounded in its domain, schemas, docs, and tests. Examples of repo-native invariants:
   - *Billing / ledger service*: every state-changing charge/refund is idempotent and balances reconcile under retries.
   - *Compiler / build tool / bundler*: incremental cache hits must produce byte-equivalent behavior to clean builds; interrupted builds must not poison caches.
   - *AI Agent / MCP / workflow runtime*: tool execution respects permission boundaries, budgets/loops are bounded, and untrusted external content cannot hijack control flow.
   - *Desktop / local-first app*: local database/config upgrades preserve prior user data and background watchers/subprocesses clean up on exit.
4. **State & Trust Boundary Map**: list authoritative stores, derived caches/indexes, external dependencies, and every trust boundary where untrusted input or privilege transitions occur.

---

## 2. Six Orthogonal Heuristic Directions

Each direction defines **what essential contradiction to question** (`Guiding Question`), **how to trace it systematically in code** (`How to Probe`), and **short cross-domain sparks** (`Sparks — Non-Exhaustive`). Skip only aspects genuinely absent from the target's delivery surface, and **never treat sparks as a complete checklist**.

### 1. `closure-and-observability` — External Closure, Feedback & Medium Ergonomics
- **Guiding Question**: When a user, operator, or caller configures, triggers, or recovers from an action, can they reach real closure, reliably verify whether it succeeded or why it failed, and operate without medium-induced traps or lost work?
- **How to Probe**: Start from each entry surface in the inventory. Trace the happy path, missing-prerequisite/empty path, async/background path, and failure/cancel path all the way to the user-visible output, response payload, or exit status. Check for swallowed errors, uninspectable outcomes, stranded post-action states, irreversible partial traps, and medium conventions that silently misfire.
- **Sparks (Non-Exhaustive)**: Web/Mobile (config saves silently without proof of effect, validation error wipes entered draft, dead post-action view, double-click lacks in-flight guard); CLI/Build Tool (exits `0` on partial failure, hangs prompting in non-interactive stdin, opaque error without actionable cause); API/Worker/Agent (generic `202 Accepted` hides fatal async failure, stuck job/run has no cancel, retry, or inspect path).

### 2. `lifecycle-state-and-timing` — Lifecycle, State Transitions & Re-entrancy
- **Guiding Question**: If actions arrive out of order, repeat, run concurrently, time out, or crash mid-flight, does the state machine stay valid or silently corrupt/duplicate side effects?
- **How to Probe**: Locate every mutation of persistent state, external side effects, or long-lived in-memory state. For each write or transition, verify: (a) does it validate allowed prior states? (b) is re-entry / retry idempotent? (c) what happens if two triggers race or execution aborts halfway?
- **Sparks (Non-Exhaustive)**: API/Worker (retry resets `running` job to `pending` and duplicates writes, non-idempotent webhook/payment callback); UI/Mobile (out-of-order async response overwrites newer state, missing empty/loading/error/resume states); Desktop/CLI/Compiler (SIGINT leaves corrupt temp/lock/cache file, file-watcher race); Realtime/Agent (reconnect message gap/reordering, unbounded retry loop).

### 3. `truth-and-data-evolution` — Single Source of Truth, Cascades & Evolution
- **Guiding Question**: Does the same business or technical truth live in multiple places that drift out of sync, or do deletions, renames, and format/schema evolutions leave orphans or break existing persisted data?
- **How to Probe**: Pair every authoritative data source with all derived caches, client stores, counters, and indexes. Trace every write, delete/archive/disable, and load/migration path to check invalidation completeness, dependent-resource cleanup, and backward compatibility with older stored records.
- **Sparks (Non-Exhaustive)**: Web/Backend (client store drifts from server DB, deleting a parent leaves orphaned child records or active scheduled jobs, new required enum/column breaks existing rows); Build/Plugin/Desktop (incremental cache misses config/env dependency invalidation, app upgrade fails to migrate prior local config/SQLite state).

### 4. `trust-boundaries-and-isolation` — Trust Boundaries, AuthZ & Untrusted Input
- **Guiding Question**: Wherever external input, identity, privilege, or untrusted content crosses a trust boundary, can a caller bypass enforcement, cross resource/tenant isolation, or smuggle executable directives?
- **How to Probe**: Enumerate every boundary from Phase 2 (HTTP/RPC routes, IPC bridges, webhooks/callbacks, file/path/archive parsers, subprocess invocations, HTML/template renderers, LLM/tool inputs). Trace each boundary through middleware, decorators, and validators down to the final read, write, query, or execution sink—checking both authentication and per-resource ownership/role authorization.
- **Sparks (Non-Exhaustive)**: Web/API (AuthN without per-resource/tenant AuthZ / IDOR, UI-only permission gating with unprotected backend handler, unverified webhook signature, open redirect, unsanitized HTML); Desktop/CLI/Agent (over-privileged IPC bridge, zip/path traversal, command injection, untrusted repo/web content steering agent tool calls).

### 5. `boundaries-resilience-and-bounds` — External Dependencies, Resource Bounds & Error Leakage
- **Guiding Question**: When an external dependency hangs or fails partway, or when input/data volume grows 100×, does the system degrade safely—or hang indefinitely, exhaust memory/CPU, commit half-finished state, or leak internal secrets?
- **How to Probe**: Find all network/RPC/DB/filesystem/subprocess boundaries and all loops, queries, buffers, and top-level error serializers. Check for explicit timeouts, partial-failure rollback or explicit compensation, pagination/size/concurrency caps, and redaction of stack traces, internal paths, SQL, and credentials.
- **Sparks (Non-Exhaustive)**: Backend/API (HTTP/subprocess call with no timeout, multi-step write without transaction/rollback, unbounded list query or N+1 loop, raw stack trace/token returned to client); CLI/Desktop/Streaming (loading unbounded files/streams into memory, unbounded queue causing OOM, sensitive env/token logged on error).

### 6. `repo-invariants-and-runtime` — Repo-Native Invariants, Cold Start & Environment Assumptions
- **Guiding Question**: Where do the 3–5 repo-native invariants derived in Phase 2—or implicit assumptions about clean-machine cold start, configuration, precision, time, encoding, or OS/platform—silently break?
- **How to Probe**: Take each Phase 2 repo-native invariant one by one and actively try to break it across edge inputs and boundary states. Then inspect startup/bootstrap code, config loaders (via source and schema templates only—never `.env`/secret files), numeric/date/sort helpers, and OS/filesystem assumptions.
- **Sparks (Non-Exhaustive)**: Commerce/Data (floating-point precision for exact amounts, check-then-insert without unique constraint, implicit server-local timezone cutoffs, nondeterministic pagination order); Cold Start/Cross-Platform (empty DB/cache crashes first run, missing config fails lazily mid-request instead of failing fast, hardcoded POSIX path separators or locale assumptions).

---

## 3. Open `domain-specific:<slug>` Escape Hatch & Anti-Checklist Rule

1. **No closed-list blindness**: finishing the sparks listed in `§2` never proves a module is bug-free. Always ask after reading a subsystem: *"Given what this module uniquely promises to do, what is the nastiest real bug a user or operator could hit here that was NOT listed in any example above?"*
2. **Open direction label**: when a genuine defect is rooted in domain-specific mechanics (for example, `domain-specific:ast-scoping`, `domain-specific:crdt-merge`, `domain-specific:audio-sync`, or `domain-specific:prompt-budget`), record it with `Direction: domain-specific:<short-slug>` and put it through the exact same Phase 4 full-chain evidence and independent adversarial falsification gates.
