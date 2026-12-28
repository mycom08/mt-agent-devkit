# Prompt Audit Findings

**Readers:** Technical Lead, Product Owner, devkit maintainers
**Tracked by:** [ST-000414](https://github.com/mycom08/mt-agent-devkit/issues/414)
**Audit date:** 2026-12-25, at commit `63d7c75` (0.1.62-SNAPSHOT)
**Re-check:** 2026-12-25, at commit `a0ad161`. No audited file had changed since the audit.
**Status:** All 17 findings confirmed and decided. The follow-up stories for the 13 to be fixed merged in sprint 18; findings 13 to 16 merged in sprint 19 (ST-000424).

A read-only audit looked for prompt text written for older models, instructions that contradict each other, and facts the repository has outgrown. ST-000414 re-checked every finding and recorded what happens to each one.

## Summary

- 17 findings: all confirmed, none already fixed or invalid.
- 13 are to be fixed. 4 (13 to 16) are deferred. None is rejected.
- The user decided findings 10 to 17 on 2026-12-25, and approved the decisions on 1 to 9.
- The prompts have little dated wording. A search found no shouted capitals, "step by step" padding or "be thorough" filler.
- The effect of every change on tokens and behavior is unmeasured. No prompt was run.

## Follow-up stories

| Issue | Story | Findings | Points |
|---|---|---|---|
| [#93](https://github.com/mycom08/mt-agent-devkit/issues/93) | Fix role ownership, status and merge-gate rules | 1, 2, 3, 10, 11 | 5 |
| [#416](https://github.com/mycom08/mt-agent-devkit/issues/416) | Fix unsafe workflow cleanup and stale facts | 4, 5, 6, 7, 8, 17 | 3 |
| [#175](https://github.com/mycom08/mt-agent-devkit/issues/175) | Remove history text from files agents load | 9 | 2 |
| [#273](https://github.com/mycom08/mt-agent-devkit/issues/273) | Stop QA's test document from cancelling review approval | 12 | 2 |
| [#415](https://github.com/mycom08/mt-agent-devkit/issues/415) | Analyze which harness structure current models still need | 13, 14, 15, 16 (deferred) | n/a |

#273 lands after #93, because both edit the QA sign-off steps and the Merge Procedure.

## How to read the entries

- **Devkit paths** are relative to `.mt-agent-devkit/`. **Templates** are the files under `distribution/phase2/templates/`, which are installed into user projects. Line numbers are at `a0ad161`.
- **Verdict** is the result of the re-check: confirmed, already fixed or not valid.
- **Final status** is one of *open, in a follow-up story* or *deferred*. No finding is fixed yet.

## Findings 1 to 9

These have a draft edit in [Prompt_Audit_Proposed_Changes.patch](Prompt_Audit_Proposed_Changes.patch). The patch applies cleanly at `a0ad161` and has not been tested.

### 1. Two skills name the wrong owner for ticking AC

- **Verdict:** confirmed. `skills/dev-core/SKILL.md:12` and `skills/tl-core/SKILL.md:12` say QA ticks AC. `qa-core:12`, `po-core:14` and `rules/Story_Standard.md:187-190` say the Product Owner does.
- **Decision:** fix. One gate has two named owners.
- **Draft edit:** correct but incomplete. It misses `rules/UI_UX_Designer_Rules_Bootstrap.md:49` ("AC is owned by QA").
- **Final status:** open, in [#93](https://github.com/mycom08/mt-agent-devkit/issues/93).

### 2. Status labels have two owners

- **Verdict:** confirmed. `skills/dev-deliver/SKILL.md:25` tells the Developer to set `status:testing`. `skills/tl-core/SKILL.md:14` and its template tell the TL to set both `status:review` and `status:testing`. `rules/Story_Standard.md:23-24,126` gives Review to the implementer and Testing to the TL.
- **Decision:** fix. Follow `Story_Standard.md`.
- **Draft edit:** correct but incomplete. The devkit's own review stage in `workflows/Shared_Pipeline_Stages.md` has no step that sets `status:testing` (the template has one), so a Developer who peer-reviews TL work is not told to set it.
- **Final status:** open, in [#93](https://github.com/mycom08/mt-agent-devkit/issues/93).

### 3. Story closing waits on itself

- **Verdict:** confirmed. `rules/Story_Standard.md:143-146` makes QA wait for the merge before closing and lets QA set `status:done`, while the merge waits for QA's PASS and Done belongs to the Product Owner.
- **Decision:** fix. The order as written cannot be followed.
- **Draft edit:** correct but incomplete. It misses the `Story_Standard` template (lines 184-191). The UI/UX Designer rules template (`rules/UI_UX_Designer_Rules_template.md:93`) also lets the designer set `status:done`.
- **Final status:** open, in [#93](https://github.com/mycom08/mt-agent-devkit/issues/93).

### 4. Cleanup can delete another workflow's saved state

- **Verdict:** confirmed. `workflows/Refine_Sprint_Workflow.md:130` and the Refine and Sprint workflow templates remove every `*.md` in the tmp folder. The devkit's `Sprint_Workflow.md:180` already deletes only its own files.
- **Decision:** fix. An interrupted run can lose its state file.
- **Draft edit:** correct and complete.
- **Final status:** open, in [#416](https://github.com/mycom08/mt-agent-devkit/issues/416).

### 5. Stale facts in the orchestrator file

- **Verdict:** confirmed, in `instructions/orchestrator_instructions.md`:
  - Line 148 cites a `CLAUDE.md` rule that does not exist. The rule is in `workflows/Sprint_Workflow.md:70`.
  - Line 225 says Build Software stages 4 and 5 are in a future release, and `context/Project_Priming_Read_On_Demand.md:62` lists only "Stages 1–3". Stages 4 and 5 exist in `.claude/agents/workflows/Build_Software_Workflow.md`.
  - Lines 331-339 list five roles instead of six.
  - Line 414 names the frozen templates as audit scope. `rules/Audit_Rules.md:4` excludes them.
- **Decision:** fix. The facts are wrong.
- **Draft edit:** correct and complete.
- **Final status:** open, in [#416](https://github.com/mycom08/mt-agent-devkit/issues/416).

### 6. The merge gate offers an outcome it forbids

- **Verdict:** confirmed. `workflows/Shared_Pipeline_Stages.md:407` allows no post-approval exception, but line 409 still offers "bookkeeping-only". The template has the same (lines 430 and 432).
- **Decision:** fix. The outcome can no longer happen.
- **Draft edit:** correct and complete.
- **Final status:** open, in [#416](https://github.com/mycom08/mt-agent-devkit/issues/416).

### 7. The workflow guide misdescribes Plan Sprint

- **Verdict:** confirmed. `workflows/Workflow_Guide.md:19,50` and the template say PO and TL create a sprint plan. Plan Sprint is run by the PO alone.
- **Decision:** fix. The description is wrong.
- **Draft edit:** correct for the devkit's copy, wrong for the template. The template ships to both modes, and strict mode records a sprint in `Product_Backlog.md` and a sprint overview file, not in labels.
- **Final status:** open, in [#416](https://github.com/mycom08/mt-agent-devkit/issues/416).

### 8. A rule cites deleted files

- **Verdict:** confirmed. `rules/Agent_Common_Core.md:9` says Developer Bootstrap procedures apply until ST-000265, but those devkit files are gone. No agent is routed to this file today (`contracts/read-routing.json` lists no verified provider).
- **Decision:** fix. It is one stale sentence.
- **Draft edit:** correct but incomplete. The template has the same sentence on line 9.
- **Final status:** open, in [#416](https://github.com/mycom08/mt-agent-devkit/issues/416).

### 9. History text is loaded by agents

- **Verdict:** confirmed. `rules/Story_Standard.md:347-353` and `workflows/Shared_Pipeline_Stages.md:402,431` carry version history and past incidents. So do the templates (`Shared_Pipeline_Stages_Shared_template.md:425,466`, `Story_Standard_template.md:540-545`).
- **Decision:** fix, low priority. It costs reading only.
- **Draft edit:** correct but incomplete: it covers no template. Keep the conclusion that a bookkeeping-only commit landing last does not by itself explain an empty check list.
- **Final status:** open, in [#175](https://github.com/mycom08/mt-agent-devkit/issues/175).

## Findings 10 to 17

These have no draft edit. The user decided each one.

### 10. Who merges

- **Verdict:** confirmed. `skills/git-workflow/SKILL.md:49` tells the implementer to run `gh pr merge`, and `dev-deliver:26` and `qa-validate:30` point there. `workflows/Shared_Pipeline_Stages.md:394-411` gives the merge to the orchestrator, behind acceptance, CI and approved-commit checks. The templates have the same conflict, and `tl-review` there says "never instruct anyone to merge". The hotfix section of `Story_Standard.md` (line 171, template line 221) also has the Developer merge.
- **Decision:** fix. Only the orchestrator merges, through the Merge Procedure. The gates are then enforced in one place.
- **Final status:** open, in [#93](https://github.com/mycom08/mt-agent-devkit/issues/93).

### 11. A hotfix can merge untested

- **Verdict:** confirmed. `skills/dev-hotfix/SKILL.md:16` and its template merge right after TL approval. `rules/Story_Standard.md:167-174` requires testing before the merge, then lists the Developer's merge and a second QA check. `qa-hotfix` already re-tests once the fix PR exists.
- **Decision:** fix. TL approves, QA tests the fix branch, the Merge Procedure runs, the PO closes. The skill and the story rules both change.
- **Final status:** open, in [#93](https://github.com/mycom08/mt-agent-devkit/issues/93).

### 12. QA's test document cancels the approval

- **Verdict:** confirmed. `skills/qa-validate/SKILL.md:29` has QA commit the scenario document before the merge. `Shared_Pipeline_Stages.md:407` sends any tracked change after approval back to review. Issue #273 reports three such extra reviews in one sprint.
- **Decision:** fix. QA still commits the test document to the PR. The TL may skip reviewing it, or review it when they see a need. Any other file changed after approval, test scripts included, still needs a refreshed review.
- **Not chosen:** committing the document to the base branch after the merge, which was the Technical Lead's recommendation.
- **Final status:** open, in [#273](https://github.com/mycom08/mt-agent-devkit/issues/273).

### 13. Skills are re-read before each action

- **Verdict:** confirmed. The Developer, TL and QA instructions (lines 61, 61, 59), `dev-implement:25` and `orchestrator_instructions.md:44` require it. It was deliberate: in #303, skills loaded early led to missed checks.
- **Decision:** defer. It costs tokens only, and changing it needs a measured comparison.
- **Final status:** deferred to [#415](https://github.com/mycom08/mt-agent-devkit/issues/415).

### 14. When to update the Working Record

- **Verdict:** confirmed. The Developer, TL and QA instructions and `skills/working-record` say every session. `rules/Agent_Common_Core.md:17` skips clean single-session work. No agent is routed to that file today, so there is no current effect.
- **Decision:** defer. No current harm.
- **Final status:** deferred to [#415](https://github.com/mycom08/mt-agent-devkit/issues/415).

### 15. What the PO reads at closure

- **Verdict:** confirmed. `instructions/product_owner_instructions.md` says never load both common rule files, then requires a full Bootstrap read. No agent is routed to the Core file today, so the PO reads Bootstrap.
- **Decision:** defer. No current harm.
- **Final status:** deferred to [#415](https://github.com/mycom08/mt-agent-devkit/issues/415).

### 16. Agents estimate their own tokens

- **Verdict:** confirmed. `instructions/orchestrator_instructions.md:99-169` asks for per-step estimates that the text itself calls unreliable. The trace is used only on request, but every orchestrator load reads the section.
- **Decision:** defer. No wrong behavior; #110 already tracks the accuracy of the numbers.
- **Final status:** deferred to [#415](https://github.com/mycom08/mt-agent-devkit/issues/415).

### 17. The install layout description is out of date

- **Verdict:** confirmed, and wider than the audit reported. `instructions/orchestrator_instructions.md:292-329` draws five files per role type. It also leaves out the shared `.mt-agent-devkit/` folder, the skills and the provider settings that are installed today.
- **Decision:** fix. Replace the drawn trees with a short summary that points at `distribution/phase2/bundle/deployment.json`, so it cannot go stale the same way.
- **Final status:** open, in [#416](https://github.com/mycom08/mt-agent-devkit/issues/416).

## Related issues

| Issue | Finding | Coverage | Note |
|---|---|---|---|
| [#93](https://github.com/mycom08/mt-agent-devkit/issues/93) | 1, 2, 3, 10 | Partly, before its rewrite | The old criteria pointed at frozen or retired files. Rewritten to cover 1, 2, 3, 10 and 11 |
| [#94](https://github.com/mycom08/mt-agent-devkit/issues/94) | 1, 2 | Partly | Prevents repeated rules from drifting; fixes nothing now. Unchanged |
| [#36](https://github.com/mycom08/mt-agent-devkit/issues/36) | 2 | Does not cover | Its files are retired. Closed as outdated |
| [#273](https://github.com/mycom08/mt-agent-devkit/issues/273) | 12 | Covers | Updated with the user's decision |
| [#175](https://github.com/mycom08/mt-agent-devkit/issues/175) | 9 | Partly, before its update | Covered version footers only. Now includes past-incident notes |
| [#109](https://github.com/mycom08/mt-agent-devkit/issues/109) | 1, 2, 3 | Does not cover | An automated drift check could stop these returning. Unchanged |
| [#110](https://github.com/mycom08/mt-agent-devkit/issues/110) | 16 | Partly | Accuracy of the reported numbers. Unchanged |
| [#265](https://github.com/mycom08/mt-agent-devkit/issues/265) | 8 | Does not cover | On hold; about Developer read profiles |
| [#303](https://github.com/mycom08/mt-agent-devkit/issues/303) | 13 | Does not cover | Closed; the origin of the behavior |
| [#326](https://github.com/mycom08/mt-agent-devkit/issues/326) | 15 | Does not cover | A different failure: the PO skipped its Bootstrap read |
| [#415](https://github.com/mycom08/mt-agent-devkit/issues/415) | 13, 14, 15, 16 | Covers | The four deferred findings are listed in its Technical Scope |
| [#241](https://github.com/mycom08/mt-agent-devkit/issues/241) | 12 | Does not cover | Touches the same QA push step. Unchanged |

No existing open issue covered findings 4, 5, 6, 7, 11 or 17. The check read the titles of all open issues and searched for "hotfix".

## Coverage

What the audit read:

| Coverage | Files |
|---|---|
| Read in full | Orchestrator file, six role instructions, Common Bootstrap and Core, `Shared_Pipeline_Stages.md`, nearly all skills |
| Read with long lines cut at 900 characters | Sprint workflows, `Story_Standard.md`, `Audit_Rules.md`, `CICD_Validation_Guide.md`, `Provider_Contract.md`, `Read_Manifest.md` |
| Only searched or not opened | Other rules and contracts, `workflows/commands/`, `skeletons/`, the end of `AGENTS.md`, most of `distribution/` |
| Out of scope | `.env` files, credentials, private keys, agent settings and MCP files |

### Decisions on the files not fully read

After the fix stories merge, run the existing `audit agent files` command. It covers `.mt-agent-devkit/` (templates included, the generated bundle excluded) and `.claude/agents/workflows/`.

| Files | Decision | Reason |
|---|---|---|
| Other internal rules, `workflows/commands/`, `.claude/agents/workflows/`, templates, and the partly read files | Audit, with that command | Agents act on them. The re-check already found misses in templates and in the UI/UX rules |
| `skeletons/` | Leave out | Reference content, not role instructions |
| Script-backed contracts | Leave out | The scripts carry the behavior |
| JSON data files | Leave out | Data, not prompts |
| Python scripts | Leave out | Code with its own tests |
| Generated bundle | Leave out | Built from the sources |
| `AGENTS.md`, including the unread end | Audited in ST-000414 | 87 lines, so it was read in full here |

**Known gap:** `audit agent files` does not compare a template with the devkit's own copy, and does not cover `AGENTS.md`. No story was created for either.

### Result of the `AGENTS.md` audit

Read in full at `a0ad161` and compared with the files it cites: the priming file, provider contract, the three adapters, the Codex orchestration policy, the orchestrator file, the project-status skill, the role instructions and the harness documents. Every named path exists, and no instruction conflicting with those files was found.

One new observation, not one of the 17 findings and not fixed:

- **A required read is out of date.** `AGENTS.md:47-50`, and the same section of `CLAUDE.md`, send harness efficiency work to `docs/reviews/Stage_Specific_Read_Profiles_Proposal.md` first. The proposal says no template changes have been implemented, plans new files under the frozen `.claude/agents/templates/`, and builds on Developer rules files that are no longer in the active templates. This matters for [#415](https://github.com/mycom08/mt-agent-devkit/issues/415). The Product Owner decides where it goes.

Minor: `AGENTS.md:51` mentions "the token-efficiency analysis" without a path, and `docs/reviews/` holds several documents on that subject.

## Using the draft patch

- It covers findings 1 to 9 only: 23 hunks in 15 files. It applies cleanly and has not been tested.
- Use it as a starting point, not as the fix. It misses these:

| Finding | What the patch misses |
|---|---|
| 1 | `UI_UX_Designer_Rules_Bootstrap.md:49` |
| 2 | A `status:testing` step in the devkit's review stage |
| 3 | The `Story_Standard` template, and `status:done` in the UI/UX Designer rules template |
| 7 | Its template wording is wrong for strict mode |
| 8 | The Common Core template |
| 9 | All template copies |

- The fixes edit shipped templates, so each story also needs a bundle rebuild, a `changes.json` entry and a `CHANGELOG.md` bullet.
- Delete the patch once [#93](https://github.com/mycom08/mt-agent-devkit/issues/93), [#416](https://github.com/mycom08/mt-agent-devkit/issues/416) and [#175](https://github.com/mycom08/mt-agent-devkit/issues/175) are all closed.

## Testing the fixes

- **Contradictions and stale facts:** re-read both files, then run the validators, the harness tests and the generators' `--check` modes.
- **Behavior changes:** measure one at a time on real stories, with the same model and effort. This applies to 9 and to the deferred 13 to 16. For 13, include a story that needs a second fix push.
