# Harness Structure Inventory

**Readers:** Technical Lead, Product Owner, devkit maintainers
**Tracked by:** [ST-000415](https://github.com/mycom08/mt-agent-devkit/issues/415)
**Date:** 2026-12-26, at commit `66d48b6` (0.1.62-SNAPSHOT)
**Status:** Analysis only. No pipeline, gate, prompt or rule has been changed.
**Next document:** [Harness Experiment Plan](Harness_Experiment_Plan.md) ranks the candidates and gives the experiments and their cost.

This document lists the structural parts of the internal harness, why each one was added, and what should happen to it.

## Summary

- Most of the structure answers a real incident and should stay. No safety boundary is proposed for removal. Experiment A changes only how the state file and session IDs are written (rows 7.1 and 7.7); what they must contain is protected.
- The parts most worth simplifying are **bookkeeping** (state, telemetry and retro records) and **read manifests**. Each accounts for at most about a tenth of total cost.
- Resuming an idle worker is the other large cost. [#213](https://github.com/mycom08/mt-agent-devkit/issues/213) already covers it, but its 50-minute limit does not match our data: worker caches expire after 5 minutes.
- **The story's suggested first experiment, re-reading skills, would save almost nothing.** Repeat reads cost at most $0.0032 per worker session.
- Review and QA find different defects. In 31 stories, QA found 3 real defects after the reviewer had approved.

## How to read the tables

**Class**

| Class | Meaning |
|---|---|
| Safety | Prevents harm that is hard to undo: a leaked secret, an unreviewed merge, lost work |
| Quality | Finds or prevents defects in the product |
| Workaround | Compensates for something a model or tool did badly, such as skipping a read or losing track of state |

**Proposal:** keep, simplify, make conditional, or test removal. "Simplify" and "make conditional" still need the evidence named in the experiment plan before anything changes.

**Reason:** the issue, retro or incident that led to the part. "Original design" means it was in the first versions (June 2026) and no incident was found. "Not found" means the search gave no origin.

Paths are relative to `.mt-agent-devkit/`. "Pipeline" means `workflows/Shared_Pipeline_Stages.md`.

## 1. Pipeline stages

| # | Part | Original reason | Class | Proposal |
|---|---|---|---|---|
| 1.1 | Story Base Preflight and branch `create` (Pipeline, `branch_preflight.py`) | #201, #211: work started from a wrong or stale base; #372 | Safety | Keep |
| 1.2 | Bug Reproduction Pre-Flight | #79, #83 | Quality | Keep. It already runs for bug stories only |
| 1.3 | Stage 0: implementer routing and story type | Original design; types and verification-only outcome from #44 | Quality | Keep. This is where any lighter route would be chosen (experiment C) |
| 1.4 | Stage 1: implementation by a separate worker | Original design; model per stage from #12 | Quality | Keep |
| 1.5 | Stub and TODO scan | #45: a stub was hidden behind passing checks | Quality | Keep the check. Its search step could move into a script |
| 1.6 | Story Implementation Plan and plan tiers | #275, #338, #404 | Quality for the design; workaround for smaller models | Keep. It is new and optional, so there is too little data to judge |
| 1.7 | Stage 2: independent review of every story | Original design; no fast path because the product is Markdown that agents execute | Quality, and Safety for "no self-approval" | Keep |
| 1.8 | Stage 3: separate QA worker, with a non-behavioral fast path | Original design; fast path from June 2026, no issue found | Quality | Make conditional for low-risk stories, only if experiment C passes |
| 1.9 | Merge Procedure, CI at the exact head, approval scope | #47, #50, #52, #183, #186, #273; merge owner from #93 | Safety | Keep |
| 1.10 | Stage 4: PO closure | Original design; run by the orchestrator or a PO worker from #291 | Quality | Keep. A Haiku closure costs about $0.02 |
| 1.11 | Stage 5: story retrospective | Original design; only runs on a trigger since #253 | Workaround | Keep the triggers, simplify the records (row 7.4) |
| 1.12 | Loop limit of 3 rounds | Original design | Safety (stops runaway cost) | Keep |
| 1.13 | Waiting contracts for CI and long checks | #217 | Workaround | Keep. It prevents repeated polling and ended turns |

## 2. Hand-offs between roles

| # | Part | Original reason | Class | Proposal |
|---|---|---|---|---|
| 2.1 | The implementer is never the one who checks the work | Original design | Safety | Keep |
| 2.2 | Resume an existing worker for fix rounds | Original design; #213 proposes a limit | Workaround (saves re-reading) | Make conditional on idle time, in #213. Experiment E covers reviewers only |
| 2.3 | Mid-implementation consultation loop | June 2026 (`d7002dd`), no issue found | Quality | Keep. It costs nothing when unused |
| 2.4 | Scope-Change Escalation to the user | #291, #292 | Safety | Keep |
| 2.5 | Task ownership and no extra test workers | #270: the orchestrator took over validation owned by a role | Safety for independence | Keep |
| 2.6 | Bounded resume packet with changes only | #211 | Workaround | Keep. Experiment E uses it for a fresh worker too |
| 2.7 | Report of at most 5 bullets | Original design; #56 covers token conventions in general | Workaround | Keep. It is one short line and limits orchestrator context |
| 2.8 | Model and effort choice per role | #12, #322 | Quality | Keep. #204 and #408 track open points |
| 2.9 | Reviewer and QA are two separate workers | Original design | Quality | Keep. Make conditional for low-risk stories only if experiment C passes (row 1.8) |

## 3. Review and QA gates

| # | Part | Original reason | Class | Proposal |
|---|---|---|---|---|
| 3.1 | Acceptance contract: PASS, FAIL or NOT VERIFIED per criterion | #215: unverified criteria were reported as passed | Safety | Keep |
| 3.2 | Credential gate | #48: an analogy replaced a real check | Safety | Keep |
| 3.3 | Reviewer Gate: CI finished, not failed, actually ran | #47, #50, #52 | Safety | Keep |
| 3.4 | `Approved-SHA` and `Test-Doc-Review` | #186, #273 | Safety | Keep |
| 3.5 | Reviewer checklists (`pr-review`, `tl-review`) | Added item by item from retros | Quality | Test a goal-based rewrite of three items (experiment D). The gate items in rows 3.1 to 3.4, and any item without a seeded defect, stay as they are |
| 3.6 | QA test scenario document before testing | Original design | Quality | Make conditional. It is already skipped for two story types; decide after experiment C |
| 3.7 | QA regression check and suites | Original design | Quality | Keep. It caught the ST-000378 defect |
| 3.8 | Pre-PR gate | Original design, extended by #183 | Quality | Keep. #241 covers running the full CI suite once |
| 3.9 | Design-first gate ("Design approved") | Original design | Quality | Keep. It already applies to complex stories only |
| 3.10 | Plan review by TL and QA | #275 | Quality | Keep, too new to judge |

## 4. Read manifests and receipts

| # | Part | Original reason | Class | Proposal |
|---|---|---|---|---|
| 4.1 | Routing registry (`contracts/read-routing.json`) | #254, after #227 where workers skipped files that nobody routed | Workaround | Keep. It is the one source for what a role reads |
| 4.2 | Generated manifest with digests, coverage and validation | #254 | Workaround | Simplify to a generated list of paths (experiment B) |
| 4.3 | Receipts and `attest` | #254 | Workaround | Test removal, inside experiment B. Workers called `attest` 0 times in 118 sessions |
| 4.4 | `extend` for later triggers | #254, #264 | Workaround | Test removal, inside experiment B. Used once. Skills now load at the point of use |
| 4.5 | Worker Entry Read Contract: adapter first, native reader | #227 (`b05ba91`) | Workaround | Keep for now. 65 of 66 workers with a manifest opened every listed file, so a shorter text may be enough, but no planned experiment tests that |
| 4.6 | `Agent_Common_Core.md` | #264 | Workaround | No provider is routed to it today. Decide in the experiment B follow-up whether to use it or remove it |

## 5. Forced re-reads

| # | Part | Original reason | Class | Proposal |
|---|---|---|---|---|
| 5.1 | Load each point-of-use skill again before each action | #303, #307 to #312, #328 to #333: rules read too early were forgotten | Workaround | Simplify the wording: load it before the action, and again only if it changed or left the context. No experiment needed (finding 13) |
| 5.2 | Full Common Bootstrap at every spawn | Original design; history removed by #175 | Workaround, but it carries security rules | Keep the security part. Smaller read sets belong to #207, #263 and #266 |
| 5.3 | Full safe reads for an expired session | #211, #254 | Workaround | Keep. A fresh worker has no earlier context |
| 5.4 | Memory: Standing Checks and Keyword Index at entry | #92, #111, #118 | Workaround | Keep. The read is small and limited |

## 6. Checklists and reminders

| # | Part | Original reason | Class | Proposal |
|---|---|---|---|---|
| 6.1 | Orchestrator Observation Checks after every stage | In the first scaffold (`dd6c58f`); no incident found | Workaround | Simplify: a script can check labels, state fields, session IDs, telemetry and retro records (experiment A). The other items stay manual |
| 6.2 | Commenter gate and 150 to 200 word limit | #106, #107 | Quality | Simplify: #257 added a hook, so remove only the reminders that the hook enforces |
| 6.3 | Commit message and PR form reminders | #377, #378 (hooks) | Quality | Same as 6.2 |
| 6.4 | Deletion plan before removing files | June 2026 (`f5a2ba4`), no issue found | Safety | Keep |
| 6.5 | Numbered steps in task skills ("none is optional") | #307 to #312, #328 to #333 | Workaround | Test a goal-based rewrite for one skill first (experiment D) |

The hooks are not proven on every provider or on Windows (#385). A reminder can go only where its hook is proven to run.

## 7. Record-keeping

| # | Part | Original reason | Class | Proposal |
|---|---|---|---|---|
| 7.1 | Pipeline state file | Original design, needed to resume after an interruption | Safety (protects work in progress) | Keep the content, write it with a script (experiment A) |
| 7.2 | Telemetry row per stage | #211, #252 | Workaround (measurement) | Keep the data, collect it with a script (experiment A) |
| 7.3 | Token-Trace Log and token estimates by agents | #110 tracks its accuracy | Workaround | Test removal is not needed: remove in a normal story (finding 16) |
| 7.4 | Retro completion records for every stage, clean ones too | #253 | Workaround | Simplify: record only triggered stages and derive the clean ones (experiment A) |
| 7.5 | Working Record | #91, #95, #131, #281 | Workaround | Simplify the rule for when to write it (finding 14) |
| 7.6 | Role memory, two tiers and size limits | #92, #96, #111, #118, #128 | Workaround | Keep |
| 7.7 | Session IDs written before and after each spawn | Original design | Safety (avoids a second worker on one story) | Keep, written by the same script as 7.1 |

## 8. Safety rules, outside every experiment

| # | Part | Original reason | Proposal |
|---|---|---|---|
| 8.1 | Secret handling | #48, #49 | Keep |
| 8.2 | Untrusted GitHub content and prompt injection | #49, #287 | Keep |
| 8.3 | Branch preflight and merge gates | See 1.1 and 1.9 | Keep |
| 8.4 | Nobody approves their own work | Original design | Keep |
| 8.5 | Provider choice, state paths and failing closed | #220, #227 | Keep |
| 8.6 | Runtime state is never committed | Original design | Keep |

## 9. Deferred audit findings 13 to 16

The findings are described in [Prompt Audit Findings](Prompt_Audit_Findings.md).

| Finding | Evidence | Proposal |
|---|---|---|
| 13. Skills are re-read before each action | 27 of 118 worker sessions read a skill twice. The mean cost was $0.0004 to $0.0032 per session, so agents mostly ignore the rule already | **Simplify** the wording as in row 5.1, in a normal story. An experiment would cost more than it could save |
| 14. When to update the Working Record | `Agent_Common_Core.md` and the role files give different rules, and no provider is routed to the Core file | **Simplify** to one rule: write it when work is interrupted, blocked, or continues in another session. The user confirms the rule first, because it changes what a clean stage leaves behind |
| 15. What the PO reads at closure | The PO instruction asks for the full Common Bootstrap; other text says closure is reduced. No failure was found | **Simplify**: name one file in one place. No experiment needed |
| 16. Agents estimate their own tokens | Telemetry already takes real counters from transcripts. #110 records that the estimates are wrong | **Remove** the per-step estimates and keep telemetry. No experiment needed. Coordinate with #110 |

## 10. The six ideas from the story

| Idea | Result |
|---|---|
| 1. Match the pipeline to story risk | Possible, but few stories qualify. Of 44 closed stories in sprints 12 to 18, 8 text-only stories already ran without a QA worker. Only 5 to 13 more could move, depending on how strictly low risk is defined |
| 2. One independent final check for low-risk stories | Combined with idea 1 as experiment C |
| 3. Short file list instead of manifests and receipts | Experiment B |
| 4. Re-read a skill only when needed | Wording change only. The saving is too small to test |
| 5. Goals and limits instead of step lists | Experiment D, on one skill |
| 6. Move reminders into scripts and hooks | Experiment A for bookkeeping. Rows 6.2 and 6.3 for reminders |

## 11. What the data shows

### Cost

Dollar figures use API list prices. They show relative size and are not the user's bill.

| Measure | Value | Sample |
|---|---|---|
| Worker cost per story, median | $3.27 (range $1.46 to $15.07) | 29 stories since 2026-11-23 |
| Orchestrator share of total cost | About 31%; telemetry does not record it | 12 main sessions |
| Estimated full cost per story, median | About $4.80 | $3.27 plus that share |
| Implementation, median | $0.91 | 29 stages |
| First review, median | $1.07 | 29 stages |
| Re-review, median | $1.14 | 14 stages |
| First QA run, median | $0.83 | 21 stages |

Worker cost was 48% cache writes, 30% cache reads and 22% output. `Token_Cost_Model_and_Priorities.md` treats cache reads as nearly all of the cost, so its priorities need a fresh look.

### Where the structure costs most

| Part | Share of total cost, at most |
|---|---|
| Resuming workers whose cache had expired | About 11% |
| Bookkeeping: state, telemetry, retro and PO records | About 11% |
| Manifests, not counting the context files they name (about 11 to 12% with them) | About 10% |
| Reading skills, first reads included | About 4 to 7% |
| Reading a skill again | Under 0.3% |

These are ceilings, not expected savings. A request that did several things had its whole cost split between them, and some of the work must still happen. The rows can overlap, so do not add them up.

### Idle workers

- All worker cache writes used a 5-minute lifetime. Claude Code's [documentation](https://code.claude.com/docs/en/prompt-caching) says that is the default for subagents.
- 53 of 109 resumes had to write most of the context again. This cost about $25.60 more than reading it from the cache. About half of that was in Technical Lead sessions, 40% in Developer sessions and 10% in QA sessions.
- A one-hour lifetime can be set, but it makes every write dearer. Applied to all 118 sessions it would have cost **more**: about $137 instead of $127. It pays only for workers that are later resumed.

### What review and QA found

In 31 stories of sprints 12 to 18:

- The reviewer asked for changes on 9 stories.
- QA found a real defect after approval on 3 stories:

| Story | Defect that review missed |
|---|---|
| ST-000335 | A rule that should have moved was still in another file |
| ST-000377 | The hook misread text containing backticks, `$1` and `$@` |
| ST-000378 | The new hook blocked a commit format that a workflow requires |

- Defects also passed both checks. One example is ST-000398: the hook added by ST-000378 showed a needless notice at session start in projects that manage their own hooks. It was found after the release.

QA found these by searching wider and trying unusual input. The second check is therefore useful for scripts, hooks and rules that exist in several files.

### Limits of this data

- One repository, mostly Markdown and Python, and few stories. Target projects may differ.
- The main sessions also contain user conversation, so the orchestrator share is rough.
- No run without a manifest exists for comparison. High compliance does not prove that the manifest caused it.
- "Opened a file" does not prove that the whole file was read.
- Nothing was measured on Antigravity or Codex.
