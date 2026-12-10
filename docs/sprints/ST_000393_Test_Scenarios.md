# ST-000393 Test Scenarios: Role Tool Limits

**Story:** ST-000393 (issue 393, PR 401)
**Revision tested:** 489605965e34c336a387ca0bc7bd97e5e732a5e1; docs delta re-checked at e23bb4cd38d6e932d0d4d378b01ec009476cf325 (base eda6211bf4816039e4ab8bf96f773ba39af512f7)
**Date:** 2026-12-10
**Environment:** Linux, Claude Code 2.1.341, local clones. Windows not tested.
**Sign-off:** all 8 AC PASS, after the user-approved testbed run T004 (testbed issue 14).

## Scenarios

| ID | AC | Scenario | Expected | Result |
|---|---|---|---|---|
| T1 | 2 | Install the bundle (github and strict), read all six Claude wrappers; read the six devkit wrappers | Each declares `disallowedTools` | PASS |
| T2 | 3 | Search instructions, skills, workflows and templates for use of Artifact or NotebookEdit | No role procedure needs a blocked tool | PASS |
| T3 | 3 | Session agent listing and own tool list on the PR branch | Role agents show only the blocked names; Skill and browser tools listed | PASS |
| T4 | 4 | Base install, add `agent_tools`, plan with the old engine, then with the new engine | Stock limits first, override on the second plan, settings file unchanged | PASS |
| T5 | 4 | Repeat sync, then remove the settings file | No-op, then stock limits restored | PASS |
| T6 | 4 | Fresh install with the setting already present | Override rendered; empty list removes the line | PASS |
| T7 | 4, 5 | Invalid entry for one role, unknown role key, valid entry for another | Reported; invalid role keeps default; valid override applies | PASS |
| T8 | 4 | Hand-edit a wrapper on a base install, upgrade with old and new engine | `divergent or unknown baseline`; file untouched | PASS |
| T9 | 4 | Resolve `po_execution`, `sprint_capacity`, `agent_models` with `agent_tools` present | Resolvers unaffected | PASS |
| T10 | 5 | Run `AgentToolsTests` (7), then disable rendering, name validation and own-override exemption one at a time | Tests pass unmutated, fail for each mutation | PASS |
| T11 | 6 | Read the installed and devkit Workflow Guide; compare with the Claude Code docs for `enableArtifact`, `permissions.deny`, `disallowedTools` | Options listed and consistent with the docs | PASS |
| T12 | 8 | Read both Workflow Guides and `project_settings.py` | Antigravity and Codex stated as having no equivalent control | PASS |
| T13 | 1, 7 | Recompute each role's first-request context from the T004 transcripts; read each agent's largest blocks | About 25,475 before, 18,895 after, blocks named | PASS |
| T14 | 3, 7 | Compare the tool definitions sent per role before and after; use the main session as control | Only claude-artifacts tools removed (plus NotebookEdit for PO and BA); Skill and browser tools kept; main session unchanged | PASS |

## Finding (resolved)

The Workflow Guide said every other tool stays available, but blocking `Artifact` also removes the `claude-artifacts` MCP tools. Wording fixed at e23bb4cd38d6e932d0d4d378b01ec009476cf325 (docs, CHANGELOG and rebuilt bundle only); bundle check, Layer-1, harness validators and 116 harness tests exit 0 there, CI passed.

## Regression

Full gate list on a clean head clone, run ID `ST-000393-qa-gates-1`: internal harness validator, wrapper and common-block checks, 116 harness tests, Layer-1 validator, bundle `--check`, `scripts/test/run.sh` (400 tests, 1 skipped; 17 fixtures). All exit 0.
