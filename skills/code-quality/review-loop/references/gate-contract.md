# Loop Exit Gate Contract

Read this reference before the first gate call, whenever a call returns `Rejected:`, or when Python is unavailable (`TEXT_MODE`).

`$SKILL_DIR` is the directory containing this skill's `SKILL.md`. Always invoke with an absolute path and `-B` (no `__pycache__` writes):

```bash
python3 -B "$SKILL_DIR/scripts/check_loop.py" --state-file "$REVIEW_LOOP_DIR/state.json"
```

When `--state-file` is passed and `state.json` exists, `check_loop.py` reads omitted continuity fields (`round`, `novelty_history`, `settled_claims`, `max_rounds`, `reviewer_mode`, `verification`) from `state.json` and atomically persists updated `novelty_history`, `settled_claims`, `dimensions`, and `verification` after any non-rejected call.

After any change to `check_loop.py` or this contract, run:
```bash
python3 -B "$SKILL_DIR/scripts/test_check_loop.py"
python3 -B "$SKILL_DIR/scripts/test_check_loop_unit.py"
```

## Input

| Field | Type | Required | Meaning |
|---|---|---|---|
| `reviewer_result` | `"PASS"` \| `"NEEDS_FIXES"` | yes | Review-tier round verdict. |
| `round` | int | yes | 1-based current round (`>= 1`). |
| `claim_keys` | `[str]` | yes | Distinct claims as `<location> \| <dimension> \| <short problem>` (3 non-empty fields, no stray `\|`). Empty only for `PASS`. |
| `accepted_count` | int | yes | Claims accepted to fix now. |
| `rejected_count` | int | yes | Unresolved disputed claims not withdrawn by the reviewer/verifier. |
| `waived_count` | int | yes | True claims deliberately not fixed. |
| `backlog_count` | int | yes | Non-blocking low/medium claims parked outside the loop. |
| `withdrawn_count` | int | no | False-positive claims explicitly withdrawn by Reviewer/Verifier after `file:line` rebuttal (default `0`). |
| `verification` | `"passed"` \| `"failed"` \| `"not-run"` | no | Outcome of the last completed `verify_cmd` run (Round 1 = pre-loop baseline). Default `"not-run"`. |
| `novelty_history` | `[int]` | yes | New-claim count per completed round (`len == round - 1`). |
| `settled_claims` | `[str]` | no | Settled 4-field entries `<location> \| <dimension> \| <problem> \| <prefix>: <reason>` (4 non-empty fields). |
| `max_rounds` | int | no | Hard round ceiling. Default `10`. |
| `reviewer_mode` | `"isolated"` \| `"self"` | no | Default `"isolated"`; `"self"` sets `independent: false`. |

The five counts (`accepted_count + rejected_count + waived_count + backlog_count + withdrawn_count`) must equal `len(claim_keys)`.

## Output

| Field | Meaning |
|---|---|
| `endLoop` | Sole exit authority. |
| `verdict` | `PASS` \| `PASS_UNVERIFIED` \| `VERIFICATION_FAILED` \| `ALL_REJECTED` \| `NEEDS_FIXES` \| `null`. Render verbatim. |
| `exitReason` | `reviewer-pass` \| `reviewer-pass-unverified` \| `backlog-only-pass` \| `backlog-only-unverified` \| `rebuttal-withdrawn-pass` \| `rebuttal-withdrawn-unverified` \| `verification-failed` \| `no-accepted-claims` \| `max-rounds` \| `null`. |
| `reason` | Human-readable explanation with counts. |
| `independent` | `false` when the main agent self-reviewed. |
| `divergenceWarning` | True when a delta round produces strictly more new claims than the prior round, or three consecutive rounds fail to decrease with non-zero new claims. |
| `dimensions` | Next round's review dimensions (all five, or narrowed to `["goal-alignment", "defect"]` on divergence). |
| `newClaimCount` | Claims this round not already in `settled_claims`. |
| `counts` | Echo of all five adjudication counts. |
| `historyRepaired` | True when stale entries beyond `round - 1` were trimmed. |
| `novelty_history` / `settled_claims` | Carry into the next round unchanged. |

## Verdict Order

A `Rejected:` response is invalid input, not a verdict—fix the fields and call again.

1. Invalid or inconsistent input → `endLoop: false`, `verdict: null`.
2. `PASS` + `verification: "failed"` → `VERIFICATION_FAILED` (`verification-failed`).
3. `PASS` + `verification: "not-run"` → `PASS_UNVERIFIED` (`reviewer-pass-unverified`).
4. `PASS` + `verification: "passed"` → `PASS` (`reviewer-pass`).
5. `accepted_count == 0` + `verification: "failed"` → `VERIFICATION_FAILED` (`verification-failed`).
6. `accepted_count == 0`, `rejected_count == 0`, `waived_count == 0`, and (`backlog_count > 0` or `withdrawn_count > 0`):
   - When `backlog_count > 0`: `PASS` (`backlog-only-pass`) if `verification == "passed"`, else `PASS_UNVERIFIED` (`backlog-only-unverified`).
   - When `backlog_count == 0` and `withdrawn_count > 0`: `PASS` (`rebuttal-withdrawn-pass`) if `verification == "passed"`, else `PASS_UNVERIFIED` (`rebuttal-withdrawn-unverified`).
7. `accepted_count == 0` (at least one `rejected` or `waived` claim) → `ALL_REJECTED` (`no-accepted-claims`).
8. `round >= max_rounds` with accepted claims pending → `NEEDS_FIXES` (`max-rounds`).
9. Otherwise → continue (`endLoop: false`).

`PASS` requires empty `claim_keys` and all five counts at zero.

## Continuity & Divergence

- `novelty_history` must contain at least `round - 1` entries; extra stale entries are trimmed with `historyRepaired: true`.
- Novelty compares each 3-field claim identity against the first 3 fields of every `settled_claims` entry (case and whitespace insensitive).
- Divergence fires when `novelty_history[-1] > novelty_history[-2]` or (`len >= 3` and `novelty[-3] <= novelty[-2] <= novelty[-1]` with `novelty[-1] > 0`), narrowing `dimensions` to `["goal-alignment", "defect"]`.

## Worked Examples

```bash
# Rebuttal withdrawal exits cleanly as PASS when verification passed:
echo '{"reviewer_result":"NEEDS_FIXES","round":1,
"claim_keys":["src/api.ts:40 | security | missing auth check"],
"accepted_count":0,"rejected_count":0,"waived_count":0,"backlog_count":0,"withdrawn_count":1,
"verification":"passed","novelty_history":[],
"settled_claims":["src/api.ts:40 | security | missing auth check | withdrawn: parent router middleware at src/routes.ts:12 confirmed by reviewer"],
"max_rounds":10,"reviewer_mode":"isolated"}' | python3 -B "$SKILL_DIR/scripts/check_loop.py"
# -> {"endLoop": true, "verdict": "PASS", "exitReason": "rebuttal-withdrawn-pass", ...}
```

## Text Mode (No Python)

Announce `TEXT_MODE` upfront and apply the exact validation rules, five-count sum check, Verdict Order (`1–9`), novelty calculation, and divergence narrowing by hand in the transcript. Never declare a verdict before Round 1 completes.
