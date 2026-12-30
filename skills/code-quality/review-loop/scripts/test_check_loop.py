#!/usr/bin/env python3
"""
Contract tests for check_loop.py.

Run after touching the gate or its contract:
    python3 -B "$SKILL_DIR/scripts/test_check_loop.py"

Exits 0 when every case matches, 1 otherwise. No external dependencies.
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

GATE = Path(__file__).with_name("check_loop.py")


def call(payload):
    result = subprocess.run(
        [sys.executable, "-B", str(GATE)], input=json.dumps(payload), capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    return result.returncode, (json.loads(result.stdout) if result.stdout.strip() else None)


def claims(*keys, accepted=0, rejected=0, waived=0, backlog=0, withdrawn=0, **overrides):
    payload = {
        "reviewer_result": "NEEDS_FIXES",
        "round": 1,
        "claim_keys": list(keys),
        "accepted_count": accepted,
        "rejected_count": rejected,
        "waived_count": waived,
        "backlog_count": backlog,
        "withdrawn_count": withdrawn,
        "verification": "not-run",
        "novelty_history": [],
        "settled_claims": [],
        "max_rounds": 10,
        "reviewer_mode": "isolated",
    }
    payload.update(overrides)
    return payload


PASS = {"reviewer_result": "PASS", "claim_keys": [], "accepted_count": 0}

CASES = [
    (
        "PASS with a passing verification",
        claims(**PASS, verification="passed"),
        lambda o: o["endLoop"] and o["verdict"] == "PASS" and len(o["dimensions"]) == 5,
    ),
    (
        "PASS without a verification run is labelled unverified",
        claims(**PASS, verification="not-run"),
        lambda o: o["verdict"] == "PASS_UNVERIFIED",
    ),
    (
        "failed verification outranks a PASS",
        claims(**PASS, verification="failed"),
        lambda o: o["endLoop"] and o["verdict"] == "VERIFICATION_FAILED",
    ),
    (
        "accepted work continues",
        claims("src/a.ts:10 | defect | null deref", accepted=1),
        lambda o: not o["endLoop"] and o["newClaimCount"] == 1 and o["novelty_history"] == [1],
    ),
    (
        "waived claims end as ALL_REJECTED",
        claims("src/a.ts:10 | defect | null deref", waived=1, verification="passed"),
        lambda o: o["verdict"] == "ALL_REJECTED",
    ),
    (
        "backlogged-only claims with passing verification exit as PASS",
        claims("src/a.ts:10 | consistency | naming", backlog=1, verification="passed"),
        lambda o: o["endLoop"] and o["verdict"] == "PASS" and o["exitReason"] == "backlog-only-pass",
    ),
    (
        "backlogged-only claims without verification exit as PASS_UNVERIFIED",
        claims("src/a.ts:10 | consistency | naming", backlog=1, verification="not-run"),
        lambda o: o["endLoop"] and o["verdict"] == "PASS_UNVERIFIED" and o["exitReason"] == "backlog-only-unverified",
    ),
    (
        "backlog-only claims with failed verification exit as VERIFICATION_FAILED",
        claims("src/a.ts:10 | consistency | naming", backlog=1, verification="failed"),
        lambda o: o["endLoop"] and o["verdict"] == "VERIFICATION_FAILED",
    ),
    (
        "rebuttal-withdrawn claims with passing verification exit as PASS",
        claims("src/a.ts:10 | security | missing auth", withdrawn=1, verification="passed"),
        lambda o: o["endLoop"] and o["verdict"] == "PASS" and o["exitReason"] == "rebuttal-withdrawn-pass",
    ),
    (
        "rebuttal-withdrawn claims without verification exit as PASS_UNVERIFIED",
        claims("src/a.ts:10 | security | missing auth", withdrawn=1, verification="not-run"),
        lambda o: o["endLoop"]
        and o["verdict"] == "PASS_UNVERIFIED"
        and o["exitReason"] == "rebuttal-withdrawn-unverified",
    ),
    (
        "rebuttal-withdrawn + backlog with passing verification exit as PASS",
        claims(
            "src/a.ts:10 | security | missing auth",
            "src/a.ts:20 | consistency | naming",
            withdrawn=1,
            backlog=1,
            verification="passed",
        ),
        lambda o: o["endLoop"] and o["verdict"] == "PASS" and o["exitReason"] == "backlog-only-pass",
    ),
    (
        "rebuttal-withdrawn + failed verification exits VERIFICATION_FAILED",
        claims("src/a.ts:10 | security | missing auth", withdrawn=1, verification="failed"),
        lambda o: o["endLoop"] and o["verdict"] == "VERIFICATION_FAILED",
    ),
    (
        "withdrawn + unresolved rejected still exits ALL_REJECTED",
        claims(
            "src/a.ts:10 | security | missing auth",
            "src/a.ts:20 | defect | race",
            withdrawn=1,
            rejected=1,
            verification="passed",
        ),
        lambda o: o["endLoop"] and o["verdict"] == "ALL_REJECTED",
    ),
    (
        "rejected or waived claims with backlog still end as ALL_REJECTED",
        claims(
            "src/a.ts:10 | defect | x",
            "src/a.ts:20 | consistency | y",
            rejected=1,
            backlog=1,
            verification="passed",
        ),
        lambda o: o["endLoop"] and o["verdict"] == "ALL_REJECTED",
    ),
    (
        "failed verification outranks no-accepted-claims exit",
        claims("src/a.ts:10 | defect | x", rejected=1, verification="failed"),
        lambda o: o["endLoop"] and o["verdict"] == "VERIFICATION_FAILED",
    ),
    (
        "round-2 delta spike triggers divergence immediately",
        claims("a | defect | a", "b | defect | b", accepted=2, round=2, novelty_history=[1]),
        lambda o: o["divergenceWarning"] and o["dimensions"] == ["goal-alignment", "defect"],
    ),
    (
        "round limit yields NEEDS_FIXES",
        claims("src/a.ts:10 | defect | x", accepted=1, round=3, max_rounds=3, novelty_history=[2, 1]),
        lambda o: o["verdict"] == "NEEDS_FIXES" and "not yet fixed" in o["reason"],
    ),
    (
        "a settled claim is not novelty",
        claims(
            "src/a.ts:10 | Defect | null   deref",
            rejected=1,
            round=2,
            novelty_history=[1],
            settled_claims=["src/a.ts:10 | defect | null deref | impossible state, see src/a.ts:20"],
        ),
        lambda o: o["newClaimCount"] == 0 and o["novelty_history"] == [1, 0],
    ),
    (
        "rising novelty narrows the dimensions",
        claims(
            "a | defect | a",
            "b | defect | b",
            "c | defect | c",
            "d | defect | d",
            accepted=4,
            round=4,
            novelty_history=[1, 2, 3],
        ),
        lambda o: o["divergenceWarning"] and o["dimensions"] == ["goal-alignment", "defect"],
    ),
    (
        "three non-decreasing non-zero rounds trigger divergence",
        claims("a | defect | a", accepted=1, round=3, novelty_history=[1, 1]),
        lambda o: o["divergenceWarning"] and o["dimensions"] == ["goal-alignment", "defect"],
    ),
    (
        "three zero-novelty rounds do not trigger divergence",
        claims(**PASS, round=3, novelty_history=[0, 0], verification="passed"),
        lambda o: not o["divergenceWarning"] and len(o["dimensions"]) == 5,
    ),
    (
        "a short novelty history is rejected",
        claims("a | defect | a", accepted=1, round=3),
        lambda o: o["verdict"] is None and "requires 2" in o["reason"],
    ),
    (
        "stale novelty history is repaired",
        claims("a | defect | a", accepted=1, round=2, novelty_history=[1, 9, 9]),
        lambda o: o["historyRepaired"] and o["novelty_history"] == [1, 1],
    ),
    (
        "counts must sum to the claim count",
        claims("a | defect | a"),
        lambda o: o["verdict"] is None and "must equal the number of claim keys" in o["reason"],
    ),
    (
        "PASS cannot carry claims",
        claims("a | defect | a", accepted=1, reviewer_result="PASS"),
        lambda o: o["verdict"] is None and "PASS must have no claim keys" in o["reason"],
    ),
    (
        "NEEDS_FIXES cannot be empty",
        claims(accepted=0),
        lambda o: o["verdict"] is None and "no claim keys is inconsistent" in o["reason"],
    ),
    (
        "verification must be a known state",
        claims("a | defect | a", accepted=1, verification="maybe"),
        lambda o: o["verdict"] is None and "verification must be" in o["reason"],
    ),
    (
        "claim identity needs three non-empty fields",
        claims("src/a.ts:10 | defect"),
        lambda o: o["verdict"] is None and "claim key needs" in o["reason"],
    ),
    (
        "claim identity rejects empty middle field",
        claims("src/a.ts:10 |   | missing dim", accepted=1),
        lambda o: o["verdict"] is None and "non-empty fields" in o["reason"],
    ),
    (
        "settled entries need four non-empty fields",
        claims("a | defect | a", accepted=1, settled_claims=["src/a.ts:10 | defect | msg |   "]),
        lambda o: o["verdict"] is None and "settled_claims entry needs" in o["reason"],
    ),
    (
        "a claim key with a stray pipe is rejected",
        claims("src/a.ts:10 | defect | null deref | stray note", accepted=1),
        lambda o: o["verdict"] is None and "exactly three non-empty fields" in o["reason"],
    ),
    (
        "booleans are not counts",
        claims("a | defect | a", accepted=True),
        lambda o: o["verdict"] is None and "accepted_count" in o["reason"],
    ),
    (
        "self review is not independent",
        claims("a | defect | a", accepted=1, reviewer_mode="self"),
        lambda o: o["independent"] is False,
    ),
    (
        "counts are echoed for the summary",
        claims("a | defect | x", "b | defect | y", "c | consistency | z", accepted=2, backlog=1),
        lambda o: not o["endLoop"]
        and o["counts"]["accepted_count"] == 2
        and o["counts"]["withdrawn_count"] == 0
        and o["newClaimCount"] == 3,
    ),
]


def main():
    failures = 0
    for name, payload, check in CASES:
        _, output = call(payload)
        ok = output is not None and check(output)
        print(("PASS" if ok else "FAIL"), name, "" if ok else output)
        failures += 0 if ok else 1

    result = subprocess.run(
        [sys.executable, "-B", str(GATE)], input="{not json", capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    output = json.loads(result.stdout)
    ok = result.returncode == 1 and output["endLoop"] is False and output["verdict"] is None
    print(("PASS" if ok else "FAIL"), "invalid JSON exits non-zero without a verdict")
    failures += 0 if ok else 1

    with tempfile.TemporaryDirectory() as tmp:
        state_file = Path(tmp) / "state.json"
        state_file.write_text(
            json.dumps(
                {
                    "round": 2,
                    "novelty_history": [1],
                    "settled_claims": ["src/old.ts:1 | consistency | style | backlog: minor"],
                    "verification": "passed",
                    "max_rounds": 10,
                    "reviewer_mode": "isolated",
                    "dimensions": ["goal-alignment", "defect", "completeness", "consistency", "security"],
                }
            ),
            encoding="utf-8",
        )
        state_payload = {
            "reviewer_result": "NEEDS_FIXES",
            "claim_keys": ["src/a.ts:10 | defect | null check", "src/b.ts:20 | defect | leak"],
            "accepted_count": 2,
            "rejected_count": 0,
            "waived_count": 0,
            "backlog_count": 0,
        }
        state_run = subprocess.run(
            [sys.executable, "-B", str(GATE), "--state-file", str(state_file)],
            input=json.dumps(state_payload),
            capture_output=True,
            text=True, encoding="utf-8", errors="replace"
         )
        state_out = json.loads(state_run.stdout)
        persisted = json.loads(state_file.read_text(encoding="utf-8"))
        state_ok = (
            state_run.returncode == 0
            and state_out["novelty_history"] == [1, 2]
            and state_out["divergenceWarning"] is True
            and persisted["novelty_history"] == [1, 2]
            and persisted["dimensions"] == ["goal-alignment", "defect"]
        )
        print(("PASS" if state_ok else "FAIL"), "--state-file merges and persists loop state", "" if state_ok else state_out)
        failures += 0 if state_ok else 1

    # Strict UTF-8 Chinese stdin roundtrip & invalid UTF-8 byte rejection
    zh_payload = claims(
        "src/中文模块.py:10 | defect | 中文边界问题",
        accepted=1,
        settled_claims=["src/旧.py:1 | consistency | 命名 | withdrawn: 既有约定"],
    )
    zh_run = subprocess.run(
        [sys.executable, "-B", str(GATE)],
        input=json.dumps(zh_payload, ensure_ascii=False).encode("utf-8"),
        capture_output=True,
    )
    zh_out = json.loads(zh_run.stdout.decode("utf-8")) if zh_run.stdout.strip() else None
    zh_ok = (
        zh_run.returncode == 0
        and zh_out is not None
        and zh_out["settled_claims"] == ["src/旧.py:1 | consistency | 命名 | withdrawn: 既有约定"]
    )
    print(("PASS" if zh_ok else "FAIL"), "strict UTF-8 Chinese stdin roundtrip", "" if zh_ok else zh_out)
    failures += 0 if zh_ok else 1

    bad_utf8 = subprocess.run(
        [sys.executable, "-B", str(GATE)],
        input=b'{"reviewer_result": "\xff\xfe"}',
        capture_output=True,
    )
    bad_utf8_ok = bad_utf8.returncode == 1
    print(("PASS" if bad_utf8_ok else "FAIL"), "invalid UTF-8 stdin bytes rejected strictly")
    failures += 0 if bad_utf8_ok else 1

    print(f"{len(CASES) + 4} cases, {failures} failure(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
