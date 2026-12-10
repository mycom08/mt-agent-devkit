# ST-000394 Test Scenarios: Post-Sync Read-Only Audit

Story: issue #394. PR: #402. Tested head: c0206d8f013ae649b87de5a7288793d36fc3e691.

All installs use disposable local targets and the local bundle. No auditor is spawned, no sync runs from GitHub and no issue is filed.

| ID | AC | Scenario | Expected | Result |
|----|----|----------|----------|--------|
| T01 | 1 | Read the shared sync workflow in repo and project-root installs | Audit is the last section, after re-plan and commit-hook, and can be declined | PASS |
| T02 | 2 | Inspect the prompt, the installed definition and the wrapper list | No role instructions or roster entry; prompt in the workflow; no orchestrator conclusions | PASS |
| T03 | 3 | Compare with the legacy Stage 4; run the merged-file command on an upgrade plan | Shared workflow replaces Stage 4; drift check lists adapted create/replace files | PASS |
| T04 | 4 | Snapshot the target, run every script command in the prompt, snapshot again | Tree unchanged; writes and mutations forbidden in the prompt | PASS |
| T05 | 5 | Walk checks 1 to 4 against the AC list; read CHANGELOG.md at a release tag | All four subjects covered; release notes readable | PASS |
| T06 | 6 | Run verify and the stock/project command; then edit a stock file | Exit 0 and files marked; the edit exits 2 and names the file | PASS |
| T07 | 7 | Install claude (repo, project-root, strict); upgrade from the main bundle; run telemetry on a fake transcript | Definition has Read, Grep, Glob, Bash and sonnet; the plan shows its create operation; usage recorded; missing transcript exits 1 | PASS |
| T08 | 8 | Install codex and antigravity | No definition installed; the workflow states they have no tool control | PASS |
| T09 | 9, 10 | Read the report format and the Findings section | Severity, three origins, Not verified list, nothing fixed | PASS |
| T10 | 11 | Read the upstream step; check the label on the devkit repo | Asks first; label exists; strict or unauthenticated gh does not file | PASS |
| T11 | 12 | Run bundle --check; inspect changes.json and CHANGELOG.md | Current snapshot entry, bullet and current bundle | See gate run ST-000394-qa-gates-1 |

## Edge Cases

| ID | Case | Observed |
|----|------|----------|
| E01 | Entrypoint and .gitignore merged in the upgrade | Recorded adapted false: marked stock and absent from the drift list; reached only through the Facts path list |
| E02 | Upgrade from the previous release, whose installed workflow has no audit step and no re-read instruction | Not tested live: whether the audit is offered in that same sync |
| E03 | Merged-file command with no plan files | Prints an empty line |

## Not Tested (needs a live run)

- An auditor spawn: tool limit enforcement, model, report quality, real token use.
- A real sync from GitHub, the re-plan flow and the offer or decline interaction.
- Filing an upstream issue.
- Windows.
