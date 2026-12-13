# Gate and Commit Contract

Read this reference before the first gate call, whenever a gate call returns `Rejected:`, before executing Phase 4 local commit, or when Python is unavailable (`TEXT_MODE`).

## Table of Contents

1. [Gate Script Invocation](#1-gate-script-invocation)
2. [Gate Input and Output Fields](#2-gate-input-and-output-fields)
3. [Verdict and CommitAction Priority Order](#3-verdict-and-commitaction-priority-order)
4. [Read-Only Git Guard Contract](#4-read-only-git-guard-contract)
5. [Continuity and Divergence Rules](#5-continuity-and-divergence-rules)
6. [Worked Examples](#6-worked-examples)
7. [Manual Fallback (TEXT_MODE)](#7-manual-fallback-text_mode)

---

## 1. Gate Script Invocation

`$SKILL_DIR` is the directory containing `SKILL.md`. Always invoke scripts via `$SKILL_DIR` rather than a relative path, because the working directory is the user's repository.

```bash
echo '{"reviewer_result":"PASS","claim_keys":[],"accepted_count":0,
"rejected_count":0,"waived_count":0,"backlog_count":0,
"has_changes_to_commit":true,"git_safety_ok":true,"git_safety_reason":""}' \
  | python3 "$SKILL_DIR/scripts/gate_commit_loop.py" --state-file "$LOOP_DIR/state.json"
```

When `--state-file` is provided and `state.json` exists, `gate_commit_loop.py` fills omitted continuity fields (`round`, `novelty_history`, `settled_claims`, `max_rounds`, `reviewer_mode`, `verification`, `allow_unverified_commit`) from `state.json` and atomically writes updated `novelty_history`, `settled_claims`, `dimensions`, and `verification` back after every non-rejected call.

After editing either script or this contract, run:

```bash
python3 "$SKILL_DIR/scripts/test_fix_and_commit_loop.py"
```

---

## 2. Gate Input and Output Fields

### Input Fields

| Field | Type | Meaning |
|---|---|---|
| `reviewer_result` | `"PASS"` or `"NEEDS_FIXES"` | Required. Reviewer round verdict. |
| `round` | `int >= 1` | Required (or loaded from `state.json`). Current 1-based round. |
| `claim_keys` | `[str]` | Required. Distinct `<location> \| <dimension> \| <short problem>` items; empty only for `PASS`. |
| `accepted_count` | `int >= 0` | Required. Claims accepted to fix in this round. |
| `rejected_count` | `int >= 0` | Required. Claims disproved with concrete evidence. |
| `waived_count` | `int >= 0` | Required. True claims intentionally not fixed. |
| `backlog_count` | `int >= 0` | Required. Low/medium non-blocking items parked in `backlog.md`. |
| `verification` | `"passed"`, `"failed"`, `"not-run"` | Outcome of the last completed `verify_cmd` run. Default `"not-run"`. |
| `novelty_history` | `[int]` | New-claim count per prior completed round (`len == round - 1`). |
| `settled_claims` | `[str]` | Settled 4-field entries `<location> \| <dimension> \| <problem> \| <reason>`. |
| `max_rounds` | `int >= 1` | Hard round ceiling. Default `10`. |
| `reviewer_mode` | `"isolated"` or `"self"` | Default `"isolated"`; `"self"` sets `independent: false`. |
| `has_changes_to_commit` | `bool` | Whether the workspace currently holds in-scope edits to commit. Default `false`. |
| `allow_unverified_commit` | `bool` | Explicit user override for committing on `PASS_UNVERIFIED`. Default `false`. |
| `git_safety_ok` | `bool` | Result from `git_guard.py preflight`. Default `true`. |
| `git_safety_reason` | `str` | Human-readable preflight failure summary when `git_safety_ok` is `false`. |

The four counts must sum to `len(claim_keys)`. Any malformed field or count mismatch returns `Rejected:` with `endLoop: false` and `commitAllowed: false`.

### Output Fields

| Field | Meaning |
|---|---|
| `endLoop` | Sole loop-exit authority. |
| `verdict` | `PASS`, `PASS_UNVERIFIED`, `VERIFICATION_FAILED`, `ALL_REJECTED`, `NEEDS_FIXES`, or `null`. |
| `exitReason` | Machine-readable exit reason (`reviewer-pass`, `backlog-only-pass`, `verification-failed`, `no-accepted-claims`, `max-rounds`, etc.). |
| `commitAllowed` | Sole authority for executing Phase 4 local `git commit`. |
| `commitAction` | `commit`, `skip-no-changes`, `hold-for-confirmation`, `block-unsafe-git`, `block-unclean-verdict`, or `continue`. |
| `commitReason` | Plain explanation of why commit is authorized, skipped, held, or blocked. |
| `divergenceWarning` | True when new claims rise or fail to decline for 3 consecutive rounds. |
| `dimensions` | Next round's review dimensions (all five, or narrowed to `goal-alignment` and `defect`). |
| `newClaimCount` | Claims in this round absent from `settled_claims`. |
| `novelty_history` / `settled_claims` | Persisted continuity arrays; pass unchanged into the next round. |

---

## 3. Verdict and CommitAction Priority Order

### Loop Exit Order

1. Invalid or inconsistent input -> `Rejected:` (`endLoop: false`, `verdict: null`, `commitAction: "continue"`).
2. `PASS` + `verification: "failed"` -> `VERIFICATION_FAILED` (a failing check outranks reviewer `PASS`).
3. `PASS` + `verification: "not-run"` -> `PASS_UNVERIFIED`.
4. `PASS` + `verification: "passed"` -> `PASS`.
5. `accepted_count == 0` + `verification: "failed"` -> `VERIFICATION_FAILED`.
6. `accepted_count == 0`, `rejected_count == 0`, `waived_count == 0`, `backlog_count > 0` -> `PASS` (if `verification: "passed"`) or `PASS_UNVERIFIED` (if `"not-run"`).
7. `accepted_count == 0` with rejected or waived claims -> `ALL_REJECTED`.
8. `round >= max_rounds` with accepted claims pending -> `NEEDS_FIXES`.
9. Otherwise -> continue (`endLoop: false`).

### Commit Decision Order (when `endLoop: true`)

1. `verdict` in `{VERIFICATION_FAILED, ALL_REJECTED, NEEDS_FIXES}` -> `commitAllowed: false`, `commitAction: "block-unclean-verdict"`.
2. `has_changes_to_commit: false` -> `commitAllowed: false`, `commitAction: "skip-no-changes"` (normal outcome for a clean Mode C rescan).
3. `verdict == "PASS_UNVERIFIED"` and `allow_unverified_commit: false` -> `commitAllowed: false`, `commitAction: "hold-for-confirmation"`.
4. `git_safety_ok: false` -> `commitAllowed: false`, `commitAction: "block-unsafe-git"`.
5. Otherwise (`PASS`, or explicitly authorized `PASS_UNVERIFIED`) -> `commitAllowed: true`, `commitAction: "commit"`.

---

## 4. Read-Only Git Guard Contract

`git_guard.py` never modifies repository state. Use its three subcommands:

1. **Snapshot pre-existing dirty files** (before Mode A edits or Mode C startup):
   ```bash
   python3 "$SKILL_DIR/scripts/git_guard.py" snapshot --repo . --out "$LOOP_DIR/preexisting.json"
   ```
2. **Resolve Mode C commit base** (clean tree rescan; automatically handles single-commit root repos via Git's empty tree hash):
   ```bash
   python3 "$SKILL_DIR/scripts/git_guard.py" resolve-base --repo .
   # Optional explicit base: --base HEAD~3  or  --base main
   ```
   Returns `reviewBase`, `diffSpec`, `headSha`, `headSubject`, `isRootCommit`, and `diffStat`.
3. **Run pre-commit safety and staging preflight** (before every exit-path gate call):
   ```bash
   python3 "$SKILL_DIR/scripts/git_guard.py" preflight \
     --repo . --mode A --expected-root "$REPO_ROOT" \
     --preexisting-snapshot "$LOOP_DIR/preexisting.json"
   ```
   Key output fields:
   - `has_changes_to_commit`: pass directly to `gate_commit_loop.py`.
   - `git_safety_ok` / `git_safety_reason`: pass directly to `gate_commit_loop.py`. Flags moved workspace root, detached `HEAD`, active merge/rebase/cherry-pick/revert/bisect, unmerged conflicts, pre-existing dirty-file overlap, pre-existing staged files in `.git/index`, and suspected secret/credential files (`.env`, `.env.*` excluding `.env.example`/`.sample`/`.template`, `*.pem`, `*.key`, private keys, credential JSONs).
   - `filesToStage`: exact relative file list to pass to `git add -- <files>` in Phase 4 (never `git add -A`).
   - `excludedPreexistingDirty`: untouched pre-existing dirty files preserved outside the commit.

---

## 5. Continuity and Divergence Rules

- `novelty_history` requires exactly `round - 1` entries; fewer is rejected, extra stale entries are truncated with `historyRepaired: true`.
- Novelty compares each claim's normalized 3-field identity against the first three fields of `settled_claims` (case and whitespace insensitive).
- Divergence triggers when a delta round produces strictly more new claims than the prior round (`novelty[-1] > novelty[-2]`) or three consecutive rounds fail to decrease with non-zero new claims (`novelty[-3] <= novelty[-2] <= novelty[-1]` and `novelty[-1] > 0`). Once diverging, `dimensions` narrows to `["goal-alignment", "defect"]`.

---

## 6. Worked Examples

### Mode A Fix Converges and Authorizes Local Commit

```bash
# Round 2 after applying round-1 fix, running pytest (passed), and running git_guard preflight:
echo '{"reviewer_result":"PASS","claim_keys":[],"accepted_count":0,
"rejected_count":0,"waived_count":0,"backlog_count":0,
"verification":"passed","has_changes_to_commit":true,"git_safety_ok":true}' \
  | python3 "$SKILL_DIR/scripts/gate_commit_loop.py" --state-file "$LOOP_DIR/state.json"
# -> {"endLoop": true, "verdict": "PASS", "commitAllowed": true, "commitAction": "commit", ...}
```

### Mode C Clean Rescan Finds Nothing to Fix

```bash
echo '{"reviewer_result":"PASS","claim_keys":[],"accepted_count":0,
"rejected_count":0,"waived_count":0,"backlog_count":0,
"verification":"passed","has_changes_to_commit":false,"git_safety_ok":true}' \
  | python3 "$SKILL_DIR/scripts/gate_commit_loop.py" --state-file "$LOOP_DIR/state.json"
# -> {"endLoop": true, "verdict": "PASS", "commitAllowed": false, "commitAction": "skip-no-changes", ...}
```

### PASS Without Any Verification Command

```bash
echo '{"reviewer_result":"PASS","claim_keys":[],"accepted_count":0,
"rejected_count":0,"waived_count":0,"backlog_count":0,
"verification":"not-run","has_changes_to_commit":true,"git_safety_ok":true}' \
  | python3 "$SKILL_DIR/scripts/gate_commit_loop.py" --state-file "$LOOP_DIR/state.json"
# -> {"endLoop": true, "verdict": "PASS_UNVERIFIED", "commitAllowed": false, "commitAction": "hold-for-confirmation", ...}
```

---

## 7. Manual Fallback (TEXT_MODE)

When `python3` is unavailable, announce `TEXT_MODE` upfront and apply the exact same rules manually:

1. Check git safety with read-only git commands: `git rev-parse --show-toplevel`, `git symbolic-ref --short -q HEAD`, `git status --porcelain=v1`, and inspect `.git/MERGE_HEAD` / `.git/REBASE_HEAD`. Block auto-commit on detached `HEAD`, active rebase/merge, secret-file matches, pre-existing dirty-file overlap, or pre-existing staged files in the index.
2. Enforce the Verdict and CommitAction priority order in §3 verbatim in the transcript.
3. Never authorize local `git commit` unless `verdict == "PASS"`, `has_changes_to_commit == true`, and git safety checks pass.
