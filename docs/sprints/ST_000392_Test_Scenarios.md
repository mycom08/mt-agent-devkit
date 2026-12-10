# ST-000392 Test Scenarios - project-status skill

**Scope:** PR 403 at bf895169fc413c931c544e16ba6ea558d181adb8. **Run:** ST-000392-20261210.

| ID | Scenario | Expected | Result |
|----|----------|----------|--------|
| T1 | Canonical skills and Claude, Antigravity, Codex wrappers (devkit tree and installed targets) | Skill present and wrappers point to it | PASS |
| T2 | Six trigger phrases in skill description, devkit entrypoints and installed CLAUDE.md and AGENTS.md | All six present; bare "sprint status" is not a trigger; sprint-status unchanged | PASS |
| T3 | Orchestrator route "report working status" and its aliases | Replaced by the Project Status route; no second route remains | PASS |
| T4 | Run the devkit skill's checks read-only against this repository | Commands succeed; in-flight, label, git, CI, release, PR and stuck-story data returned | PASS |
| T5 | Roadmap "Now": umbrella issue 233 and the sprint-17 label query | Open and done counts returned (1/3 and 3/3) | PASS |
| T6 | Roadmap topic file route: title search on IDs that other issue titles also mention | Only the story's own issue is counted | NOTE: ST-000083 returns two issues, ST-000161 returns an unrelated one, ST-000137 returns duplicate issues; titles are returned, the skill does not say to filter on them |
| T7 | Strict-mode install, no stories, record, state file or remote | Local commands work; missing sources go to "not checked" | PASS |
| T8 | Target with no remote: gh queries | Non-zero exit with a reason, so listed as not checked, not "none" | PASS |
| T9 | Install base (main), then update with PR bundle, three providers, both modes | New skill and wrappers added; one routing line added to each entrypoint | PASS |
| T10 | Report order, empty sections, "not checked", read-only rule in both skills | Stated as required | PASS (inspection) |
| T11 | Workflow state paths against devkit and target runtime roots | Skill paths match where the workflows write state | PASS |
| T12 | Regression gates in a clean clone at head | All exit 0 | PASS (ST-000392-qa-gates-1) |

## Not tested

- Live fresh-session trigger trials and a full agent-produced report, on any provider (user's end-of-sprint test).
- Strict-mode report with populated story files and a feature sprint.
- Windows.
