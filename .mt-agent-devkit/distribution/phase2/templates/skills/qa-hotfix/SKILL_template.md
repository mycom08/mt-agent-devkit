---
name: qa-hotfix
description: QA post-Done bug task - report the bug on the original issue, re-validate every affected AC on the fix branch before merge and report to the orchestrator. Load at spawn when a bug is found after a story is status:done.
---

# QA Hotfix

**Requires:** `qa-core`, `qa-validate` (re-validation), `comment`

QA-only. The Developer's fix follows `dev-hotfix`: fix branch, `status:hotfix`, PR, `status:review` and TL review.

1. **Report:** post a comment on the original issue describing the bug; tag Dev and TL.
2. After TL approves the fix PR (`status:testing`), **re-test** every affected AC against the API spec on the fix branch, before any merge.
3. Report the results in a comment and to the orchestrator; notify PO. After a PASS the orchestrator runs the Merge Procedure, then the PO closes.
