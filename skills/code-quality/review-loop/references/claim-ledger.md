# Claim Ledger and Loop State

The loop's truth lives in files, not in the orchestrator's context. Read this file when initializing Phase 2 state, adjudicating disputed or repeated claims, or managing `frozen_themes`.

## Why Files

Keeping state in `$REVIEW_LOOP_DIR/state.json` outside the reviewed workspace prevents transcript drift across rounds and keeps loop artifacts completely out of `git status` and the diff under review.

## Layout

```text
$REVIEW_LOOP_DIR/
  state.json          # Ledger written by the main agent after each gate call
  changes.patch       # Pre-loop `git diff HEAD`
  status.txt          # Pre-loop `git status --porcelain`
  seen.index          # Temporary Git index for tracked + untracked tree snapshots
  current.index       # Temporary Git index built before each round-2+ patch diff
  seen-snapshot       # Git write-tree hash of the workspace state last reviewed
  candidate-snapshot  # Tree hash promoted to seen-snapshot when continuation returns
  round-N.patch       # Incremental patch since seen-snapshot
  backlog.md          # Non-blocking medium/low claims parked outside the loop
  round-N.reviewer.md # Raw Reviewer / Verifier output archive
  round-N.fix.md      # Main agent's fix record for round N
```

Read-only reviewers write nothing to disk; they return text and the main agent files it.

## `state.json` Skeleton

Start every loop from this clean skeleton with empty `rounds`, `novelty_history`, `settled_claims`, and `frozen_themes`:

```json
{
  "tier": "standard",
  "goal": "one-line goal statement",
  "verify_cmd": "npm test",
  "baseline_verification": "passed",
  "verification": "passed",
  "reviewer_mode": "isolated",
  "reviewer_agent_id": "",
  "reviewer_context_broken": false,
  "fresh_eyes_done": false,
  "frozen_themes": [],
  "round": 1,
  "max_rounds": 10,
  "novelty_history": [],
  "settled_claims": [],
  "dimensions": ["goal-alignment", "defect", "completeness", "consistency", "security"],
  "rounds": []
}
```

Write it back after every gate call. `baseline_verification` never changes after Phase 1—it distinguishes pre-existing failures from regressions introduced during the loop.

## Claim Identity

Every claim uses a strict pipe-delimited identity with **no `|` inside any field** and **no empty fields**:

- **Active claim key (3 fields)**: `<location> | <dimension> | <short problem>`
- **Settled entry (4 fields)**: `<location> | <dimension> | <short problem> | <prefix>: <evidence or reason>`

Matching ignores case and repeated whitespace. If a reviewer re-raises a settled claim with slightly different wording, restore the settled wording before calling the gate so phrasing drift does not inflate novelty.

## Frozen Themes & Single Reopen Rule

A theme names the object a fix decision governs (for example, `http client retry backoff cap`), not the exact wording or line number. Freezing an accepted theme stops later rounds from oscillating between competing implementations:

```json
{
  "theme": "http client retry backoff cap",
  "identity": "src/client/http.ts:48 | defect | retry loop lacks max attempts cap",
  "constraints": ["cap attempts at 3", "preserve original timeout error code"],
  "reopen_used": false
}
```

- Do not add the theme's identity to `settled_claims` until **after** that round's gate call returns (so the current round still counts it as new). After the gate returns, append `<identity> | waived: theme frozen; constraints: <...>` to `settled_claims`.
- On later rounds, compare each claim's object against `frozen_themes`:
  1. **Same object, no new hard constraint**: rewrite its identity to the theme's `identity`, fold it without re-editing (`waived` or `withdrawn` if reviewer concurs), so `newClaimCount` stays flat.
  2. **Same object, proves a missing verifiable hard constraint, and `reopen_used` is `false`**: allow one reopen—keep the new identity, accept and fix it, append the missed constraint, and set `reopen_used: true`.
  3. **Same object and `reopen_used` is already `true`**: fold back into the frozen theme without reopening again.

## Adjudication Statuses

Every claim ends a round in exactly one status; the five counts must sum to `len(claim_keys)`:

- **`accepted`**: in scope, verified, will be fixed now.
- **`withdrawn`**: challenged by the main agent with concrete `file:line` counter-evidence and explicitly **withdrawn by the Reviewer or Independent Verifier** during Rebuttal Re-Confirmation (`references/review-protocols.md` §5). Recorded as `withdrawn: <counter-evidence>` in `settled_claims`; does **not** trigger `ALL_REJECTED`.
- **`rejected`**: disputed claim NOT withdrawn by the reviewer/verifier (still requires concrete evidence—never `"that's what I meant"`). Causes `ALL_REJECTED` when `accepted_count == 0` so unresolved disagreements escalate to the user.
- **`waived`**: true but deliberately not fixed (user decision, infeasible, or requires an out-of-scope refactor); always carries the reason.
- **`backlog`**: non-blocking medium/low suggestion parked in `$REVIEW_LOOP_DIR/backlog.md`.

## Severity Budget

Spend fix rounds on blocking issues, not style churn:

- **`critical` / `high`**: adjudicate and fix unless disproved through Rebuttal Re-Confirmation.
- **`medium`**: park in `backlog` unless it affects correctness, data integrity, or security (treat those as `high`).
- **`low`**: park in `backlog`, or let the Verifier drop pure style noise before adjudication.

## Settled Claims

Record every `withdrawn`, `rejected`, `waived`, and `backlog` entry in `settled_claims` with its prefix (`withdrawn:`, `rejected:`, `waived:`, `backlog:`). Frozen themes also append `waived: theme frozen; constraints: ...` after the gate call. Un-settle an entry only when new evidence appears that did not exist when it was settled, and note it explicitly to the user.
