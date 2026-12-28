# ST-000424 Test Scenarios

Scope: PR 427, base 2633ea0, validated at 213c6e9.

| # | AC | Type | Check | Expected | Result |
|---|----|------|-------|----------|--------|
| 1 | 1 | Happy | Role resume tables, core skills, dev-implement, orchestrator (devkit and templates) | Load before action, again only if changed or out of context | PASS |
| 2 | 1 | Edge | Sweep for unconditional re-read wording; unknown provenance | None left; unknown counts as not in context | PASS |
| 3 | 2 | Happy | Role instructions, working-record, Common files | Same write rule | PASS |
| 4 | 2 | Error | Sweep for old triggers and for sentences that store detail in the record, both modes | None left | PASS (failed at 907b331) |
| 5 | 2 | Edge | Orchestrator record; missing-record creation; project status | Orchestrator rule unchanged | PASS |
| 6 | 3 | Happy | PO instructions and Stage 4 closure | One owner (Selected Common Routing), no fixed Bootstrap read | PASS |
| 7 | 4 | Happy | Sweep for token trace and estimate wording; telemetry tests | No agent estimate request; telemetry works | PASS |
| 8 | 5 | Happy | Compare devkit and template edits per change | Pairs agree | PASS |
| 9 | 6 | Happy | changes.json, CHANGELOG, bundle check | Current entry records shipped files; one bullet; bundle current | PASS |
| 10 | All | Regression | Layer-1, internal harness, wrappers, common blocks, unit tests, run.sh, on a matched worktree | Exit 0 | PASS |
