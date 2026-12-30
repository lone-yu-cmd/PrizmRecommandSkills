#!/usr/bin/env python3
"""
Loop exit gate for the review-loop skill (claim-level contract).

Design goals:
- The gate decides the exit, not the model. Every branch returns a verdict or an
  explicit rejection; there is no "self-declared pass" path.
- Findings are claims with stable non-empty 3-field keys, so novelty is computed
  mechanically instead of trusting a self-reported count.
- Rebuttal withdrawals confirmed by the Reviewer/Verifier (`withdrawn_count`)
  resolve false positives cleanly without triggering ALL_REJECTED, while
  unresolved disputes (`rejected_count` / `waived_count`) still escalate to humans.
- A PASS cannot outrank a failed verification, and a PASS without a verification
  run is labelled honestly instead of being reported as assurance.

State persistence:
When `--state-file "$REVIEW_LOOP_DIR/state.json"` is passed, missing continuity
fields (`round`, `novelty_history`, `settled_claims`, `max_rounds`,
`reviewer_mode`, `verification`) are read from `state.json` and updated
`novelty_history`, `settled_claims`, `dimensions`, and `verification` are
atomically written back on any non-rejected call. Without `--state-file`,
callers pass all fields explicitly via stdin.
"""

import argparse
import json
import os
from pathlib import Path
import sys

DEFAULT_MAX_ROUNDS = 10
ALLOWED_REVIEWER_RESULTS = {"PASS", "NEEDS_FIXES"}
ALLOWED_REVIEWER_MODES = {"isolated", "self"}
ALLOWED_VERIFICATION = {"passed", "failed", "not-run"}
COUNT_FIELDS = (
    "accepted_count",
    "rejected_count",
    "waived_count",
    "backlog_count",
    "withdrawn_count",
)
FULL_DIMENSIONS = ["goal-alignment", "defect", "completeness", "consistency", "security"]
REDUCED_DIMENSIONS = ["goal-alignment", "defect"]


def is_non_negative_int(value):
    """Return True for non-bool integers greater than or equal to zero."""
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def normalize(text):
    """Normalize a claim component so whitespace and case do not defeat matching."""
    return " ".join(text.lower().split())


def split_entry(entry):
    """Split a pipe-delimited claim or settled entry into stripped parts."""
    return [part.strip() for part in entry.split("|")]


def claim_identity(entry):
    """Return the 3-field identity used for dedupe and novelty, or None if malformed."""
    parts = split_entry(entry)
    if len(parts) != 3 or any(not p for p in parts):
        return None
    return normalize(" | ".join(parts))


def settled_identity(entry):
    """Return the 3-field identity of a settled entry, or None if malformed."""
    parts = split_entry(entry)
    if len(parts) != 4 or any(not p for p in parts):
        return None
    return normalize(" | ".join(parts[:3]))


def settled_identities(settled_claims):
    """Collect the identities of every already-settled entry."""
    settled = set()
    for entry in settled_claims:
        identity = settled_identity(entry)
        if identity:
            settled.add(identity)
    return settled


def error_response(
    reason,
    current_round=0,
    max_rounds=DEFAULT_MAX_ROUNDS,
    novelty_history=None,
    settled_claims=None,
    independent=True,
    history_repaired=False,
    counts=None,
):
    """Build a standard non-exiting rejection response."""
    return {
        "endLoop": False,
        "verdict": None,
        "exitReason": None,
        "reason": reason,
        "round": current_round,
        "maxRounds": max_rounds,
        "independent": independent,
        "divergenceWarning": False,
        "dimensions": list(FULL_DIMENSIONS),
        "historyRepaired": history_repaired,
        "newClaimCount": 0,
        "counts": dict(counts or {}),
        "novelty_history": list(novelty_history or []),
        "settled_claims": list(settled_claims or []),
    }


def check_divergence(novelty_history):
    """True when a delta round produces strictly more new claims than the prior round, or three rounds fail to decrease."""
    if len(novelty_history) >= 2 and novelty_history[-1] > novelty_history[-2]:
        return True
    if (
        len(novelty_history) >= 3
        and novelty_history[-1] > 0
        and novelty_history[-3] <= novelty_history[-2] <= novelty_history[-1]
    ):
        return True
    return False


def check_exit_condition(data):
    """Determine whether the loop should exit. Pure function, no side effects."""
    if not isinstance(data, dict):
        return error_response("Rejected: input must be a JSON object.")

    reviewer_mode = data.get("reviewer_mode", "isolated")
    if reviewer_mode not in ALLOWED_REVIEWER_MODES:
        return error_response("Rejected: reviewer_mode must be isolated or self.")
    independent = reviewer_mode == "isolated"

    max_rounds = data.get("max_rounds", DEFAULT_MAX_ROUNDS)
    if not is_non_negative_int(max_rounds) or max_rounds < 1:
        return error_response(
            "Rejected: max_rounds must be a positive integer.", independent=independent
        )

    current_round = data.get("round", 0)
    if not is_non_negative_int(current_round) or current_round < 1:
        return error_response(
            "Rejected: cannot declare a verdict without running a review round. Round must be >= 1.",
            max_rounds=max_rounds,
            independent=independent,
        )

    raw_settled = data.get("settled_claims", [])
    if not isinstance(raw_settled, list) or not all(isinstance(item, str) for item in raw_settled):
        return error_response(
            "Rejected: settled_claims must be a list of strings.",
            current_round=current_round,
            max_rounds=max_rounds,
            independent=independent,
        )
    if any(settled_identity(entry) is None for entry in raw_settled):
        return error_response(
            "Rejected: every settled_claims entry needs exactly four non-empty fields: "
            "'<location> | <dimension> | <problem> | <evidence or reason>' — do not use '|' inside a field.",
            current_round=current_round,
            max_rounds=max_rounds,
            settled_claims=raw_settled,
            independent=independent,
        )

    raw_keys = data.get("claim_keys", [])
    if not isinstance(raw_keys, list) or not all(isinstance(item, str) for item in raw_keys):
        return error_response(
            "Rejected: claim_keys must be a list of strings.",
            current_round=current_round,
            max_rounds=max_rounds,
            settled_claims=raw_settled,
            independent=independent,
        )
    if any(claim_identity(entry) is None for entry in raw_keys):
        return error_response(
            "Rejected: every claim key needs exactly three non-empty fields: "
            "'<location> | <dimension> | <short problem>' — do not use '|' inside a field.",
            current_round=current_round,
            max_rounds=max_rounds,
            settled_claims=raw_settled,
            independent=independent,
        )

    counts = {}
    for field in COUNT_FIELDS:
        value = data.get(field, 0)
        if not is_non_negative_int(value):
            return error_response(
                f"Rejected: {field} must be a non-negative integer.",
                current_round=current_round,
                max_rounds=max_rounds,
                settled_claims=raw_settled,
                independent=independent,
            )
        counts[field] = value

    if sum(counts.values()) != len(raw_keys):
        return error_response(
            "Rejected: accepted + rejected + waived + backlog + withdrawn must equal the number of claim keys "
            f"({sum(counts.values())} != {len(raw_keys)}).",
            current_round=current_round,
            max_rounds=max_rounds,
            settled_claims=raw_settled,
            independent=independent,
            counts=counts,
        )

    raw_history = data.get("novelty_history", [])
    if not isinstance(raw_history, list) or not all(is_non_negative_int(item) for item in raw_history):
        return error_response(
            "Rejected: novelty_history must be a list of non-negative integers.",
            current_round=current_round,
            max_rounds=max_rounds,
            settled_claims=raw_settled,
            independent=independent,
            counts=counts,
        )
    novelty_history = list(raw_history)

    reviewer_result = data.get("reviewer_result")
    if reviewer_result not in ALLOWED_REVIEWER_RESULTS:
        return error_response(
            "Rejected: reviewer_result must be PASS or NEEDS_FIXES.",
            current_round=current_round,
            max_rounds=max_rounds,
            settled_claims=raw_settled,
            independent=independent,
            counts=counts,
        )

    verification = data.get("verification", "not-run")
    if verification not in ALLOWED_VERIFICATION:
        return error_response(
            "Rejected: verification must be passed, failed, or not-run.",
            current_round=current_round,
            max_rounds=max_rounds,
            settled_claims=raw_settled,
            independent=independent,
            counts=counts,
        )

    if reviewer_result == "PASS" and (raw_keys or any(counts.values())):
        return error_response(
            "Rejected: PASS must have no claim keys and zero counts.",
            current_round=current_round,
            max_rounds=max_rounds,
            settled_claims=raw_settled,
            independent=independent,
            counts=counts,
        )

    if reviewer_result == "NEEDS_FIXES" and not raw_keys:
        return error_response(
            "Rejected: NEEDS_FIXES with no claim keys is inconsistent. Report the real claims.",
            current_round=current_round,
            max_rounds=max_rounds,
            settled_claims=raw_settled,
            independent=independent,
            counts=counts,
        )

    # History continuity: exactly one novelty entry per completed round.
    expected_history_len = current_round - 1
    if len(novelty_history) < expected_history_len:
        return error_response(
            f"Rejected: novelty_history has {len(novelty_history)} entries but round {current_round} "
            f"requires {expected_history_len}. Pass back the novelty_history from the previous gate call.",
            current_round=current_round,
            max_rounds=max_rounds,
            settled_claims=raw_settled,
            independent=independent,
            counts=counts,
        )
    history_repaired = len(novelty_history) > expected_history_len
    if history_repaired:
        novelty_history = novelty_history[:expected_history_len]

    settled = settled_identities(raw_settled)
    new_claim_count = len(
        {claim_identity(entry) for entry in raw_keys if claim_identity(entry) not in settled}
    )
    novelty_history.append(new_claim_count)
    divergence_warning = check_divergence(novelty_history)
    dimensions = list(REDUCED_DIMENSIONS) if divergence_warning else list(FULL_DIMENSIONS)

    common = {
        "endLoop": True,
        "round": current_round,
        "maxRounds": max_rounds,
        "independent": independent,
        "divergenceWarning": divergence_warning,
        "dimensions": dimensions,
        "historyRepaired": history_repaired,
        "newClaimCount": new_claim_count,
        "counts": counts,
        "novelty_history": novelty_history,
        "settled_claims": raw_settled,
    }

    if reviewer_result == "PASS":
        if verification == "failed":
            return {
                **common,
                "verdict": "VERIFICATION_FAILED",
                "exitReason": "verification-failed",
                "reason": (
                    f"Round {current_round}: Reviewer returned PASS but the last verification run failed. "
                    "A failed check outranks a reviewer verdict."
                ),
            }
        if verification == "not-run":
            return {
                **common,
                "verdict": "PASS_UNVERIFIED",
                "exitReason": "reviewer-pass-unverified",
                "reason": (
                    f"Round {current_round}: Reviewer returned PASS with no verification run. "
                    "The review is unverified, not proven."
                ),
            }
        return {
            **common,
            "verdict": "PASS",
            "exitReason": "reviewer-pass",
            "reason": f"Round {current_round}: Reviewer returned PASS and verification passed",
        }

    if counts["accepted_count"] == 0:
        if verification == "failed":
            return {
                **common,
                "verdict": "VERIFICATION_FAILED",
                "exitReason": "verification-failed",
                "reason": (
                    f"Round {current_round}: no claim was accepted to fix, and the last verification run failed. "
                    "A failed check outranks a no-accepted-claims exit."
                ),
            }
        if (
            counts["rejected_count"] == 0
            and counts["waived_count"] == 0
            and (counts["backlog_count"] > 0 or counts["withdrawn_count"] > 0)
        ):
            if counts["backlog_count"] > 0:
                detail = (
                    f"{counts['backlog_count']} non-blocking backlog item(s)"
                    + (
                        f" and {counts['withdrawn_count']} reviewer-withdrawn false positive(s)"
                        if counts["withdrawn_count"] > 0
                        else ""
                    )
                )
                if verification == "not-run":
                    return {
                        **common,
                        "verdict": "PASS_UNVERIFIED",
                        "exitReason": "backlog-only-unverified",
                        "reason": f"Round {current_round}: only {detail} remained with no verification run.",
                    }
                return {
                    **common,
                    "verdict": "PASS",
                    "exitReason": "backlog-only-pass",
                    "reason": f"Round {current_round}: only {detail} remained and verification passed",
                }
            # Pure rebuttal-withdrawn pass (backlog_count == 0, withdrawn_count > 0)
            if verification == "not-run":
                return {
                    **common,
                    "verdict": "PASS_UNVERIFIED",
                    "exitReason": "rebuttal-withdrawn-unverified",
                    "reason": (
                        f"Round {current_round}: all {counts['withdrawn_count']} claim(s) were withdrawn "
                        "after reviewer/verifier rebuttal re-confirmation with no verification run."
                    ),
                }
            return {
                **common,
                "verdict": "PASS",
                "exitReason": "rebuttal-withdrawn-pass",
                "reason": (
                    f"Round {current_round}: all {counts['withdrawn_count']} claim(s) were withdrawn "
                    "after reviewer/verifier rebuttal re-confirmation and verification passed"
                ),
            }
        return {
            **common,
            "verdict": "ALL_REJECTED",
            "exitReason": "no-accepted-claims",
            "reason": (
                f"Round {current_round}: no claim was accepted "
                f"({counts['rejected_count']} rejected, {counts['waived_count']} waived, "
                f"{counts['backlog_count']} backlogged, {counts['withdrawn_count']} withdrawn)"
            ),
        }

    if current_round >= max_rounds:
        return {
            **common,
            "verdict": "NEEDS_FIXES",
            "exitReason": "max-rounds",
            "reason": (
                f"Hard limit: max {max_rounds} rounds reached with {counts['accepted_count']} "
                "accepted claim(s) not yet fixed"
            ),
        }

    return {
        **common,
        "endLoop": False,
        "verdict": None,
        "exitReason": None,
        "reason": (
            f"Round {current_round}: {counts['accepted_count']} claim(s) accepted, "
            f"{new_claim_count} new; continuing to round {current_round + 1}"
        ),
    }


STATE_SYNC_KEYS = (
    "round",
    "novelty_history",
    "settled_claims",
    "max_rounds",
    "reviewer_mode",
    "verification",
)


def load_and_merge_state(data, state_path):
    """Merge missing caller-state fields from state_path into data."""
    if not state_path or not state_path.exists():
        return None
    state_data = json.loads(state_path.read_text(encoding="utf-8"))
    if not isinstance(state_data, dict):
        raise ValueError("state file must contain a JSON object")
    if isinstance(data, dict):
        for key in STATE_SYNC_KEYS:
            if key not in data and key in state_data:
                data[key] = state_data[key]
    return state_data


def persist_state(state_path, state_data, data, result):
    """Atomically write updated gate fields back to state_path when the call succeeded."""
    if state_path is None or state_data is None:
        return
    reason = str(result.get("reason", ""))
    if result.get("verdict") is None and reason.startswith("Rejected:"):
        return
    state_data["novelty_history"] = result["novelty_history"]
    state_data["settled_claims"] = result["settled_claims"]
    state_data["dimensions"] = result["dimensions"]
    state_data["verification"] = data.get(
        "verification", state_data.get("verification", "not-run")
    )
    payload = json.dumps(state_data, indent=2) + "\n"
    tmp_path = state_path.with_name(f".{state_path.name}.{os.getpid()}.tmp")
    try:
        tmp_path.write_text(payload, encoding="utf-8")
        os.replace(tmp_path, state_path)
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--state-file",
        type=Path,
        default=None,
        help="Optional state.json path to read missing loop fields from and update in place.",
    )
    args = parser.parse_args()

    try:
        data = json.load(sys.stdin)
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        print(
            json.dumps(
                {
                    "endLoop": False,
                    "verdict": None,
                    "exitReason": None,
                    "reason": f"Invalid JSON input: {e}",
                    "round": 0,
                    "maxRounds": DEFAULT_MAX_ROUNDS,
                    "independent": True,
                    "divergenceWarning": False,
                    "dimensions": list(FULL_DIMENSIONS),
                    "historyRepaired": False,
                    "newClaimCount": 0,
                    "counts": {},
                    "novelty_history": [],
                    "settled_claims": [],
                }
            )
        )
        sys.exit(1)

    state_data = None
    if args.state_file is not None:
        try:
            state_data = load_and_merge_state(data, args.state_file)
        except (OSError, json.JSONDecodeError, ValueError) as e:
            print(json.dumps(error_response(f"Invalid state file: {e}")))
            sys.exit(1)

    result = check_exit_condition(data)
    persist_state(args.state_file, state_data, data, result)
    print(json.dumps(result))


def _configure_utf8_stdio():
    try:
        sys.stdin.reconfigure(encoding="utf-8", errors="strict")
    except (AttributeError, ValueError):
        pass
    for _stream in (sys.stdout, sys.stderr):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


if __name__ == "__main__":
    _configure_utf8_stdio()
    main()
