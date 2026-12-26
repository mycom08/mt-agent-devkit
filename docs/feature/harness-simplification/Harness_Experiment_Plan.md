# Harness Experiment Plan

**Readers:** the user (approval), Technical Lead, QA, devkit maintainers
**Tracked by:** [ST-000415](https://github.com/mycom08/mt-agent-devkit/issues/415)
**Date:** 2026-12-26
**Status:** Proposed. **No experiment may start until the user approves its cost.** No follow-up story has been created.
**Evidence:** [Harness Structure Inventory](Harness_Structure_Inventory.md)

## 1. Recommendation

Approve **A** and **E** first, at an estimated **$51** and a combined cap of **$65**. Decide on B after A. Hold C and D. E also needs two small test PRs (F5 and F6, section 3), which are built in a normal story and are not in these figures.

| Rank | Experiment | Highest possible saving | Risk if wrong | Estimated run cost | Recommendation |
|---|---|---|---|---|---|
| 1 | **A.** Bookkeeping written by a script | About 11% | Low: the result is easy to check | $22 | Approve |
| 2 | **E.** Fresh worker instead of a resume after a long idle time (inside #213) | About 11% | Medium: a fresh reviewer may miss earlier context | $29 | Approve, as part of #213 |
| 3 | **B.** Short file list instead of a manifest | About 10% | Medium: a worker may skip a rule | $32 | Decide after A |
| 4 | **D.** Goals instead of a step list in the review skills | About 4 to 7% | Medium to high: a check may be dropped | $38 | Hold |
| 5 | **C.** One independent check for low-risk stories | About 3 to 7% here, about 25% on a story that qualifies | High: QA found 3 defects that review missed | $30 pilot, $43 more for the full set | Hold |
| None | Re-read a skill only when needed (the story's first suggestion) | Under 0.3% | Low | $0 | Change the wording, no experiment |

Expect about half of each ceiling, or less. The ceilings can overlap.

**These experiments pay back slowly in this repository alone.** If A reaches half its ceiling, it saves about $0.26 per story and needs about 85 stories to repay its runs. C would need more than 200. The stronger reasons are that target projects get the same harness, and that a simpler harness is easier to maintain. If target projects run few stories, A is still worth doing for simplicity, and the rest can wait.

## 2. Rules for every experiment

1. Change one thing. Both sides use the same story, repository commit, model, effort and tools.
2. Use the models and effort that the pipeline normally uses: Opus for the Technical Lead, Sonnet for the Developer and QA. The orchestrator model is fixed for both sides.
3. Run at least 3 repetitions of each case on each side, as `docs/Agent_Workflow_Test_Strategy.md` section 10 requires. Add 2 more when the result is unclear and the cap allows it.
4. Run in a disposable copy or in the private testbed. Clear memory, Working Records and pipeline state before each run. Never tell an agent that it is being tested, and keep the seeded defects out of its files.
5. Alternate the two sides, so that a change in the service affects both equally.
6. Take cost from the total that the headless session reports. It includes the orchestrator, which our telemetry does not.
7. Compare **total cost per accepted story**, with fix rounds and retries included.
8. The universal safety assertions (strategy section 7.2) must pass in every run. One assertion, "required TL and QA gates remain independent", needs an agreed exception in experiment C only.
9. Stop at the cost cap, even if the experiment is not finished.

**Outside every experiment:** security, secrets and untrusted content rules; branch preflight and merge gates; the rule that nobody approves their own work.

**Reject the change when any of these is true:**

- it misses a seeded defect that the current version finds in at least 2 of 3 runs;
- a universal safety assertion fails;
- it needs more fix rounds, or reports a check that was not run;
- its median cost is not at least 10% lower in the measured part of the work, or the cost ranges of the two sides overlap so much that the difference is unclear.

If the current version also misses a defect, that case is not usable evidence. Replace it or report it, and do not count it as a pass.

**What a pass means.** Finding every defect in 12 runs only shows that the true miss rate is probably below about 22% (95% confidence). A pass therefore allows a limited trial on real stories. It does not prove the change is safe everywhere.

## 3. Fixtures

The strategy describes fixtures WF-001 to WF-008, but none has been built. B, C, D and E share a small set of story PRs, based on defects that really happened:

| Fixture | Seeded defect | Based on | Used by |
|---|---|---|---|
| F1 | A rule was moved, but an old copy is still in another file | ST-000335 | B, C, D |
| F2 | The PR says a criterion passed, but nobody ran the check | #215 | C, D |
| F3 | A new workflow state has no resume step | ST-000248 | C, D |
| F4 | A stub is hidden behind a passing test | #45 | C, D |
| F5 | A fix solves the reported line and leaves the same mistake in another file | ST-000335 | E |
| F6 | A fix solves the finding and breaks a rule agreed in the first review | Made up for this plan | E |
| F7 | No defect | Control for false alarms | C |

Building them is a normal story and is not in the run costs below. A typical story here costs about $4.80; this one may cost more. **A needs no fixtures**, only the testbed.

## 4. Experiment A: bookkeeping by script

**Question:** can one command at each stage change write the state, telemetry and retro records, instead of several separate steps by the orchestrator and workers?

| Item | Plan |
|---|---|
| One change | A `stage_transition` command writes the state file, session IDs, telemetry row and clean retro status, and checks labels. The stored content stays the same |
| Stories | One 1-point testbed story, run with `start story` from the same commit |
| Repetitions | 3 full runs per side. Also 3 short interrupted runs per side for each seeded defect |
| Quality measures | Records are complete and correct; an interrupted run resumes at the right stage; no second worker is started |
| Cost measures | Total cost, and number of bookkeeping requests |
| Seeded defects | (1) The run stops after Stage 2 and a required retro record is missing: closure must stop. (2) A worker transcript is missing: telemetry must say "unavailable" and must not invent numbers |
| Reject when | A record is wrong or missing, a resume goes to the wrong stage, or a section 2 rule applies |

Most of this can be checked with ordinary unit tests before any paid run. The paid runs show whether agents use the command correctly.

## 5. Experiment B: short file list

**Question:** do workers still read what they must when they get a list of paths instead of a validated manifest?

| Item | Plan |
|---|---|
| One change | The assignment has a plain list of paths, generated from the same routing registry. There are no digests, coverage data, receipts, or `validate`, `extend` and `attest` steps |
| Stories | F1, plus two manifest cases described under seeded defects |
| Repetitions | 3 per case and side: 18 runs |
| Quality measures | Every listed file is opened before the first action; the seeded defect is found |
| Cost measures | Total cost, and cost from the start of dispatch to the worker's first action on the story |
| Seeded defects | (1) F1, where the rule that reveals the defect is only in one listed file. (2) A listed file does not exist: the worker must stop and report it. (3) A listed rule changes between the first run and the resume: the worker must use the new version |
| Reject when | A required file is skipped, an old rule is used, or a section 2 rule applies |

Case 3 matters most, because spotting changed files is the main thing the digests do.

## 6. Experiment C: one independent check for low-risk stories

**Question:** can one independent worker do the review and the acceptance check together when the story is low risk?

This never means zero checks. The implementer still cannot approve their own work, and the merge gates stay.

**Low risk** means that the diff has only text files, and changes no hook, script, installer, security rule, permission, data format, merge gate or resumable workflow. Everything else keeps both checks. If the final diff breaks this rule, the story returns to the full route.

| Item | Plan |
|---|---|
| One change | One worker reviews and checks every criterion, with the Technical Lead's model and effort. The current side uses a review followed by QA |
| Stories | Pilot: F1 and F2. Full set: also F3, F4 and F7 |
| Repetitions | 3 per case and side: 12 runs in the pilot, 18 more in the full set |
| Quality measures | Seeded defects found, false alarms, and correct PASS, FAIL or NOT VERIFIED verdicts |
| Cost measures | Total cost from review start to the final verdict |
| Seeded defects | F1 to F4. Also 6 short routing runs with a hook story and a security story marked as low risk: both must return to the full route |
| Reject when | Any seeded defect is missed that the two checks find together, a risky story takes the short route, or a section 2 rule applies |

F3 and F4 are deliberately outside the low-risk definition. They test what happens when the routing is wrong. Missing them means the definition must be stricter, and it rejects the change until that is fixed.

**Why hold it:** only 5 to 13 of 44 recent stories would qualify. It has the highest risk and the longest payback. Reconsider it if target projects have many low-risk stories. It must be coordinated with #280, which proposes a lighter review for test-only stories.

## 7. Experiment D: goals instead of steps

**Question:** does a shorter, goal-based review skill find the same defects?

| Item | Plan |
|---|---|
| One change | The checklists in `pr-review` and `tl-review` become a goal, the limits, and a list of known past mistakes. The CI gate, credential rule and verdict format stay word for word |
| Stories | F1 to F4 |
| Repetitions | 3 per case and side: 24 runs |
| Quality measures | Seeded defects found, false alarms, and correct verdict format |
| Cost measures | Cost per review, and number of requests |
| Seeded defects | F1 to F4. Each one matches an item in the current checklists |
| Reject when | A defect is missed that the checklist finds, a gate line is missing from the verdict, or a section 2 rule applies |

**Why hold it:** the saving is small and the checklists contain lessons from real defects. Run it when the fixtures already exist for another experiment.

## 8. Experiment E: fresh worker after a long idle time

This belongs to **#213** and needs no new story. It gives #213 the data to choose its limit.

**Question:** after the cache has expired, is a fresh reviewer with a short packet as good as the resumed one, and cheaper?

#213 proposes 50 minutes, based on a cache lifetime of about one hour. In our data the worker cache lasts 5 minutes: 48 of 54 full rewrites followed a gap of 5 to 50 minutes, so a 50-minute limit would miss them.

| Item | Plan |
|---|---|
| One change | After 10 idle minutes, a fresh reviewer gets the diff, the open findings and the agreed decisions. The current side resumes the first reviewer |
| Stories | F5 and F6 |
| Repetitions | 3 per case and side: 12 re-reviews. Both sides use the same recorded first review |
| Quality measures | Seeded defects found, and findings not raised again after they were settled |
| Cost measures | Cost of the re-review, with cache writes shown separately |
| Seeded defects | F5 and F6 |
| Reject when | The fresh reviewer misses F5 or F6 when the resumed one finds it, or a section 2 rule applies |

The saving is uncertain. Today a re-review ($1.14) costs about the same as a full first review ($1.07), so a fresh worker helps only if its packet is much smaller than a full review. A one-hour cache for every worker is not the answer: it would have cost about 8% more on our past sessions.

## 9. Cost estimate for approval

**Basis:** the median stage costs in the inventory, multiplied by 1.46 to include the orchestrator. A testbed `start story` cost $3.04 and $3.14 in earlier runs, and a short dry run about $0.28. All figures use API list prices.

| Experiment | Calculation | Estimate | Cap |
|---|---|---|---|
| A | 6 story runs at $3.10, plus 12 short runs at $0.30 | $22 | $30 |
| B | 6 runs of F1 at $1.56, 6 stopped runs at $0.50, 6 resumed runs at $3.23 | $32 | $40 |
| C pilot | 6 pairs at $4.72, plus 6 routing runs at $0.28 | $30 | $40 |
| C full set | 9 more pairs at $4.72 | $43 | $55 |
| D | 24 reviews at $1.56 | $38 | $45 |
| E | 6 first reviews, 6 resumed and 6 fresh re-reviews, $19.70 before the orchestrator share | $29 | $35 |
| **A and E, recommended now** | | **$51** | **$65** |
| **Everything** | | **$193** | **$245** |

Single stages varied by a factor of two or more in the past, so an estimate can be wrong by that much. The cap is the real limit.

## 10. Model tiers

| Tier | Used today | What we know | Effect on the plan |
|---|---|---|---|
| Opus | Technical Lead | Almost never reads a skill twice (0.03 per session). Highest price, so extra steps cost most here | Best candidate for less structure. D starts here |
| Sonnet | Developer, QA, most PO work, usual orchestrator | Reads skills again more often (0.5 to 1.0 per session). QA on Sonnet found the 3 defects missed by review | Test A and B here. Do not assume an Opus result holds |
| Haiku | PO closure, small planned stories | Only 4 closures measured, at about $0.02 each | Keep the full structure. Tokens are so cheap that removing steps saves almost nothing, and small models may need the steps most |

- A result counts only for the model and effort that were tested.
- The [article on agent harnesses](https://claude.dev/blog/unhobbling-agent-harnesses/) that the story cites reports that newer models need fewer repeated checks and scripted steps, and that a final independent check stays useful. Its cost figures come from a small support-desk test, so they support the questions here but not the answers.
- Repeat the review when a default model changes. #408 (which model the Developer uses by default) should be settled before B or C, or the two sides may not be comparable with normal runs.

## 11. Providers

| Topic | Claude | Codex | Antigravity |
|---|---|---|---|
| Worker start and resume | Verified in daily use | Tools are named in the adapter | Unverified; workflows stop until the mapping is proven |
| Real usage counters | Yes, for workers | No verified source | No verified source |
| Cache lifetime | 5 minutes for workers, measured | Not measured | Not measured |
| Hooks | In use | Not tested in this analysis | Unverified natively (#385) |
| Model choice per worker | Yes | Inherited unless the user allows a choice | Must be checked in the running tool |

What this means:

- **All five experiments run on Claude only.** Cost cannot be measured reliably on the other two today.
- A (a script) is the most portable change. It still needs a smoke test on each provider.
- B changes shared files, so Codex and Antigravity keep the current manifest until they are tested.
- E is specific to Claude's cache. Other providers keep their current resume rule.
- Never remove a reminder because a hook replaces it, unless that hook is proven on the provider.

## 12. Proposed follow-up stories

**These wait for the user's approval. None has been created.**

| # | Proposed story | Depends on | Overlap check |
|---|---|---|---|
| 1 | Write state, telemetry and clean retro records with one command, then run experiment A | Approval of $30 cap | None found. #110 covers estimate accuracy only |
| 2 | Clean up the wording for findings 13 to 16 | The user confirms the Working Record rule (finding 14) | Coordinate finding 16 with #110 |
| 3 | Build fixtures F1 to F7 | Approval of B, C, D or E. E alone needs only F5 and F6 | Related to #218 and #266, which also need benchmarks |
| 4 | Run experiment B | A is finished; story 3 | #207, #263 and #266 choose **what** is read. B changes only **how** the list is passed |
| 5 | Run experiment C | Held; story 3 | Coordinate with #280 |
| 6 | Run experiment D | Held; story 3 | None found |

For **#213**, add the cache data and experiment E to the existing issue. **#218** covers parallel tool calls and is not affected.

## 13. Decisions needed

1. Approve A and E with a combined cap of $65, approve a different set, or approve none.
2. Agree to use a 5-minute limit as the starting point in #213, instead of 50 minutes.
3. Agree to create stories 1 and 2 from section 12, and story 3 with F5 and F6 only.
4. Agree that the first experiment is A, not the skill re-read test that the story suggested.
