# ST-000377 Test Scenarios

**Story:** ST-000377 - PR-create hook and standard PR form
**Under test:** PR 386, head `187354c2f745ca21eb265a103c065a9dc4dea399`
**Host:** Linux, `python3` only. Native Antigravity (issue 385) and Windows are out of scope.

Hook behaviour is exercised by feeding hook input JSON to the configured commands. No PR is created.

| ID | AC | Scenario | Expected |
|---|---|---|---|
| S1 | 1 | Story branch: correct title and link; missing title; `--fill`; wrong story ID; no `[FEATURE]`; empty rest; `gh pr new`; short flags | Only the correct form passes |
| S2 | 1 | Non-story branch, `--help`, `--dry-run`, `gh pr view`, quoted text mentioning `gh pr create` | Passes |
| S3 | 1 | `--head` naming a story or a non-story branch; no cwd in the payload | Judged by the named branch, else by the project branch |
| S4 | 2 | One documented `gh pr create` form; every PR-opening role, orchestrator workflow and installed target loads it | One owner, no second form |
| S5 | 3 | Standard form, placeholders filled, fed to each configured command (Claude, Antigravity), with the configured working directory | No deny |
| S6 | 4 | `--body-file $VAR/body.md`, `--body "$VAR"`, `--body "$(cat body.md)"` | "cannot read body" with fix, no missing-link message |
| S7 | 5 | Readable body without `Closes/Refs` (file, literal, heredoc, link only in code) | Denied with the missing-link message |
| S8 | 6 | Other unreadable bodies (missing file, stdin, unknown pipe); body with bare numbers | Unreadable denied; bare numbers allowed; documented |
| S9 | 7 | Analyze Requirements draft PR instruction, template and bundle | `Refs`, loads the standard form |
| S10 | 8 | Scratch install and upgrade from a previous release with a project's own hook settings, both providers and modes | Hook ships, own settings kept |
| S11 | 8 | Hook cannot start (missing script, missing interpreter, bad input) for each configured command | Exit 0, no deny |
| S12 | 9 | Test suite covers S1-S8; mutation check that tests fail when a rule is removed | Tests pass at head, fail under mutation |
| S13 | 10 | `changes.json`, `CHANGELOG.md`, all pre-PR gates in a detached worktree, CI at head | All exit 0 |
| S14 | 6 | Other spellings of an unreadable body: backtick substitution, `"$1"`, `"$@"`, `${VAR}`, `<(...)`, `$(<file)`, PowerShell `(Get-Content ...)` | "cannot read body" |

## Results at 187354c (2026-11-30)

- PASS: S1-S7, S9-S13.
- FAIL: S14 (and so AC6). Backtick substitution, `"$1"` and `"$@"` are denied with the missing `Closes/Refs` message instead of "cannot read body". The other S14 spellings and S8 pass.
- Report: issue comment 7266409298. No sign-off; re-run S14 and the hook tests after the fix.
- Not verified: native Antigravity (issue 385), Windows, a real `gh pr create`.

## Re-check at 45c55b1 (2026-11-30)

| ID | AC | Scenario | Result |
|---|---|---|---|
| S14 | 6 | Failed spellings plus same-class cases (variable, here-document, here-string, PowerShell expanding here-string), both providers | PASS |
| S15 | 6 | Literal, escaped and single-quoted text stays readable; a readable link beside a run-time value passes | PASS |
| S16 | 9 | New tests run against the 187354c script | PASS (they fail there) |
| S1-S13 | 1-10 | Probe matrix, install and upgrade matrix, gates, CI | PASS |

- Signed off: issue comment 7266760280.
- Accepted gap (TL, non-blocking): a `--head` value written with backticks is read as a literal branch, so the command is not checked.
- Still not verified: native Antigravity (issue 385), Windows, a real `gh pr create`; upgrades used the head engine.
