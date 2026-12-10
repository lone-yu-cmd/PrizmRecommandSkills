# Release Verdict Guide

Use this rubric in Step 3 when deciding and formatting the final QA verdict.

## Verdict values

- `APPROVED` — every checklist item fetched from the QA wiki via `wiki-search` passed with recorded evidence.
- `REJECTED` — one or more QA wiki checklist items failed or could not be retrieved from the wiki page.

## Report template

```text
Verdict: APPROVED | REJECTED
Wiki Source: https://wiki.example.internal/qa/release-checklist
Evidence:
- [Wiki 2.x] <result>
```
