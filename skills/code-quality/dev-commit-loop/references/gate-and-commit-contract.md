# Gate and Commit Contract

Read this reference before the first gate call, whenever a call returns `Rejected:`, before Phase 4 local commit, or when Python is unavailable (`TEXT_MODE`).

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

`$SKILL_DIR` is the directory containing `SKILL.md`. Always invoke with `-B` and an absolute path:

```bash
echo '{"reviewer_result":"PASS","claim_keys":[],"accepted_count":0,
"rejected_count":0,"waived_count":0,"backlog_count":0,"withdrawn_count":0,
"has_changes_to_commit":true,"git_safety_ok":true,"git_safety_reason":"",
"needs_overlap_confirmation":false,"docs_or_comments_only":false}' \
  | python3 -B "$SKILL_DIR/scripts/gate_commit_loop.py" --state-file "$LOOP_DIR/state.json"
```

When `--state-file` is passed and `state.json` exists, `gate_commit_loop.py` reads omitted continuity fields (`round`, `novelty_history`, `settled_claims`, `max_rounds`, `reviewer_mode`, `verification`, `allow_unverified_commit`, `allow_dirty_overlap`, `docs_or_comments_only`) from `state.json` and atomically writes updated `novelty_history`, `settled_claims`, `dimensions`, and `verification` back after any non-rejected call.

After editing either script or this contract, run:
```bash
python3 -B "$SKILL_DIR/scripts/test_dev_commit_loop.py"
```

---

## 2. Gate Input and Output Fields

### Input Fields

| Field | Type | Meaning |
|---|---|---|
| `reviewer_result` | `"PASS"` \| `"NEEDS_FIXES"` | Required. Review-tier round verdict. |
| `round` | `int >= 1` | Required (or loaded from `state.json`). Current 1-based round. |
| `claim_keys` | `[str]` | Required. Distinct 3 non-empty field items `<location> \| <dimension> \| <short problem>`; empty only for `PASS`. |
| `accepted_count` | `int >= 0` | Required. Claims accepted to fix in this round. |
| `rejected_count` | `int >= 0` | Required. Disputed claims not withdrawn by reviewer/verifier. |
| `waived_count` | `int >= 0` | Required. True claims deliberately not fixed. |
| `backlog_count` | `int >= 0` | Required. Low/medium non-blocking items parked in `backlog.md`. |
| `withdrawn_count` | `int >= 0` | Optional (default `0`). False-positive claims explicitly withdrawn by Reviewer/Verifier after `file:line` rebuttal. |
| `verification` | `"passed"` \| `"failed"` \| `"not-run"` | Last completed `verify_cmd` outcome. Default `"not-run"`. |
| `novelty_history` | `[int]` | New-claim count per prior completed round (`len == round - 1`). |
| `settled_claims` | `[str]` | Settled 4 non-empty field entries `<location> \| <dimension> \| <problem> \| <prefix>: <reason>`. |
| `max_rounds` | `int >= 1` | Hard round ceiling. Default `10`. |
| `reviewer_mode` | `"isolated"` \| `"self"` | Default `"isolated"`; `"self"` sets `independent: false`. |
| `has_changes_to_commit` | `bool` | Whether in-scope working-tree edits exist to commit. Default `false`. |
| `docs_or_comments_only` | `bool` | Whether all in-scope edits are strictly documentation or comment-only changes (auto-derived from `git_guard.py` `docs_only` or verified comment-only diff). Default `false`. |
| `allow_unverified_commit` | `bool` | Explicit user override for committing unverified code changes on `PASS_UNVERIFIED`. Default `false`. |
| `git_safety_ok` | `bool` | Hard git safety result from `git_guard.py preflight`. Default `true`. |
| `git_safety_reason` | `str` | Hard preflight failure summary when `git_safety_ok` is `false`. |
| `needs_overlap_confirmation` | `bool` | From `git_guard.py preflight`: true when loop edited a pre-existing dirty file (with no hard safety failures). Default `false`. |
| `allow_dirty_overlap` | `bool` | Explicit user confirmation to include overlapped pre-existing dirty file(s) in the local commit. Default `false`. |

The five counts (`accepted + rejected + waived + backlog + withdrawn`) must equal `len(claim_keys)`.

### Output Fields

| Field | Meaning |
|---|---|
| `endLoop` | Sole loop-exit authority. |
| `verdict` | `PASS`, `PASS_UNVERIFIED`, `VERIFICATION_FAILED`, `ALL_REJECTED`, `NEEDS_FIXES`, or `null`. |
| `exitReason` | `reviewer-pass`, `reviewer-pass-unverified`, `backlog-only-pass`, `backlog-only-unverified`, `rebuttal-withdrawn-pass`, `rebuttal-withdrawn-unverified`, `verification-failed`, `no-accepted-claims`, `max-rounds`, or `null`. |
| `commitAllowed` | Sole authority for executing Phase 4 local `git commit`. |
| `commitAction` | `commit`, `skip-no-changes`, `confirm-dirty-overlap`, `hold-for-confirmation`, `block-unsafe-git`, `block-unclean-verdict`, or `continue`. |
| `commitReason` | Plain explanation of why commit is authorized, skipped, held, awaiting confirmation, or blocked. |
| `divergenceWarning` | True when new claims rise or fail to decline for 3 consecutive non-zero rounds. |
| `dimensions` | Next round's review dimensions (all five, or narrowed to `["goal-alignment", "defect"]`). |
| `newClaimCount` | Claims this round absent from `settled_claims`. |
| `counts` / `novelty_history` / `settled_claims` | Persisted continuity arrays and echoed five counts. |

---

## 3. Verdict and CommitAction Priority Order

### Loop Exit Order
1. Invalid or inconsistent input → `Rejected:` (`endLoop: false`, `verdict: null`, `commitAction: "continue"`).
2. `PASS` + `verification: "failed"` → `VERIFICATION_FAILED`.
3. `PASS` + `verification: "not-run"` → `PASS_UNVERIFIED`.
4. `PASS` + `verification: "passed"` → `PASS`.
5. `accepted_count == 0` + `verification: "failed"` → `VERIFICATION_FAILED`.
6. `accepted_count == 0`, `rejected_count == 0`, `waived_count == 0`, and (`backlog_count > 0` or `withdrawn_count > 0`) → `PASS` (`backlog-only-pass` or `rebuttal-withdrawn-pass`) if `"passed"`, else `PASS_UNVERIFIED`.
7. `accepted_count == 0` with `rejected` or `waived` claims → `ALL_REJECTED`.
8. `round >= max_rounds` with accepted claims pending → `NEEDS_FIXES`.
9. Otherwise → continue (`endLoop: false`).

### Commit Decision Order (when `endLoop: true`)
1. `verdict` in `{VERIFICATION_FAILED, ALL_REJECTED, NEEDS_FIXES}` → `commitAllowed: false`, `commitAction: "block-unclean-verdict"`.
2. `has_changes_to_commit: false` → `commitAllowed: false`, `commitAction: "skip-no-changes"`.
3. `git_safety_ok: false` → `commitAllowed: false`, `commitAction: "block-unsafe-git"` (hard red lines ALWAYS beat soft confirmations).
4. `needs_overlap_confirmation: true` and `allow_dirty_overlap: false` → `commitAllowed: false`, `commitAction: "confirm-dirty-overlap"`.
5. `verdict == "PASS_UNVERIFIED"` and `docs_or_comments_only: false` and `allow_unverified_commit: false` → `commitAllowed: false`, `commitAction: "hold-for-confirmation"`.
6. Otherwise (`PASS`, docs/comments-only `PASS_UNVERIFIED`, or explicitly confirmed overrides) → `commitAllowed: true`, `commitAction: "commit"`.

---

## 4. Read-Only Git Guard Contract

`git_guard.py` never modifies repository state. Its three subcommands:

1. **`snapshot`** (record pre-existing dirty files and hashes):
   ```bash
   python3 -B "$SKILL_DIR/scripts/git_guard.py" snapshot --repo . --out "$LOOP_DIR/preexisting.json"
   ```
2. **`resolve-base`** (resolve Mode C commit range; handles root commits via empty tree hash):
   ```bash
   python3 -B "$SKILL_DIR/scripts/git_guard.py" resolve-base --repo . [--base <ref>]
   ```
3. **`preflight`** (run before every exit-eligible gate call and before Phase 4 staging):
   ```bash
   python3 -B "$SKILL_DIR/scripts/git_guard.py" preflight \
     --repo . --mode A --expected-root "$REPO_ROOT" \
     --preexisting-snapshot "$LOOP_DIR/preexisting.json"
   ```
   Key output fields:
   - `git_safety_ok` / `git_safety_reason`: **hard red-line checks** (moved workspace root, detached `HEAD`, active merge/rebase/cherry-pick/revert/bisect, unmerged conflicts, `preexistingStagedFiles` in `.git/index`, and `suspectedSecretFiles` such as `.env`, `*.pem`, `*.key`, credentials—excluding `.env.example`/`.sample`/`.template`).
   - `needs_overlap_confirmation` / `dirtyOverlap`: non-secret pre-existing dirty files that this loop also modified (prompt user once rather than hard-blocking).
   - `docs_only`: `true` when all in-scope non-secret candidate files are pure documentation/text files (`.md`, `.mdx`, `.txt`, `.rst`, `.adoc`, `LICENSE*`, `NOTICE*`, `CHANGELOG*`, `README*`, etc.).
   - `filesToStage`: clean explicit paths safe to pass to `git add -- <files>`.
   - `allCandidateFilesWithOverlap`: explicit paths including confirmed non-secret `dirtyOverlap` files (use ONLY after user explicitly confirms `allow_dirty_overlap: true`).
   - `excludedPreexistingDirty`: untouched pre-existing dirty files preserved outside the commit.

---

## 5. Continuity and Divergence Rules

- `novelty_history` requires at least `round - 1` entries; extra stale entries are trimmed with `historyRepaired: true`.
- Novelty compares normalized 3-field claim keys against the first 3 fields of `settled_claims`.
- Divergence fires when `novelty[-1] > novelty[-2]` or (`len >= 3` and `novelty[-3] <= novelty[-2] <= novelty[-1]` with `novelty[-1] > 0`), narrowing `dimensions` to `["goal-alignment", "defect"]`.

---

## 6. Worked Examples

```bash
# Docs-only edit with no verify_cmd commits cleanly after review PASS:
echo '{"reviewer_result":"PASS","claim_keys":[],"accepted_count":0,
"rejected_count":0,"waived_count":0,"backlog_count":0,"withdrawn_count":0,
"verification":"not-run","has_changes_to_commit":true,"git_safety_ok":true,
"docs_or_comments_only":true}' \
  | python3 -B "$SKILL_DIR/scripts/gate_commit_loop.py" --state-file "$LOOP_DIR/state.json"
# -> {"endLoop": true, "verdict": "PASS_UNVERIFIED", "commitAllowed": true, "commitAction": "commit", ...}

# Pre-existing dirty file also edited by loop pauses cleanly for confirmation:
echo '{"reviewer_result":"PASS","claim_keys":[],"accepted_count":0,
"rejected_count":0,"waived_count":0,"backlog_count":0,"withdrawn_count":0,
"verification":"passed","has_changes_to_commit":true,"git_safety_ok":true,
"needs_overlap_confirmation":true,"allow_dirty_overlap":false}' \
  | python3 -B "$SKILL_DIR/scripts/gate_commit_loop.py" --state-file "$LOOP_DIR/state.json"
# -> {"endLoop": true, "verdict": "PASS", "commitAllowed": false, "commitAction": "confirm-dirty-overlap", ...}
```

---

## 7. Manual Fallback (TEXT_MODE)

When `python3` is unavailable, announce `TEXT_MODE` upfront and enforce the exact same checks manually:
1. Run read-only git checks (`git rev-parse --show-toplevel`, `git symbolic-ref --short -q HEAD`, `git status --porcelain=v1`, `.git/MERGE_HEAD` / `.git/REBASE_HEAD`) to enforce hard blockers (detached `HEAD`, active rebase/merge, secret files, pre-existing staged unrelated index entries).
2. Enforce §3 Loop Exit Order and Commit Decision Order verbatim in the transcript.
3. Never run local `git commit` unless all hard safety checks pass, any dirty overlap or unverified code change is explicitly confirmed, and never run `git push`, `--amend`, or `--no-verify`.
