# ST-000398 Test Scenarios

Story: ST-000398 (issue #398, PR #400). Scope under test: head 090326b438e33302f00ed9ef74eb00b6202d0f99.
Method: behavioral. Disposable target repositories, installed with the real lifecycle plan and apply; session start run as the installed hook command.

| ID | AC | Setup | Action | Expected |
|---|---|---|---|---|
| S1 | 1 | `core.hooksPath` = `.githooks`, empty value, global-config value | Session start | No commit-hook line; config and hooks untouched |
| S2 | 2 | Project `commit-msg` hook: plain, marker on the wrong line, symlink, directory | Session start | No commit-hook line; hook untouched |
| S3 | 1, 2 | Linked worktree of a project with its own hook | Session start | No commit-hook line |
| S4 | 3 | `git config --get core.hooksPath` fails while `rev-parse` succeeds | Session start | Line printed |
| S5 | 3 | Hooks folder cannot be resolved | Session start | Line printed |
| S6 | 3 | Read-only hooks folder; hooks path is a file | Session start | Line printed, exit 0 |
| S7 | 3 | Unparsable `.git/config`, base and head | Session start | Same output at base and head (TL ruling) |
| S8 | 4 | No hook; stale marker hook; current hook | Session start | `installed`, `updated`, silent |
| S9 | 1-4 | `deployment.py commit-hook` and `apply` for managed, failing, installed | Run command | stderr empty for managed; message for failure and install |
| S10 | 5 | Both workflow texts and generated bundle copies | Inspect against statuses | Only `skipped` reported; managed not reported |
| S11 | 6 | `changes.json`, `CHANGELOG.md`, bundle | Inspect, `build_bundle.py --check` | Entry and bullet present; bundle current |
| S12 | Regression | Base engine install, upgrade to head | Plan, apply, session start | Upgrade verifies; managed project goes silent |
| S13 | Regression | Strict mode install | S1, S2, S8 | Same as GitHub mode |

## Results (2026-12-10)

- S1 to S13: PASS. Issue comment 7573556627.
- S7: no line at base or head, per the TL ruling on AC3.
- A valueless `core.hooksPath` line is now silent (it printed "set to ``" before); git itself fails on it with `missing value`.
- Head tests against the base engine: 6 of 33 fail, so they detect the change.
- Not exercised: Windows; a live agent following the workflow texts.
