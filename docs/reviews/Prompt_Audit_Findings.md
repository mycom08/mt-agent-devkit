# Prompt Audit Findings

**Readers:** Technical Lead, Product Owner, devkit maintainers
**Tracked by:** [ST-000414](https://github.com/mycom08/mt-agent-devkit/issues/414)
**Audit date:** 2026-12-25, at commit `63d7c75` (0.1.62-SNAPSHOT)
**Status:** Findings recorded; no decision taken and no fix applied

A read-only audit looked for prompt text written for older models, instructions that contradict each other, and facts the repository has outgrown.

## Summary

- The prompts have little dated wording. A search found no shouted capitals, "step by step" padding or "be thorough" filler.
- 17 findings: 14 are contradictions or stale facts, 3 are dated prompting.
- Findings 1 to 9 have draft edits in [Prompt_Audit_Proposed_Changes.patch](Prompt_Audit_Proposed_Changes.patch). Findings 10 to 17 need a decision first.
- Look at these first:
  1. Several files disagree about who merges, and some routes skip the merge gates (10, 11).
  2. The scenario document QA must commit makes the approved review stale (12).
  3. Refine Sprint cleanup can delete another workflow's saved state (4).

The audit ran no code or prompts. The effect of every change is unmeasured.

## Findings with a draft edit

Paths are relative to `.mt-agent-devkit/`. Line numbers are from the audited commit.

| # | Location | Problem | Draft edit | Confidence | Related | Status |
|---|---|---|---|---|---|---|
| 1 | `skills/dev-core/SKILL.md:12`, `skills/tl-core/SKILL.md:12` | They say QA ticks AC. `qa-core`, `po-core` and `Story_Standard.md` say the PO does. | Name the PO; keep the ban | High | #93, #94 | Open |
| 2 | `skills/dev-deliver/SKILL.md:25`, `skills/tl-core/SKILL.md:14` and its template | Both the Developer and the TL are told to set `status:testing`, and the TL is also told to set `status:review`. `Story_Standard.md` gives Review to the implementer and Testing to the TL. | Follow `Story_Standard.md` | High | #36, #93, #94 | Open |
| 3 | `rules/Story_Standard.md:143-146` | QA waits for the merge before closing out, while the merge gate waits for QA's PASS. | Order the steps: QA report, merge, PO ticks and sets done | High | #93 | Open |
| 4 | `workflows/Refine_Sprint_Workflow.md:130`; shipped Refine and Sprint templates | Cleanup runs `rm {RUNTIME_ROOT}/tmp/*.md`, which also matches an interrupted sprint's state file. `Sprint_Workflow.md:180` deletes only its own files. | Delete only this workflow's files, by literal path | High | none found | Open |
| 5 | `instructions/orchestrator_instructions.md:148,225,331-339,388,414`; `context/Project_Priming_Read_On_Demand.md:61` | Says Build Software Stages 4–5 are unreleased, lists five roles instead of six, names the frozen templates as audit scope, and cites a `CLAUDE.md` rule that does not exist. | Correct each fact | High | none found | Open |
| 6 | `workflows/Shared_Pipeline_Stages.md:409` and its template | Offers a "bookkeeping-only" outcome that line 407 no longer allows. | Remove the outcome | High | none found | Open |
| 7 | `workflows/Workflow_Guide.md:19,50-51` and its template | Says PO and TL create a sprint plan. Plan Sprint is PO-run, and labels are the only artifact. | Describe the current workflow | High | none found | Open |
| 8 | `rules/Agent_Common_Core.md:9` | Says Developer Bootstrap procedures apply until ST-000265. The internal files were deleted in ST-000309. | Remove the sentence | Medium | #265 (on hold) | Open |
| 9 | `rules/Story_Standard.md:348-353`; `workflows/Shared_Pipeline_Stages.md:402,431` | Version history and past incidents sit in text that agents load. | Remove; git and issues keep the history | Medium | #175 | Open |

## Findings that need a decision

These touch a gate, loosen a rule, or have no clear winner.

| # | Location | Conflict | Suggestion | Confidence | Related | Status |
|---|---|---|---|---|---|---|
| 10 | `Shared_Pipeline_Stages.md:394`; skills `git-workflow:45-51`, `dev-deliver:26`, `qa-validate:30` | The pipeline gives the merge to the orchestrator, behind CI and approval-scope gates. The skills send the Developer to `gh pr merge`, without those gates. | Point the skills to the Merge Procedure | High | #93 | Open |
| 11 | `dev-hotfix:16` and its template; `Story_Standard.md:169` | The skill merges after TL approval. The standard requires a re-test before any hotfix merge. | Add the pre-merge QA check to `dev-hotfix` | High | none found | Open |
| 12 | `qa-validate:29`; `Shared_Pipeline_Stages.md:407` | QA must commit the scenario document before the merge, but any tracked change after approval needs a refreshed review. | Commit it to `main` after the merge, as recent stories did | High | #273 | Open |
| 13 | Developer, TL and QA instructions and core skills; `dev-implement:25`; `orchestrator_instructions.md:44` | Point-of-use skills are re-read before each action, even if already in context. This was deliberate: in #303, skills loaded early led to missed checks. | Keep it unless a measured comparison supports re-reading only changed or lost text | Medium | #303 | Open |
| 14 | "Working Record" sections of the Developer, TL and QA instructions; `Agent_Common_Core.md:17` | Update the record every session, or skip it for clean single-session work. | Choose one rule and state it in `working-record` | Medium | none found | Open |
| 15 | `product_owner_instructions.md:26`; `Agent_Common_Core.md:9` | A full Bootstrap read is mandatory at PO closure, but Core and Bootstrap are mutually exclusive. | Decide which one PO closure loads | Medium | #326 | Open |
| 16 | `orchestrator_instructions.md:99-169` | Agents estimate tokens per step, which the text itself calls unreliable, while telemetry records real usage. | Move it to an on-demand file | Medium | #110 | Open |
| 17 | `orchestrator_instructions.md:296-327` | The init layout shows five files per role type; Init now covers six roles. | Regenerate the block from a real install | Medium | none found | Open |

"None found" means a search of open issue titles and a few keyword searches gave no match.

#109 proposes an automated check for repeated rules that drift apart, which could stop findings like 1 to 3 from coming back.

## Coverage

| Coverage | Files |
|---|---|
| Read in full | Orchestrator file, six role instructions, Common Bootstrap and Core, `Shared_Pipeline_Stages.md`, nearly all skills |
| Read with long lines cut at 900 characters | Sprint workflows, `Story_Standard.md`, `Audit_Rules.md`, `CICD_Validation_Guide.md`, `Provider_Contract.md`, `Read_Manifest.md` |
| Only searched or not opened | Other rules and contracts, `workflows/commands/`, `skeletons/`, the end of `AGENTS.md`, most of `distribution/` |
| Out of scope | `.env` files, credentials, private keys, agent settings and MCP files |

## Using the draft patch

- It covers findings 1 to 9 only: 23 hunks in 15 files. It applies cleanly at the audited commit and has not been tested.
- `Story_Standard_template.md:190` has the same final label step as finding 3 and is not in the patch.
- It edits shipped templates, so the fix also needs a bundle rebuild, a `changes.json` entry and a `CHANGELOG.md` bullet.
- Delete the patch once its findings are fixed or rejected.

## Testing the fixes

- **Contradictions and stale facts:** re-read both files, then run the validators, the harness tests and the generators' `--check` modes.
- **Behaviour changes (9 and 13 to 16):** measure one at a time on real stories, with the same model and effort. For 13, include a story that needs a second fix push.
