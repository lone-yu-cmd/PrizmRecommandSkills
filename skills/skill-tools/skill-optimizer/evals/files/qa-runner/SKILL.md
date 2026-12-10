---
name: "qa-runner"
description: "Run release QA verification by fetching test cases from the team QA wiki via wiki-search and issuing APPROVED or REJECTED verdicts."
---

# QA Runner

Verify a release candidate against the team's QA checklist and emit a final verdict.

## Step 1 — Load test cases

1. Open the team QA wiki page (`https://wiki.example.internal/qa/release-checklist`) using the `wiki-search` tool.
2. Copy the numbered checklist items from sections 2.1 through 2.4 of the QA wiki page into your working notes.

## Step 2 — Execute checks

1. Run each checklist item from the QA wiki page against the release build.
2. Record pass/fail evidence for every item alongside its wiki section number.

## Step 3 — Emit verdict

Read `references/verdict-guide.md` when formatting the final release verdict.

Return `APPROVED` when all wiki checklist items pass; otherwise return `REJECTED` with the failing wiki item numbers.
