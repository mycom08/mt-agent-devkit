# Shared Pipeline Stages

Used by [Sprint Workflow](Sprint_Workflow.md) and [Start Story Workflow](Start_Story_Workflow.md). Session IDs are maintained by the orchestrator across stages.

---

---

## Explicit Manifest Dispatch — Every Worker Assignment

Before every story worker spawn or resume, build and validate a manifest with `.mt-agent-devkit/scripts/read_manifest.py` using the single `.mt-agent-devkit/contracts/read-routing.json`; follow `.mt-agent-devkit/contracts/Read_Manifest.md`. This applies to implementation, independent TL/Developer review, QA, PO closure, all fix/recheck resumes, and triggered specialist questions. Supply concrete provider/layout/bindings, role/task/stage/session identity, bounded canonical story/evidence inputs and new delta pointers. Select the registry task; do not maintain another startup list in this workflow. Unsupported or insufficient specialist context blocks rather than broadening startup.

Immediately before the selected adapter dispatch, validate against current sources and routing. BLOCKED stops before spawning. Pass the validated manifest and Worker Entry Read Contract below verbatim with the ordinary assignment. Successful returned-coverage receipts are explicit worker attestations after truncation recovery; a live session, summary, digest, or build PASS never proves a read. Missing identity follows fresh/expired reads; omission requires matching provider/session/source/coverage/relevant-route provenance. Fresh and expired specialist/closure tasks retain their reduced contracts.

During work extend and validate for observable triggers before governed actions. Register accepted completion, telemetry and waiting triggers through the canonical registry only; preserve their existing authoritative policies. No initial manifest suppresses a new safety rule, authorizes a mutation, or removes independent review/QA. Record manifest/receipt pointers in bound runtime handoffs; never commit them. Sequential supported reads remain valid when batching is unavailable.

---

## Model and Effort Overrides

The model named at each spawn in these stages (a model policy, or a model name in a project that states one) is the workflow default. A project may override it in `.mt-agent-devkit/project_settings.json` under `agent_models`, keyed by role or by model policy (`implementation`, `design-review`, `standard`, `closure`); the orchestrator resolves it once at workflow start and pins it in the pipeline state (`orchestrator_instructions.md` §Agent model overrides). Example: `{"agent_models": {"Developer": {"model": "opus"}, "closure": {"model": "haiku", "effort": "low"} } }`. Per field, the first set value wins: explicit user instruction, role override, policy override, plan tier, adapter policy, workflow default. Spawn and resume each worker with the pinned model and effort for its role and policy; a model the provider does not expose, or an unsupported effort, falls back to the adapter policy for that field and is reported. The telemetry row records the model actually used.

---

## Task Ownership and Validation Delegation

The orchestrator coordinates the assigned stages and enforces their gates. A TL
request addressed to Developer remains Developer's responsibility; route it to
that owner rather than taking over the task. An acceptance criterion or an
evidence-before-activation requirement does not itself authorize additional
worker delegation.

The assigned implementer owns implementation self-checks and test fixtures. QA
owns independent behavioral validation and per-AC evidence at Stage 3, subject
to this workflow's explicit fast-path and QA-implementer routing exceptions.
Keep activation disabled when required evidence is pending; hand the reviewable
candidate and fixtures to the assigned validator. Do not create a separate
native-test team during implementation merely to satisfy a later validation
gate or duplicate QA's work.

Spawn additional test workers only when the workflow explicitly assigns that
delegation or the user explicitly requests it. Before dispatch, identify the
owning role, current stage, bounded purpose and existing evidence being reused.
After a failed test attempt, diagnose it with the owning agent before scheduling
another worker; failure alone is not a reason to spawn replacements. Preserve
failed evidence and use the existing session where valid. These ownership rules
do not waive implementer checks, baseline preparation or independent acceptance.

---

## Worker Entry Read Contract

For every fresh worker spawn or expired-session restart, include this contract verbatim in the ordinary role packet, together with the selected adapter, concrete bindings and canonical role instruction path. It applies before discovery commands or shell-based context loading; a rule inside an unread role file cannot enforce that boundary by itself. A valid same-session resume retains only unchanged reads with successful returned-coverage provenance; the validated manifest supplies new task/evidence deltas and all invalidated or unknown reads.

```text
Before any shell command, use the runtime's native file-reading tool when
available (Claude: Read) to read the supplied selected provider adapter first,
then the canonical role instruction, directly from their original paths and
in full. Complete successful returned coverage before proceeding; follow up
truncated reads with that same tool. Shell cat/sed/Python output, persisted
tool-output files and preloaded summaries do not substitute for these reads.
Use the same direct native tool for subsequent mandatory full-file reads
routed by the role. This read gate precedes command batching and discovery.
If no native file-reading tool exists, use the selected provider's supported
file-reading mechanism: a shell read of the supplied adapter itself is the
only preparatory shell exception; read it before any other shell command,
then follow its sanctioned mechanism. Do not invent a Read tool or transfer
another provider's procedure. Missing adapter/bindings or unavailable required
file-reading capability blocks before other commands or state access.
```

---

## Story Base Preflight (before Bug Reproduction and Stage 0)

**Interrupted Stage 1 recovery for a `status:ready` story:** Before new-story `inspect`, check whether the intended local story branch already exists. If it does, read the pipeline state without writing. Resume after branch creation only when state names this story at Stage 0 or 1, records a full Verified Base SHA, the checked-out branch is the intended story branch, its full tip SHA equals that recorded base SHA, and `git status --porcelain` is empty. Then record Story Branch, continue Stage 1 after `create`, and update status; do not repeat Bug Reproduction, Stage 0, `inspect`, or `create`. If any check fails or state is missing, stop and report the exact mismatch for explicit state recovery; do not switch, delete, reset, or recreate a branch. A fresh Sprint run with no state uses the same fail-closed rule.

For each new Stage 0 entry, read the story's immutable `Base Branch`, derive its intended story branch per `Story_Standard.md`, and run `branch_preflight.py inspect --mode github --base <Base Branch> --story-branch <story-branch>` **before any pipeline-state, retro, issue-comment, status, or product write**. Keep the full Base SHA and Remote Base SHA in the current invocation for Stage 1. A missing Base Branch or BLOCKED result stops without a write or recovery action. Stage 1 uses `create`, which repeats inspection. Stories entering directly at Stage 2 or 3 use their existing branch and state; do not create another branch.

---

## Bug Reproduction Pre-Flight (runs immediately ahead of Stage 0 — bug stories only)

Runs once for each new `status:ready` story entering Stage 0 — Sprint Workflow's per-story loop or Start Story Workflow's ready entry. A resumed `status:in-progress` story continues from its recorded stage without rerunning this check. Does **not** run when a story enters directly at Stage 2 or Stage 3 (already past implementation).

**1. Is this story subject to pre-flight?** Read the issue's labels (`gh issue view <number> --json labels`) — subject to pre-flight only if the `bug` label is present.
- **Not a bug story** → skip this entire section; proceed directly to Stage 0.

**2. Read the Repro Command.** Parse `**Repro Command:**` from the issue body's `## Reproduction` section.
- **Field absent, empty, or literally `unknown`** → **skip path**: proceed directly to Stage 0 — today's behavior (Stage 1 implementer reproduces as part of its own work) is preserved unchanged. Do not attempt execution.
- **Field present with a real command** → continue to step 3.

**3. Attempt reproduction.** Run the `Repro Command` value **verbatim** — never a command synthesised from AC prose or any other field — in the repo root, using whichever shell tool the command's syntax implies.
- **The tool itself cannot be invoked** (the shell reports the command/binary is missing — e.g. `command not found`, `'X' is not recognized`, `ENOENT` — a tooling-availability error, not a test result) → **skip path**: proceed directly to Stage 0, same as step 2's skip. Record nothing further.
- **The command executes to completion** (regardless of exit code) → continue to step 4.

**4. Evaluate the result** against the story's `**Expected:**` / `**Actual:**` fields:
- **Observed output matches `**Actual:**`** → **Reproduced.**
  - Record a short repro artifact (command run, tool used, observed failure) and pass it directly in the Stage 1 spawn prompt, in addition to the story body, as the implementer's confirmed starting evidence.
  - Proceed to Stage 0 → Stage 1 as normal.
- **Observed output does not match `**Actual:**`** (command passes cleanly, or fails in a way inconsistent with the reported defect) → **Not reproduced.**
  - Do **not** spawn any Stage 1 agent for this story.
  - Report the repro steps and result: post a comment on the issue with the command run, the story's `**Expected:**`/`**Actual:**`, and what was actually observed.
  - Leave the story's status label **unchanged**.
  - **Sprint Workflow:** append the story ID to the `Repro Skipped:` field in the pipeline state file; skip this story and continue to the next `status:ready` story not already recorded in `Repro Skipped:` for this run.
  - **Start Story Workflow:** report the result to the user and **stop** — do not proceed to Stage 0 for this story.

---

## Stage 0 — Implementer Routing

Enter Stage 0 only after Story Base Preflight passed. State writes below use that verified result; story status and product writes wait for Stage 1 branch creation.

**Read the story body** to get `**Assigned:**` and classify the story:

Run `gh issue view <number> --json body,labels` to read the story body and labels.

Store `Implementer` in the pipeline state file. This determines which agent runs Stage 1 and which agent reviews in Stage 2.

| `**Assigned:**` value | Stage 1 agent | Stage 2 reviewer | Stage 3 validator |
|---|---|---|---|
| `Developer` | Developer | Technical Lead | QA |
| `Technical Lead` | Technical Lead | Developer (peer review) | QA |
| `QA` | QA | Technical Lead | Skipped — PO validates AC directly (forced PO spawn in both `PO Execution` modes) |
| `Business Analyst` | Business Analyst | Technical Lead | QA |
| `UI/UX Designer` | UI/UX Designer | Technical Lead | QA |

> If the `**Assigned:**` field is missing or contains an unrecognised value, stop and notify the user before proceeding.

**Feature context detection:**

An explicit Feature/Phase passed by the user or orchestrator is authoritative.
Use the current story's explicit Feature/Phase; never supply a fixed feature or
phase from a previous story. Do not require a `feature:` prefix on a user-selected
plain kebab-case label. If an
explicit feature and tracker metadata conflict, stop for clarification.


Run `gh issue view <number> --json labels --jq '.labels[].name'` and inspect the labels:
- If a label matching `feature:*` exists → extract the feature name; store as `Feature` in pipeline state
- If a label matching `phase-*` exists → extract the phase number; store as `Phase` in pipeline state
- If neither found → retain explicit Feature/Phase when supplied; otherwise store `Feature: none` and `Phase: none`

Pass `Feature` and `Phase` to all agents spawned in Stages 1–3 so they can route to the correct `docs/feature/<Feature>/` and `tests/feature/<Feature>/` paths.

**Story type classification:** Read the story's **Technical Scope** section and classify:
- `Type: non-behavioral` — all files listed are docs, config, YAML, or Markdown; no source code files, no DB migrations, no behavioral API spec changes
- `Type: behavioral` — any source code file, DB migration, or behavioral API change is listed
- If Technical Scope is absent or ambiguous → default to `Type: behavioral`

Store `Type` in the pipeline state file. It controls fast-path routing in Stages 3 and 4. **`Type` never routes Stage 2** — in this repo the shipped product is its Markdown (templates, rules, instructions, workflows), so a `non-behavioral` diff is still a change to agent behaviour and always gets a full reviewer.

**Post-Done fix (hotfix):** when the Developer reports a fix PR for a story that was `status:done` (`dev-hotfix`), continue at Stage 2. A post-Done fix always takes the behavioral path of Stages 3 and 4, so no fast path skips the Technical Lead or QA.

---

## Stage transition command — mandatory at every stage change

`.mt-agent-devkit/scripts/stage_transition.py` writes the pipeline state, session ID, telemetry row and clean retro status, and checks the story status. Never write the expected list, a telemetry row, a session ID or a clean retro record by hand. `<common>` is `--provider <provider> --runtime-root <RUNTIME_ROOT> --run <run-id> --story ST-XXXXXX`; strict mode adds `--mode strict --story-file <story MD>`.

```bash
# before the spawn or resume
python .mt-agent-devkit/scripts/stage_transition.py start <common> --stage <stage> --role <Role> --kind <kind>
# as soon as a spawn returns its handle
python .mt-agent-devkit/scripts/stage_transition.py session <common> --stage <stage> --role <Role> --session-id <handle>
# after actual completion
python .mt-agent-devkit/scripts/stage_transition.py end <common> --stage <stage> --role <Role> --status completed --model <model> --retro clean
```

- **Stage names:** only `start` adds an expected entry, and it fixes the name. Every fix, re-check, consultation or re-run gets its own name (`fix-1`, `review-rr1`, `stage-3-qa-rr1`); name it in the worker packet so the worker's retro record uses it.
- **Roles:** `Developer`, `Technical_Lead`, `QA`, `Product_Owner`, `Business_Analyst`, `UI_UX_Designer`, `Orchestrator`. An inline PO activity passes `--role PO`, and `--session-mode orchestrator_inline` at `start`. An `Orchestrator` stage is inline and has no `session` call.
- **Resumed session:** pass `--session-id <handle>` to `start`, before the resume, so it captures the start boundary; no `session` call. An expired session: `--session-mode expired_session_resume` without a handle, then `session`.
- **`end`:** `--status` is `completed`, `blocked`, `failed` or `interrupted`. Pass `--retro clean` only when the worker reported clean (for your own stage, when your evaluation is clean); omit it otherwise, which records `unknown` and blocks closure. A record the worker wrote is kept. Add `--session-final-tokens <n>` only for a count the harness reports.

| `--kind` | Stage | Status at `start` | Status after a completed `end` |
|---|---|---|---|
| `implement` | Stage 1 | ready, in-progress | review |
| `review` | Stage 2, re-reviews | review, testing | review, testing |
| `qa` | Stage 3, re-checks | testing | testing |
| `closure` | Stage 4 | testing (done for a late closure) | done |
| `total` | Stage `story_total` | done | done |
| `fix` | fix round | in-progress, review, testing | review, testing |
| `hotfix` | post-Done fix | done, hotfix | review |
| `consult` | design or consultation | in-progress, review, testing | in-progress, review, testing |
| `refine` | refinement, sprint retro | not checked | not checked |
| `sprint` | `--story sprint-N` activity | not checked | not checked |

**Exit codes.** `0` done. `2` blocked: fix the reported cause, never write the missing record by hand. `3` wrong status: `start` wrote nothing, `end` recorded the stage; correct the status before continuing, since the command never changes it. `4` a worker may already exist: find it and record its handle with `session`, or, after confirming there is none, run `session` with `--no-worker` and repeat `start`. Repeating `start` or `end` completes only what is missing.

**Gates.** Closure `start` stops when an earlier stage has no row or retro record. The first `start` of a story stops when the previous story reached closure without its closure and `story_total` rows. `story_total` `end` checks its whole story, which covers the last story of a run. Run `check <common> --gate resume` when resuming (it reports a stale `Stage` and `PENDING` sessions), `--gate next-story` before Stage 0 overwrites the state, and `--gate final` (without `--story` for the whole run) before the state file is deleted. A story started before this command only gets warnings.

**Story total.** The `story_total` row spans wall-clock time, waits included, from the first implementation start to the end of the latest completed closure since the latest hotfix, both read from the stage rows of every run of this provider; refinement is excluded and a hotfix keeps the original start. A time without a row that proves it is unavailable, and so is the duration unless both are known. Its `end` stops before writing anything when that closure has no row. A later total in the same run is named `story_total-2`; `telemetry.py aggregate` leaves these rows out of the run duration.

**Late closure.** A story that is `done` with no closure stage since its latest hotfix (else since its start) blocks the next one. Run `start --kind closure` for it with the run ID of its other stages, then `end`, then its `story_total` stage. The late closure stores its times as unavailable; never relabel the story or write records by hand.

**Earlier runs.** A stage of the story left open in an earlier run since its latest hotfix blocks closure. Finish it with `end` and that run's ID, with `--status interrupted` if its worker did not finish.

**State file.** The command writes `Stage`, `Updated` and the session line; the orchestrator writes the other fields.

## Telemetry collection — mandatory after every completed stage

`end` writes exactly one Schema v1 JSON Lines record per stage (including a non-behavioral fast path, recorded as an `Orchestrator` stage) to `{RUNTIME_ROOT}/tmp/token-metrics/<run-id>.jsonl`; this runtime directory is gitignored and never committed. `--notes` is a short fact: never transcript paths, prompt content, secrets, issue tokens, tool input, or full tool output.

Times come from the transcript, else from the command's own clock; a time with no evidence is null and listed in `unavailable_fields`. The `story_total` row takes its times from the story's stage rows instead (**Story total** above). Never supply times by hand. Usage extraction is provider-specific (see the selected adapter); without supported data the row is explicitly unavailable. Never estimate usage or label final-context tokens as cumulative consumption. Aggregate with `python .mt-agent-devkit/scripts/telemetry.py aggregate --input {RUNTIME_ROOT}/tmp/token-metrics/<run-id>.jsonl`; malformed input, duplicate stage identities and mixed schemas stop the run.

Inline PO activities under `PO Execution: orchestrator` write one `role: PO`, `session_mode: orchestrator_inline` row each with `usage_source: unavailable`, and every story ends with one `Orchestrator` `story_total` stage in both modes, run after Stage 4; both follow the orchestrator instructions (inline PO activity procedure and Measuring the saving (R1)). Compare the modes only with `telemetry.py compare`; a story without a harness-reported orchestrator total is unmeasured, never estimated.

### Bounded same-session resume

This applies to every fix, review re-check, QA re-check and consultation resume. Explicit read manifests consume the stage identity; they do not define another telemetry policy. `start` with `--session-id` captures the start boundary while the worker is idle, and `end` captures the end boundary and counts only that interval, through the collector's `--start-boundary` / `--end-boundary` extraction. Run `end` after actual completion and before any further use of that session. A capture or extraction that fails leaves the usage explicitly unavailable; it is never replaced by a whole-session extraction.

Snapshots contain version 1, provider, hashed session/source identity, stable
filesystem identity, complete-line byte offset and prefix digest. Both snapshots
are verified before counting; replacement, truncation, prefix edits, malformed
records and read races fail. Only the selected interval contributes request IDs
and request-scoped tool IDs; a request crossing its start fails attribution.
Exact streaming duplicates within the interval count once; conflicting usage
or tool evidence fails. An unchanged validated interval proves zero only with
established session evidence; an empty file or missing discovery remains unknown.

All schema 1 usage fields require complete finalized request evidence or
comparable endpoint-aligned session checkpoints. Request evidence uses a
supported terminal `message.stop_reason`, consistent input/cache values and the
final streamed output for each request. Cumulative checkpoints additionally
require existing `type: result`, matching native `session_id`,
`usage_scope: session`, `usage_definition: claude-token-usage-v1`, all four
nonnegative token counters, complete attributable request/tool evidence and
monotonic counters throughout the interval. Their input/cache deltas must agree
with request evidence; bounded output is the validated output delta. Do not add
markers to a source transcript or infer cumulative semantics from a generic
result. Without these checkpoint markers, complete finalized requests remain
the alternative; a whole-session output summary never substitutes for bounded
output. Any missing metric makes the entire usage unavailable or errors.

Codex and Antigravity retain their explicit `harness` fallback; generated layouts
and synthetic checkpoint fixtures do not certify native transcript support.

---


## Waiting for CI and long verification

In GitHub mode, pending CI routes to `.mt-agent-devkit/contracts/Wait_Work.md` (ci-watch); keep its wait ID and native command/session identity. PENDING cannot advance review or merge; FAIL/cancel/timeout routes to fixes. NO RUN uses the existing explicit zero-check evidence gate, never automatic PASS. After waiting, revalidate exact head and approval scope. Strict mode uses local verification without GitHub.

For long local verification, use `.mt-agent-devkit/contracts/Local_Verify.md` (local-verify) with the full required command, selected provider bindings and a new run ID. Launch once; resume only supported waits on that identity. Missing completion is not success. Keep provider-local logs and independent verification gates.

These observable triggers route to the shared waiting contracts; Canonical read routing registers them once. Do not create another startup read list. Selected adapters own command lifecycle support; unverified native wakeup remains unavailable.

---

## Stage 1 — Implementation

**Orchestrator pre-spawn:** initialize `Retro Contract: exception-v1` and record each actual stage/actor with `stage_transition.py start` before it executes; `start` adds its expected completion identity. Follow `Agent_Common_Bootstrap.md §7`; do not create a retro skeleton. Observe trigger events throughout work. Already-started legacy runs explicitly keep their prior contract and existing history.

1. **Spawn** the agent matching the `Implementer` role — **Developer → `model policy: implementation`**; any other implementer role → **model policy: standard**
   > **Plan tier (an implementing Developer only; never peer review, QA, Technical Lead or PO):** a story with `**Plan:** <path>` whose plan reads `Status: Approved` and `Tier: small` routes to the adapter's `small` mapping, only when no explicit user instruction or `agent_models` entry set the model (a higher source's effort still wins). Before routing, check the plan's `Size:` line against the `small` limits in `story-implementation-plan` (at most 8 steps, largest file at most 2,000 lines, at most 4,000 lines to read); over any limit, use the `implementation` policy. A plan not `Approved`, or tier `default`, changes nothing. **Stall:** a `small`-tier Developer returning on a design question or a failed step check; increment `Plan Stalls` in the pipeline state. At 2 or more (a state file without `Plan Stalls` reads as 0), the next fresh Developer uses the `implementation` policy. An adapter with no `small` mapping treats `small` as `default`.
   > **Spawn-prompt reminder (mandatory-reading references):** name the exact mandatory read set in the role instruction. A Developer packet names the task skill from the `developer_instructions.md` load map (`dev-implement` for a story; `dev-hotfix` for a post-Done bug) and the Developer reads its spawn-time skills and observable routes; never offer the full cross-role Story Standard as a startup alternative. Preserve the selected adapter, role instruction and Common/role Bootstrap full-read gates.
2. Agent reads its own instruction files, memory, and rules
3. **Read the story:** Agent reads the assigned story from GitHub (`status:in-progress` or next `status:ready` story via `gh issue view`)
4. **New `status:ready` entry that has not passed interrupted Stage 1 recovery, before the first story status or product write** → run `branch_preflight.py create` for the branch named in Story Base Preflight, passing its full verified Base SHA and Remote Base SHA (`--expected-remote-sha`). `create` repeats inspection. Record Story Branch only after successful full-SHA verification; a block stops without stash, reset, rebase, or auto-repair. **Resumed `status:in-progress` entry:** use the recorded stage, story branch, and session; do not call `create` again. If the recorded branch or state cannot be verified, stop for state recovery before any write.
5. **After successful branch creation on a new entry** → have `stage_transition.py session` write `impl_session` (the implementer handle) to state, then update story status to `in-progress`.
6. **CI/CD check:** if the story's Technical Scope includes any file under `.github/workflows/`, the implementer **must** follow `.mt-agent-devkit/rules/CICD_Validation_Guide.md` before opening a PR
7. **Deletion pre-check** — if the story involves deleting files: before executing any `git rm` or file deletion, post a comment on the GitHub Issue listing every file planned for deletion
8. Agent implements; commits follow the `git-workflow` skill (Conventional Commits header and `Story: ST-XXXXXX` footer)
9. **After implementation is ready for review** → open PR; update story label to `status:review`
10. Agent evaluates/completes its bound retrospective metadata under `Agent_Common_Bootstrap.md §7`; only required triggers load/write retrospective guidance and contributions before reporting back.
11. **If blocked on external input** → agent follows the **Blocked Story Procedure** below; orchestrator stops the pipeline and notifies the user
12. On completion → proceed to Stage 2

### Stub/TODO Scan & Verification-Only Outcome (implementer executes before step 9)

**Stub/TODO scan (mandatory):** For every file in the story's Technical Scope (and any file the diff touches), grep for stub markers (`TODO`, `FIXME`, "left as", "not part of this scope", "extension point") in content the story's own AC describes as functional. Any hit must be either implemented in this story, or explicitly recorded — visibly, in the issue thread, not just a code comment — as deferred to a **named, existing or newly-created** backlog story. A stub with no owning story is a blocking finding, not an accepted risk.

**Verification-only outcome (self-certified):** If your diff against the target branch touches nothing but docs/changelog (no template, workflow, or script files), mark the story `Outcome: verification-only` in the pipeline state file, in addition to your normal completion report. Stage 2/3 still perform one independent spot-check rather than trusting this tag blindly. If a reviewer/QA spot-check contradicts the tag, that is treated as an implementer accuracy issue in retro.

### Mid-Implementation Consultation Procedure (orchestrator executes when Developer reports a question)

When the implementer returns with a mid-implementation consultation report instead of a completion report:

1. **Read the report** — identify `Owner` (TL / PO / both) and the specific `Question`.

2. **Spawn or resume the answering agent(s):**
   - If `Owner` is TL → spawn/resume Technical Lead (**model policy: standard**) with the question and story context
   - If `Owner` is PO → spawn/resume Product Owner (**model policy: standard**) with the question and story context; the assignment names the `po-answer-questions` skill (manifest task `scope_question`). **`PO Execution: orchestrator`:** do not spawn; the orchestrator answers inline as PO (load `po-core`, `po-answer-questions` and `po-comment`, each at its point of use, set `po_session: inline`, append `PO Skills`, one `orchestrator_inline` telemetry row with stage `consultation-c<N>`) and posts the answer as a reply on the issue. If the answer needs a defer, a split or **any** AC body edit, it is not decided inline: run the Scope-Change Escalation below instead
   - If `Owner` is both → spawn both in parallel (**model policy: standard** for each) (single orchestrator message)
   - Under `PO Execution: orchestrator` with `Owner` both → spawn TL only, then answer the PO part inline after TL's answer, as above

   Spawn prompt must include:
   - Story ID and GitHub Issue number
   - The Developer's exact question and decision needed (from the report)
   - Where the Developer paused (from the report)
   - Instruction: *"The Developer has already posted the question as a comment on the GitHub Issue. Read that comment, then post your answer as a reply comment on the same issue — this keeps the full decision trail on the story. Then report your answer back to the orchestrator in one clear sentence."*
   - For a TL owner on a **fresh spawn** (not a resume): name the `tl-answer` task skill (`technical_lead_instructions.md` load map) and its reduced read set instead of the full Pre-Work Checklist

3. **Collect the answer(s).** If both TL and PO are consulted, wait for both before resuming the Developer.

4. **Resume the implementer** via `the selected adapter's resume operation` to `impl_session` (spawn new if expired). Pass:
   - The answer(s) from TL and/or PO
   - A reminder of where they paused
   - Instruction to continue implementation

5. **Do not change story label** — it remains `status:in-progress` throughout.

6. **Loop limit:** counts toward the story's Impl→Reviewer loop limit if the consultation causes a re-review cycle; does not count otherwise.

> **Distinguish from Blocked Story Procedure:** Use this when the question can be answered by TL or PO from existing context. Use the Blocked Story Procedure only when the answer requires input that no internal agent can provide (external system access, user preference, credentials, etc.).

### Scope-Change Escalation (`PO Execution: orchestrator`)

Once Stage 1 has started, a defer, a split or **any** AC body edit is never decided inline in `orchestrator` mode, at any later stage: a consultation answer, the Stage 3 acceptance gate, the Merge Procedure pre-check or Stage 4 closure (for example dropping a NOT VERIFIED AC). Every AC body edit counts, whatever its direction, so the merging actor never judges whether its own edit lowers the bar. The orchestrator stops the story and runs the Blocked Story Procedure below with the **user** as the owner to tag: the request states the proposed change and the AC it affects. The story stays blocked until the user's decision is recorded on it; `Resume_Story_Workflow.md` then applies exactly that decision and resumes the recorded stage. `subagent` mode is unchanged: the PO decides.

### Blocked Story Procedure (agent executes when external input is required)

1. Resolve **who to tag** following the lookup order in `.mt-agent-devkit/rules/Blocked_Request.md` § Step 1 — if no match is found, report back to the orchestrator to ask the user before proceeding
2. Fill in the template with the resolved name, confirmed items, missing items, and helpful commands
3. Write the filled-in content to `{RUNTIME_ROOT}/tmp/blocked_<story-id>.md`
4. Post the filled-in comment on the story issue; change the story label to `status:blocked`
5. Return to orchestrator: `"Blocked — awaiting external input. Comment posted on story ST-XXXXXX."`

### Orchestrator Observation Check — Stage 1

After the implementer reports completion, append a bullet to `Observations:` for each item that did **not** happen. Prefix each with the category tag.

- `[skipped-step]` Story status updated to `in-progress` before any file was written?
- `[skipped-step]` CHANGELOG.md updated with a bullet entry before opening PR?
- `[skipped-step]` If story deletes files: deletion plan recorded (GitHub Issue comment) before any `git rm` executed?
- `[skipped-step]` Story status updated to `review` after implementation was ready?
- `[skipped-step]` If story touches `.github/workflows/`: passing `ci-validation` run URL present in PR description?
- `[skipped-step]` `stage_transition.py` `start`, `session` and `end` run for every Stage 1 stage, each ending with exit 0?

---

## Stage 2 — Review

> **No fast path here — every story gets a reviewer agent, whatever its `Type`.** A `Type: non-behavioral` diff in this repo still edits the Markdown that target-project agents execute, so an orchestrator-only diff read is not a substitute for Technical Lead review. Stages 3 and 4 keep their non-behavioral fast paths; Stage 2 does not have one.

### Review (all stories, `Type: behavioral` and `Type: non-behavioral` alike)

1. **Spawn** the reviewer agent based on the routing table in Stage 0; record its handle with `stage_transition.py session` (`reviewer_session`)
   - Default: **Technical Lead** reviews (**model policy: design-review**)
   - Exception: if `Implementer` is `Technical Lead` → **Developer** does peer review (**model policy: implementation**); the spawn packet names the `pr-review` task skill (`developer_instructions.md` load map)
   - If Stage 1 reported `Outcome: verification-only` → right-size effort: read the implementer's cited evidence directly and perform **one** targeted spot-check instead of full re-verification; escalate only if there's a specific reason to distrust the evidence. Default to **model policy: standard** instead of design-review — Technical Lead reviewer only; a Developer peer reviewer stays on implementation policy.
   - When the reviewer is Technical Lead, the spawn packet names the `tl-review` task skill (`technical_lead_instructions.md` load map), which requires `pr-review`.
2. Reviewer reads its own instruction files, memory, and rules
3. **Reviewer reviews the PR** (use `gh pr comment` — GitHub blocks self-approval via `gh pr review --approve`); an approval comment cites the current head SHA as `**Approved-SHA:** <sha>` (`gh pr view <PR-number> --json headRefOid --jq '.headRefOid'`) and states `**Test-Doc-Review:** required` or `not required` — the Merge Procedure's Approval-scope gate reads both back later
   - **Stub/TODO re-check:** confirm the implementer's Stage 1 scan was actually done — spot-check for stub markers in AC-functional content. A hit with no owning backlog story blocks approval (see `tl-review` for the full checklist).
4. **If changes requested** → resume Implementer via `the selected adapter's resume operation` to `impl_session` with reviewer feedback (spawn new if expired); on Implementer completion **resume Reviewer via `reviewer_session` to re-review** (spawn new if expired)
5. Reviewer evaluates/completes its own metadata under `Agent_Common_Bootstrap.md §7`; only required triggers load/write its contribution before handoff.
6. **If approved** → the reviewer (Technical Lead, or the Developer peer-reviewing Technical Lead work) sets the story to `status:testing` with the approval (`pr-review`); confirm the label and set it if missing, then proceed to Stage 3. Do not merge here

### Orchestrator Observation Check — Stage 2

Append a bullet to `Observations:` for each item that did **not** happen:

- `[skipped-step]` `stage_transition.py` `start`, `session` and `end` run for every Stage 2 stage, each ending with exit 0?

---

## Stage 3 — QA Validation

**Acceptance gate — every route:** Before recording testing-pass or invoking Merge Procedure, read and apply `Story_Standard.md §14` to the current canonical scope. Require the applicable independent validation report with a verdict/evidence for every remaining AC. Any FAIL, NOT VERIFIED, absent verdict, or insufficient evidence stops advancement; neither green automation, reviewer approval, skipped validation nor a non-behavioral fast path overrides this gate. Record the reason and missing evidence, retain the unresolved testing/open state, and use the existing external-blocker procedure when needed. Scope splits must be approved (by the user under `PO Execution: orchestrator`, through the Scope-Change Escalation), tracked and linked in revised story bodies before renewed QA sign-off; never reinterpret prior NOT VERIFIED as PASS.

> **Merge gate — behavioral stories:** The Merge Procedure fires only at behavioral path step 9 — after QA confirms automation passes. Do NOT execute it at Stage 3 entry or immediately after Stage 2 approval.

1. **If `Implementer` is `QA`** → skip a separate QA agent; always **spawn** Product Owner (**forced spawn** in both `PO Execution` modes, never inline: the spawned PO is the only independent evidence producer here) (**model policy: standard**, manifest task `po_validation`) and name the `po-validate-ac` skill (`.mt-agent-devkit/skills/po-validate-ac/SKILL.md`) in the assignment. PO validates each AC independently and records the applicable per-AC report under the acceptance gate before the orchestrator executes the **Merge Procedure** below, then proceed to Stage 4

### Non-behavioral fast path (`Type: non-behavioral`)

2. Read each AC from the story body and the current state of each file listed in Technical Scope via `gh pr diff` or Read tool:
   - **Every AC confirmed** → record QA sign-off; execute the **Merge Procedure** below; proceed to Stage 4
   - **Any AC requires domain knowledge not derivable from the files** → fall back to the behavioral path below for full QA agent validation
3. If AC issues found, resume Implementer via `impl_session` (spawn new if expired); re-run this fast path on completion

**Record QA sign-off:** post QA sign-off comment on the GitHub Issue

### Behavioral path (`Type: behavioral`)

5. **Spawn** QA agent (**model policy: standard**); record its handle with `stage_transition.py session` (`qa_session`)
6. QA reads its validated manifest: `qa_instructions.md`, the Common skills and `qa-core`, `QA_Memory.md`, then `qa-validate` and `qa-testing`
7. QA validates story acceptance criteria, runs test scenarios, checks regression risk
   - If Stage 1 reported `Outcome: verification-only` → read the implementer's cited evidence and perform **one** targeted spot-check instead of full re-verification; escalate only if there's a specific reason to distrust it. Skip the test-scenario document per the verification-only exception in `qa-testing`.
8. **If story AC issues found** → resume Implementer via `the selected adapter's resume operation` to `impl_session` with QA findings (spawn new if expired); on Implementer completion **resume QA via `the selected adapter's resume operation` to `qa_session`** to revalidate (spawn new if expired)
9. **If story AC passed** → QA updates automation coverage for the story then runs the full automation suite to check for regressions (`qa-regression`; the pre-PR gate for QA as implementer is `pre-pr-gate`)
   - **If automation fails** → QA reports regression failures as a story comment → resume Implementer via `impl_session` to fix (spawn new if expired); on completion resume QA to revalidate (counts toward loop limit)
   - **If automation passes** → QA evaluates/completes its bound metadata under `Agent_Common_Bootstrap.md §7`, loading/writing only triggered contributions; orchestrator executes the **Merge Procedure** below
10. On merge confirmed → proceed to Stage 4

### Merge Procedure (orchestrator executes directly — no agent spawn)

**Acceptance evidence pre-check (both modes, before any merge command):** Re-read the current story scope and the applicable independent per-AC validation report under `Story_Standard.md §14`. Confirm every remaining AC is PASS with sufficient evidence against the artifact being merged. A missing report, stale scope, FAIL, or NOT VERIFIED aborts merge even if CI/review passed. For an approved split, verify the tracked follow-up/body links and renewed QA confirmation after the scope update. Existing CI and approval-SHA gates remain independent and required where applicable.

0. **CI-check gate (mandatory, independent of reviewer sign-off):** run `gh pr checks <PR-number> --repo mycom08/mt-agent-devkit`. Three distinct states at head — resolve each on its own terms, and never treat "no checks reported" as equivalent to "checks passed":
   - **State 1 — checks reported, all `completed`, none `fail`:** gate satisfied against the head SHA.
   - **State 2 — pending or failed evidence:** both block advancement, but waiting is distinct from failure. Pending/in-progress checks route to ci-watch using a bounded supported wait; window expiry remains PENDING. Failed, cancelled or timed-out checks route to fixes or a truthful blocked report. Re-run the gate at the exact current head after completion; reviewer approval does not override it.
   - **State 3 — zero checks reported:** this is **not** State 1. Determine which of two distinct causes applies before proceeding — they resolve differently:
     - **(a) A CI-suppression token (e.g. `[skip ci]`) sits in the head commit's message.** This suppresses the run for the whole push — `validate-templates.yml`'s `paths:` filter is evaluated against the PR's entire changed-file set on every push, not the individually pushed commit, so a bookkeeping-only commit landing last does not by itself explain an empty rollup when the total diff still touches `.claude/agents/templates/**` or `.claude/agents/workflows/**`. To resolve: walk the branch's commits backward from head and find the most recent SHA that actually has a recorded check-run (`gh api repos/mycom08/mt-agent-devkit/commits/<SHA>/check-runs`) — that SHA is the last push that wasn't suppressed. If its run is `completed` and passing, the gate is satisfied **against that SHA**, not head; record which SHA was used. If no such run exists, or it failed, treat this the same as State 2 and abort.
     - **(b) No commit's push ever produced a run because no path in the PR's whole changed-file set (`gh pr diff <PR-number> --name-only`) matches `validate-templates.yml`'s `paths:` filter.** Nothing was ever eligible. State this outcome explicitly rather than proceeding silently: the merge decision rests entirely on reviewer sign-off, with the absence of any eligible check recorded as a deliberate, evidenced exception — not as a passed check.
   - **Prior-run scope:** record the prior evidence SHA, current head and every file changed between them; verify the suppression cause and that the permitted exception covers that scope. Helper prior candidates remain NO RUN until this explicit decision.
   - **Audit requirement (whichever state leads to a merge):** before step 2 below, post a `gh pr comment` recording which state applied (1 / 3a / 3b) and the evidence used.
0a. **Approval-scope gate (mandatory, independent of the CI gate):** find the most recent `**Approved-SHA:**` the reviewer cited at Stage 2 and diff it against the current head: `git diff <Approved-SHA> <head-SHA> --no-renames --name-status`. No `Approved-SHA` recorded: do not merge; resume the reviewer (`reviewer_session`) until one is recorded.
    Read the reviewer's `**Test-Doc-Review:**` line from the same approval comment, then apply the case that fits:
    1. **Unchanged** (no file listed): the approval stands.
    2. **Test scenario documents only, review not requested:** every entry is added (`A`) or changed (`M`), each is a test scenario document of this story, and the line says `not required`. The approval stands.
    3. **Test scenario documents only, review requested or unstated:** the same files, but the line says `required` or is missing. Do not merge; resume the reviewer (`reviewer_session`) with just the post-approval delta and wait for a refreshed approval.
    4. **Any other change**, including a test script, a deleted file or another story's document: the approval no longer covers what would merge. Do not merge; resume the reviewer (`reviewer_session`) with just the post-approval delta and get a refreshed `Approved-SHA`.
    - A test scenario document of this story is a `.md` file under a `docs/**/test-scenarios/` folder, or a `*Test_Scenario*.md` file under `docs/sprints/`, with the story ID (`ST-XXXXXX` or `ST_XXXXXX`) in its file name.
    - Agent runtime state gets no exception: memory, working records, retrospectives, telemetry and pipeline state stay uncommitted, so a tracked change to them is case 4.
    - After a refreshed approval, run this gate again against the new `Approved-SHA`.
    - Add to the same audit comment as step 0 the case (1-4) that applied, including one that forced a re-review, and the files changed since approval (`none` for case 1).
1. Get the PR branch name: `gh pr view <PR-number> --repo mycom08/mt-agent-devkit --json headRefName --jq '.headRefName'`
2. Merge the PR: `gh pr merge <PR-number> --repo mycom08/mt-agent-devkit --merge`
3. Delete the remote dev branch: `git push origin --delete <branch-name>`
4. Switch local branch to target: `git checkout main`
5. Pull to sync: `git pull origin main`

> **No-branch-protection note:** on a repo without required-status-checks support, steps 0 and 0a above are the *only* enforcement that exists — treat both as non-optional baseline pipeline behavior.

### Orchestrator Observation Check — Stage 3

Append a bullet to `Observations:` for each item that did **not** happen:

- `[skipped-step]` `stage_transition.py` `start`, `session` and `end` run for every Stage 3 stage, each ending with exit 0?

---

## Stage 4 — PO Story Closure

**Acceptance pre-check — both paths and modes:** Before any checkbox, done-status or closure write, apply `Story_Standard.md §14`: confirm merge and current independent PASS evidence for every remaining AC. FAIL, NOT VERIFIED, missing verdicts or insufficient evidence stop closure; a previous testing-pass summary is insufficient when its scope/evidence is stale. An auto-closed issue is not acceptance evidence; reopen it if unresolved verification remains. An approved tracked split requires updated linked bodies and renewed QA of the remaining scope before advancement. Fast-path and skipped-validator exceptions do not waive per-AC verification.

> **GitHub mode closure-comment ordering (mandatory pre-check on both paths, not a memory item):** before posting any closure comment, apply the closure-comment ordering in the `po-verify-close` skill (`.mt-agent-devkit/skills/po-verify-close/SKILL.md`, Close step 1): check `gh issue view <number> --json state --jq '.state'` first, and on `CLOSED` post the comment with a separate `gh issue comment`.

> **Roadmap update (orchestrator-direct, both paths, github and strict):** the orchestrator, not the PO agent, updates `docs/Project_Roadmap.md` only when this story makes a topic change bucket (Now / Next / Later / Done) or introduces a new topic; edit that topic's one line and `Last updated`, and leave the file untouched otherwise. When the file is missing, report it and skip; never create it here. In github mode commit and push the edit straight to the base branch (per the `po-plan-docs` skill); in strict mode commit it locally on `sprint-N-dev`. Closure is incremental; the sprint-end reconciliation is a separate story's job.

### Non-behavioral fast path (`Type: non-behavioral`)

1. Orchestrator executes closure directly — no PO agent spawn:
   - Tick all AC checkboxes in the issue body (`gh issue edit` with `--body-file`); remove all `status:*` labels and add `status:done`; close the issue
2. **Roadmap update:** apply the roadmap update rule above (orchestrator-direct)
3. **Start Story Workflow:** pipeline ends here

### Behavioral path (`Type: behavioral`)

**`PO Execution: orchestrator`:** do not spawn. The orchestrator closes the story inline as PO per the orchestrator instructions' inline PO activity procedure: load `po-core`, `po-verify-close` and `po-comment`, each at its point of use; set `po_session: inline` and append `stage4-closure: po-core, po-verify-close, po-comment, comment` to `PO Skills`; read `Product_Owner_Memory.md` if this is the run's first PO activity; then perform step 3 below in full, including the judgement checks the merge pre-check does not cover (Definition of Done and open comments, backward compatibility, elevated verification). Skip the PO Working Record, record the completion identity with role `Orchestrator`, and write one `orchestrator_inline` telemetry row (stage `stage4-closure`). A scope change found here follows the Scope-Change Escalation. **`PO Execution: subagent`:** steps 1–5 below, unchanged.

1. **Spawn** Product Owner agent (**model policy: closure**, manifest task `closure`); record its handle with `stage_transition.py session` (`po_session`) (resume via `po_session` if still active from a previous story in this sprint); name the `po-verify-close` skill in the assignment
2. PO reads for closure only — **skip Project_Priming and reading/writing the Working Record**: the one Common file that Selected Common Routing in the PO instructions selects (full file, every section mandatory), `{RUNTIME_ROOT}/memory/Product_Owner_Memory.md`, and the `po-core`, `po-verify-close` and `po-comment` skills
3. PO verifies acceptance and closes the story per `po-verify-close` (`.mt-agent-devkit/skills/po-verify-close/SKILL.md`): acceptance questions, evidence check including the elevated-verification and implementer = validator closure signals, AC ticking with `--body-file`, `status:done` and close
4. PO evaluates/completes its own metadata under `Agent_Common_Bootstrap.md §7`; only required triggers load/write its contribution before handoff.
5. **Roadmap update, then Start Story Workflow:** after the PO closure completes the orchestrator applies the roadmap update rule above; pipeline ends here

### Orchestrator Observation Check — Stage 4

Append a bullet to `Observations:` for each item that did **not** happen:

- `[skipped-step]` If behavioral: `po_session` saved in state file immediately after spawn? Under `PO Execution: orchestrator`, `po_session: inline` with a `stage4-closure` entry in `PO Skills` satisfies this.
- `[skipped-step]` `stage_transition.py` `start`, `session` and `end` run for every Stage 4 and `story_total` stage, each ending with exit 0?
- `[skipped-step]` `Orchestrator` story-total telemetry row written after Stage 4 (both modes; `unavailable` when the harness reports no orchestrator count)?

After completing this check → **proceed to Stage 5**.

---

## Stage 5 — Story Retrospective [BETA: enabled]

> **Beta toggle:** If this heading reads `[BETA: disabled]`, skip this stage entirely — for `continue sprint` proceed to next story (Stage 0); for `start story` proceed to Retro Review.

Stage 5 validates completion evidence, not placeholder completeness; it never invents lessons or spawns clean roles for retros.

### 5.1 — Evaluate orchestrator observations

Evaluate the authoritative trigger policy in `Agent_Common_Bootstrap.md §7` against actual observations, not the mere presence of a bookkeeping list. Record the actual Orchestrator identity (the `story_total` stage); write its contribution only when triggered. Independent review/QA fix counts share the policy's repeated-round threshold. Late triggers update the same role identity and preserve earlier lessons.

### 5.2 — Validate expected contributions

Run the bound retro-completion helper `check` against the explicit completed stage/actor identity list. Missing/unknown evaluations or required role contributions block story completion; do not convert placeholders to “not submitted” and continue. A clean-only result completes without reading or creating a story retro. A mixed result reads only the helper's required source paths. Preserve all source history for later review and aggregation. Explicit legacy-started state follows its prior owned-section completion path; new-contract runs never infer evaluation from old retro files.

### Orchestrator Observation Check — Stage 5

Append a bullet to `Observations:` for each item that did **not** happen:

- `[skipped-step]` `stage_transition.py check --gate final` clear for this story?
- `[skipped-step]` Orchestrator trigger evaluation recorded, with populated contribution only if required?
- `[skipped-step]` Ran `wc -c {RUNTIME_ROOT}/working-record/*_Working_Record.md`; append one bullet per file over 10,000 chars, naming the file and its size.
- `[skipped-step]` Ran `wc -c {RUNTIME_ROOT}/memory/*_Memory*.md` (covers both single-file memory and, for Dev/QA/TL, the two-tier live index + `_Archive` file — see `Agent_Common_Read_On_Demand.md §8`); append one bullet per file over 40,000 chars, naming the file and its size.

After completing Stage 5 → **for `continue sprint`: proceed to next story (Stage 0). For `start story`: proceed to Retro Review.**

