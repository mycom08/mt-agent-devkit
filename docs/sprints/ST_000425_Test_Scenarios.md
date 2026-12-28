# ST-000425 Test Scenarios

Head tested: `329f0333b0111c61311b717f2605cba3be6faaa6`; T11 re-checked at `f4a01825ef7467ee2532da539be5d21b6017a737` (only `changes.json` changed). All runs use scratch targets; no label or issue writes.

| ID | AC | Scenario | Expected | Result |
|----|----|----------|----------|--------|
| T1 | 1 | Causes comment on the issue precedes design approval | Recorded | PASS |
| T2 | 2 | Two-story sprint with fix and re-check rounds, installed layout | One row, expected entry and clean record per stage; state written; gate `final` clear; `gh` only reads labels | PASS |
| T3 | 2 | Wrong label at start; strict mode story file | Exit 3, nothing written; no `gh` call, status unchanged | PASS |
| T4 | 2 | No worker report | Retro `unknown`, closure blocked | PASS |
| T5 | 3 | Real worker transcript, fresh and resumed | Times and usage from the stage's own interval | PASS |
| T6 | 3 | Interrupted stage, late closure, aggregate | Times null and listed; partial duration total is null | PASS |
| T7 | 4 | Missing row, missing record, missing expected entry, done story without closing rows | Blocked; clear after repair or late closure | PASS |
| T8 | 5 | `python -m unittest scripts.test.test_stage_transition` covers the six cases | All pass | PASS |
| T9 | 2 | Pending session, stale stage | Exit 4 and exit 2; stage not rewritten | PASS |
| T10 | 6 | Compare devkit and template change sets | Only earlier provider-wording differences | PASS |
| T11 | 7 | Each changed shipped file has a current `changes.json` description | All listed | PASS (FAIL at first head: three provider adapters missing) |
| T12 | 2 | Antigravity, Codex and devkit mirror, script level | Full story, gate clear | PASS |

Not tested: native Antigravity and Codex runtimes; a live orchestrator pipeline run.
