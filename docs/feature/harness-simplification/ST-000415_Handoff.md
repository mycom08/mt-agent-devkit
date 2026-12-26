# ST-000415 Handoff

**Written:** 2026-12-26
**For:** the next session
**State:** paused, waiting for the user's decisions. Delete this file when the story is closed.

## Where the story stands

| Item | State |
|---|---|
| Story | [#415](https://github.com/mycom08/mt-agent-devkit/issues/415), `status:testing`, sprint 18 |
| PR | [#423](https://github.com/mycom08/mt-agent-devkit/pull/423), **open, not merged** |
| Branch | `ST-000415/analyze-harness-structure`, head `3bf630bd96428558aeb12755c1bccad7a13918a9` |
| Review | Approved by the Developer after one fix round, at that head. Test-Doc-Review: not required |
| CI | Passed at that head (run 51912375410) |
| Acceptance | Checked by the orchestrator: criteria 1 to 8 and 10 pass; criterion 9 is NOT VERIFIED |
| Not done yet | QA sign-off comment, merge, AC ticks, closure, retrospective |

No experiment has run and no follow-up story exists.

The two analysis documents are on the PR branch only, not on `main`, until the merge:
`Harness_Structure_Inventory.md` and `Harness_Experiment_Plan.md` in this folder.

## Decisions the user still has to make

The user has **not** answered any of these. Ask again; do not assume approval.

| # | Decision | Orchestrator's recommendation |
|---|---|---|
| 1 | Which experiments to approve | A only (bookkeeping by script): about $29, capped at $38, API list prices |
| 2 | Create story 1 (build the script, run A) and story 2 (wording for audit findings 13 to 16) | Yes |
| 3 | Add the cache data and experiment E to #213 (sets no limit, starts no run) | Yes |
| 4 | Test A first instead of the skill re-read test the story suggested | Yes |

- Decision 2 includes a rule change to confirm: write the Working Record only when work is interrupted, blocked or continues in another session (finding 14).
- A pays back after about 125 stories in this repository, counting the work to build the script. Approving none is reasonable; criterion 9 then has nothing to link.
- Open question: fix one error before the merge? The plan's payback table says experiment C needs "more than 200" stories; it should be over 400. Any change to the PR needs the Developer to approve again.

## How to continue

Say `start story ST-000415`. It enters at Stage 3 from `status:testing`.

1. Get the user's decisions and record them on #415.
2. Create the approved follow-up stories, link them in #415, and update #213 if agreed.
3. Re-check criterion 9, post the QA sign-off comment, then run the Merge Procedure.
4. Close the story (non-behavioral fast path), change the Deliverables links in #415 to `main`, then Stage 5 and Retro Review.

## Run details

- Pipeline state: `.claude/agents/working/tmp/sprint_pipeline_state.md` (local, not committed).
- Run ID `story415-20261226`. Telemetry and expected retro identities are beside the state file.
- The state pins Opus 5.6 at high effort for Technical Lead and Developer. The user wanted this for this story only. `project_settings.json` is already restored; do not edit it again.
- Sprint 18 stays open until #415 closes, so the sprint-end steps have not run.
