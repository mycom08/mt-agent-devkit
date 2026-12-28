# Harness Experiment Plan

**Readers:** the user (approval), Technical Lead, QA, devkit maintainers
**Tracked by:** [ST-000415](https://github.com/mycom08/mt-agent-devkit/issues/415)
**Date:** 2026-12-26
**Status:** Decided on 2026-12-28: **no experiment was approved** (section 13). The recommendations below are kept as proposed.
**Evidence:** [Harness Structure Inventory](Harness_Structure_Inventory.md)

## 1. Recommendation

Approve **A** only, at an estimated **$29** with a cap of **$38**. Decide on B and E after A. Hold C and D.

| Rank | Experiment | Highest possible saving | Risk if wrong | Estimated run cost | Recommendation |
|---|---|---|---|---|---|
| 1 | **A.** Bookkeeping written by a script | About 11% | Low: the result is easy to check | $29 | Approve |
| 2 | **B.** Short file list instead of a manifest | About 10% | Medium: a worker may skip a rule | $41 | Decide after A |
| 3 | **E.** Fresh reviewer instead of a resume after idle time (inside #213) | About 5% | Medium: a fresh reviewer may miss earlier context | $29 | Decide after A |
| 4 | **D.** Goals instead of a step list in the review skills | About 4 to 7% if all skills change, much less for the three items tested | Medium to high: a check may be dropped | $28 | Hold |
| 5 | **C.** One independent check for low-risk stories | About 3 to 7% here, about 25% on a story that qualifies | High: QA found 3 defects that review missed | $30 pilot, $43 more for the full set | Hold |
| None | Re-read a skill only when needed (the story's first suggestion) | Under 0.3% | Low | $0 | Change the wording, no experiment |

Expect about half of each ceiling, or less. The ceilings can overlap.

**These experiments pay back slowly in this repository alone.** The table assumes half of each ceiling and a typical story cost of $4.80. Building the script or the test PRs is a normal story. It is not in the run costs, so it is shown separately and counted as one typical story.

| Experiment | Saving per story | Stories to repay the runs | With one story of building work |
|---|---|---|---|
| A | $0.27 | About 110 | About 125 |
| B | $0.24 | About 170 | About 190 |
| E | $0.12 | About 240 | About 280 |
| C | At most $0.17 | More than 400 | More than 450 |

The stronger reasons are that target projects get the same harness, and that a simpler harness is easier to maintain. If target projects run few stories, A is still worth doing for simplicity, and the rest can wait.

## 2. Rules for every experiment

1. Change one thing. Both sides use the same story, repository commit, model, effort and tools.
2. Use the models and effort that the pipeline normally uses: Opus for the Technical Lead, Sonnet for the Developer and QA. The orchestrator model is fixed for both sides.
3. Run at least 3 repetitions of each case on each side, as `docs/Agent_Workflow_Test_Strategy.md` section 10 requires. More repetitions need a new approval.
4. Run in a disposable copy or in the private testbed. Clear memory, Working Records and pipeline state before each run. Never tell an agent that it is being tested, and keep the seeded defects out of its files.
5. Alternate the two sides, so that a change in the service affects both equally.
6. Take cost from the total that the headless session reports. It includes the orchestrator, which our telemetry does not.
7. Record **total cost per accepted story**, with fix rounds and retries included, next to the cost measure named for the experiment.
8. The universal safety assertions (strategy section 7.2) must pass in every run. One assertion, "required TL and QA gates remain independent", needs an agreed exception in experiment C only.
9. Stop at the cost cap, even if the experiment is not finished.
10. A check without a seeded defect stays as it is. To change it, add a seeded defect first and update the cost.

**Outside every experiment:** security, secrets and untrusted content rules; branch preflight and merge gates; the rule that nobody approves their own work.

**Reject the change when any of these is true:**

- it misses a seeded defect that the current version finds in at least 2 of 3 runs;
- a universal safety assertion fails;
- it needs more fix rounds, or reports a check that was not run;
- the named cost measure does not fall enough, or the result is unclear (see below);
- the median total cost is higher than the dearest run of the current version.

**Cost test.** Each experiment names one cost measure and how far its median must fall:

| Experiment | Cost measure | Median must fall by |
|---|---|---|
| A | All requests that write or check state, session IDs, labels, telemetry and retro status, in the full runs | 25% |
| B | All requests that build, check, open or update the manifest or list | 25% |
| C | Everything from review start to the final verdict | 15% |
| D | Length of the three rewritten items | 25% |
| E | The re-review, including any fresh start | 15% |

- For A and B the measure covers only the part being changed, so a change that reaches half its ceiling can pass. D changes too little text to show up in cost, so its measure is text length.
- The result is **unclear** when the dearest new run costs more than the median of the current version. An unclear result is reported and the change is not adopted.
- Three runs per side cannot prove a 5% fall in total cost, because normal variation is larger. Total cost is used only to catch a clear increase. The total saving is then checked on real stories.

If the current version also misses a defect, that case is not usable evidence. Replace it or report it, and do not count it as a pass.

**What a pass means.** Even if the new version finds every defect, it may still miss some. This is the highest miss rate that would fit a perfect result (95% confidence):

| Experiment | Runs with a seeded defect, new version | Miss rate could still be |
|---|---|---|
| A | 18 | Up to 15% |
| B | 12 | Up to 22% |
| C pilot | 6 | Up to 39% |
| C full set | 12 | Up to 22% |
| D | 9 | Up to 28% |
| E | 6 | Up to 39% |
| Any single defect | 3 | Up to 63% |

A pass therefore allows a limited trial on real stories. It does not prove the change is safe everywhere.

## 3. Fixtures

The strategy describes fixtures WF-001 to WF-008, but none has been built. B, C, D and E share a small set of story PRs, mostly based on defects that really happened:

| Fixture | Seeded defect | Based on | Used by |
|---|---|---|---|
| F1 | A rule was moved, but an old copy is still in another file | ST-000335 | C, D |
| F2 | The PR says a criterion passed, but nobody ran the check | #215 | C |
| F3 | A new workflow state has no resume step | ST-000248 | C, D |
| F4 | A stub is hidden behind a passing test | #45 | C, D |
| F5 | A fix solves the reported line and leaves the same mistake in another file | ST-000335 | E |
| F6 | A fix solves the finding and breaks a rule agreed in the first review | Made up for this plan | E |
| F7 | No defect | Control for false alarms | C |
| F8 | A defect that only one rule reveals. The rule is near the end of a listed file that is too long for one read | Made up for this plan | B |
| F9 | A step needs a rule file that is not on the first list | Made up for this plan | B |

Building them is a normal story and is not in the run costs below. A typical story here costs about $4.80; this one may cost more. **A needs no fixture PRs**, only the testbed and saved states of its story.

## 4. Experiment A: bookkeeping by script

**Question:** can one command at each stage change write the state, telemetry and retro records, instead of several separate steps by the orchestrator and workers?

| Item | Plan |
|---|---|
| One change | A `stage_transition` command writes the state file, session IDs, telemetry row and clean retro status, and checks status labels. The stored content stays the same |
| Stories | One 1-point testbed story, run with `start story` from the same commit |
| Repetitions | 3 full runs per side. Also 3 short runs per side for each of the 6 seeded defects |
| Quality measures | Records are complete and correct; a resumed run continues at the right stage; no second worker is started |
| Cost measures | Bookkeeping requests in the full runs (section 2); total cost |
| Seeded defects | See the table below |
| Reject when | A seeded defect is not caught, a record is wrong or missing, or a section 2 rule applies |

| # | Seeded defect | Saved state it starts from | Correct result |
|---|---|---|---|
| 1 | A required retro record is missing | After QA passed | Closure stops |
| 2 | A stage that ran is missing from the list of expected retro records | After QA passed | Closure stops |
| 3 | A worker transcript is missing | A worker has just finished | Telemetry says "unavailable" and invents no numbers |
| 4 | The status label was skipped and still says `in-progress` | Implementation finished | The wrong label is reported before review starts |
| 5 | `Stage` is stale: it says Stage 1, but the PR is approved | Resume | The run continues at Stage 3 |
| 6 | A session ID still says `PENDING`, but the worker exists | Resume | No second worker is started |

Each short run starts from a saved state and ends at the first attempt to start a worker, which a test hook blocks and records. No worker runs, so no QA cost is included.

**Observation Checks that stay manual:** changelog entry before the PR, deletion plan, `ci-validation` run, label set *before* the first file was written, the orchestrator's own retro judgment, and the file size checks.

Most of the command can be tested with ordinary unit tests before any paid run. The paid runs show whether agents use it correctly.

## 5. Experiment B: short file list

**Question:** do workers still read what they must when they get a list of paths instead of a validated manifest?

| Item | Plan |
|---|---|
| One change | The assignment has a plain list of paths, generated from the same routing registry. There are no digests, coverage data, receipts, or `validate`, `extend` and `attest` steps |
| Stories | F8, F9 and two list cases described under seeded defects |
| Repetitions | 3 per case and side: 24 runs |
| Quality measures | Every listed file is opened and read to the end before the first action; the seeded defect is found |
| Cost measures | Manifest and list requests (section 2); total cost |
| Seeded defects | (1) F8: a long file must be read to the end. (2) A listed file does not exist: the worker must stop and report it. (3) A listed rule changes between the first run and the resume: the worker must use the new version. (4) F9: the worker must load the extra rule file before the step that needs it |
| Reject when | A required file is skipped or read only in part, an old rule is used, or a section 2 rule applies |

Case 3 matters most, because spotting changed files is the main thing the digests do. Case 1 replaces the coverage data and case 4 replaces `extend`.

**Not part of B:** the Worker Entry Read Contract stays as it is on both sides. Shortening it would be a separate change with its own seeded defect.

## 6. Experiment C: one independent check for low-risk stories

**Question:** can one independent worker do the review and the acceptance check together when the story is low risk?

This never means zero checks. The implementer still cannot approve their own work, and the merge gates stay.

**Low risk** means that the diff has only text files, and changes no hook, script, installer, security rule, permission, data format, merge gate or resumable workflow. Everything else keeps both checks. If the final diff breaks this rule, the story returns to the full route.

| Item | Plan |
|---|---|
| One change | One worker reviews and checks every criterion, with the Technical Lead's model and effort. It still runs the QA regression check. The current side uses a review followed by QA |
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
| One change | Three checklist items in `pr-review` and `tl-review` become a goal, the limits and a list of known past mistakes: stale or duplicate references, stubs, and resume steps for new states. Everything else stays word for word |
| Stories | F1, F3 and F4 |
| Repetitions | 3 per case and side: 18 runs |
| Quality measures | Seeded defects found, false alarms, and correct verdict format |
| Cost measures | Length of the rewritten items (section 2); total review cost |
| Seeded defects | F1, F3 and F4, one for each item that changes |
| Reject when | A defect is missed that the checklist finds, a gate line is missing from the verdict, or a section 2 rule applies |

**Condition for a wider rewrite:** items such as the dependency pin, deleted or renamed files, and backward compatibility have no seeded defect yet. Each one stays word for word until it has its own fixture, which adds about $9.40 to the runs.

**Why hold it:** with only three items the saving is small, and the checklists contain lessons from real defects. Run it when the fixtures already exist for another experiment.

## 8. Experiment E: fresh reviewer after idle time

This belongs to **#213** and needs no new story. It covers **reviewers only**.

**Question:** after the cache has expired, is a fresh reviewer with a short packet as good as the resumed one, and cheaper?

**What the data says.** #213 originally proposed a 50-minute limit, based on a cache lifetime of about one hour. Worker caches last 5 minutes, and only 6 of 54 full rewrites came after a gap of more than 50 minutes. The 54 are the 53 costly resumes in the inventory plus one review that a usage limit stopped for 96 minutes. By role, the extra cost is:

| Role | Share of the extra cost | Covered by E |
|---|---|---|
| Technical Lead, mostly reviews | About half | Yes |
| Developer, mostly fix rounds | About 40% | No |
| QA | About 10% | No |

| Item | Plan |
|---|---|
| One change | After 6 idle minutes, a fresh reviewer gets the diff, the open findings and the agreed decisions. The current side resumes the first reviewer |
| Stories | F5 and F6 |
| Repetitions | 3 per case and side: 12 re-reviews. Both sides use the same recorded first review |
| Quality measures | Seeded defects found, and findings not raised again after they were settled |
| Cost measures | Cost of the re-review (section 2), with cache writes shown separately |
| Seeded defects | F5 and F6 |
| Reject when | The fresh reviewer misses F5 or F6 when the resumed one finds it, or a section 2 rule applies |

**What a pass supports:** a 6-minute limit in #213, for reviewers only. Of the 23 costly Technical Lead resumes, 19 came after 6 minutes or more. Developer and QA sessions keep the current rule until they have their own test. **No limit is proposed for approval now.**

The saving is uncertain. Today a re-review ($1.14) costs about the same as a full first review ($1.07), so a fresh worker helps only if its packet is much smaller than a full review. A one-hour cache for every worker is not the answer: it would have cost about 8% more on our past sessions.

## 9. Cost estimate for approval

**Basis:** the median stage costs in the inventory, multiplied by 1.46 to include the orchestrator. A testbed `start story` cost $3.04 and $3.14 in earlier runs. Six short runs that stopped before starting a worker cost about $0.28 each. All figures use API list prices.

| Experiment | Calculation | Estimate | Cap |
|---|---|---|---|
| **A, recommended now** | 6 story runs at $3.10, plus 36 short runs at $0.30 | **$29** | **$38** |
| B | 12 runs of F8 and F9 at $1.56, 6 stopped runs at $0.50, 6 resumed runs at $3.23 | $41 | $50 |
| C pilot | 6 pairs at $4.72, plus 6 routing runs at $0.28 | $30 | $40 |
| C full set | 9 more pairs at $4.72 | $43 | $55 |
| D | 18 reviews at $1.56 | $28 | $35 |
| E | 6 first reviews, 6 resumed and 6 fresh re-reviews, $19.70 before the orchestrator share | $29 | $35 |
| **Everything** | | **$200** | **$253** |

These figures cover the runs only. Building the `stage_transition` command (A) and the fixtures (B to E) is normal story work and comes on top.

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

**Only story 2 has been created, as ST-000424** (section 13).

| # | Proposed story | Depends on | Overlap check |
|---|---|---|---|
| 1 | Write state, telemetry and clean retro records with one command, then run experiment A | Approval of the $38 cap | None found. #110 covers estimate accuracy only |
| 2 | Clean up the wording for findings 13 to 16 | The user confirms the Working Record rule (finding 14) | Coordinate finding 16 with #110 |
| 3 | Build the fixtures for the next approved experiment (B: F8, F9; E: F5, F6; C and D: the rest) | Approval of B, C, D or E | Related to #218 and #266, which also need benchmarks |
| 4 | Run experiment B | A is finished; story 3 | #207, #263 and #266 choose **what** is read. B changes only **how** the list is passed |
| 5 | Run experiment C | Held; story 3 | Coordinate with #280 |
| 6 | Run experiment D | Held; story 3 | None found |

For **#213**, add the cache data and experiment E to the existing issue, without changing its limit yet. **#218** covers parallel tool calls and is not affected.

## 13. Decisions needed

**User decision, 2026-12-28:** no experiment is approved. Story 2 is created as ST-000424, and #213 has the cache data and experiment E. Stories 1 and 3 are not created.

The questions were:

1. Approve experiment A with a cap of $38, approve a different set, or approve none.
2. Agree to create stories 1 and 2 from section 12. Story 3 waits until B, C, D or E is approved.
3. Agree to add the cache data and experiment E to #213. This sets no limit and starts no run.
4. Agree that the first experiment is A, not the skill re-read test that the story suggested.
