<!-- Included by: templates/github/workflows/Refine_Sprint_Workflow_template.md, templates/strict/workflows/Refine_Sprint_Workflow_template.md -->

<!-- SHARED-START -->
# Refine Sprint Workflow

Triggered by: `"refine sprint"` or `"/refine-sprint"` in {ENTRYPOINT}

**Sprint identification:**
The orchestrator loads the `sprint-status` skill (`.mt-agent-devkit/skills/sprint-status/SKILL.md`) and takes the target sprint from its section 5.

**Story fetch:**
- **GitHub mode:** `gh issue list --label "sprint-N" --label "status:open" --state open`
- **Strict mode:** Glob `{RUNTIME_ROOT}/docs/stories/*.md`, filter by `**Sprint:** sprint-N` AND `**Status:** open`

---

## Pipeline State

The orchestrator maintains `{RUNTIME_ROOT}/tmp/refine_pipeline_state.md` to support resumption after unexpected termination and to preserve session IDs across stages.

**On pipeline start — always check this file first:**
- If the file **exists** → read it and resume from the recorded stage and sessions
- If the file **does not exist** → start fresh from Stage 1

**State file format:**
```markdown
# Refine Pipeline State
**Sprint:** sprint-N
**Stage:** <1 | 2 | 3 | 3A | 4>
**Loop Count:** <per-story loop counts, e.g. "#125: 1, #126: 1">
**PO Execution:** <subagent | orchestrator> (resolved once at workflow start; a resumed run keeps it)
**Implementation Plan:** <true | false> (resolved once at workflow start; a resumed run keeps it)
**Agent Models:** <JSON object keyed "<Role>/<policy>" | none> (resolved once at workflow start; a resumed run keeps it)
**PO Skills:** <one entry per inline PO activity, e.g. "refine-stage2-c1: po-core, po-answer-questions, po-comment, comment", or empty>
**PO Memory:** <read, or empty>
**Plans:** <one line per story while `Implementation Plan: true`, or empty>
**Sessions:**
- dev_session: <session_handle or empty>
- tl_session: <session_handle or empty>
- qa_session: <session_handle or empty>
- ba_session: <session_handle or empty>
- po_session: <session_handle, inline (`orchestrator` mode), or empty>
**Updated:** YYYY-MM-DDTHH:MM
**Observations:**
```

**Write rules:** Create at Stage 1 entry. Update `Stage` + `Updated` after each stage transition. `stage_transition.py` writes `Sessions` (Stage Records): record a handle only on spawn, never on a resume. Set `PO Execution` at Stage 1 entry per the orchestrator instructions and keep it unchanged on resume. Set `Implementation Plan` the same way, from `project_settings.py implementation_plan` per the orchestrator instructions: set at Stage 1 entry, carry forward unchanged on every update and resume, never re-read mid-run; a state file that predates the field resolves it once and then pins it. Set `Agent Models` the same way, from `project_settings.py agent_models` per the orchestrator instructions: set at Stage 1 entry, carry forward unchanged on every update and resume, never re-read mid-run; a state file that predates the field resolves it once and then pins it, never silently meaning `none`. In `orchestrator` mode, write `po_session: inline` and append `PO Skills` at each inline PO activity, and set `PO Memory: read` at the first one. Increment per-story loop count at the start of Stage 3. Append a one-line bullet to `Observations:` whenever the orchestrator makes a judgment call not covered by this workflow. Delete after workflow review is complete (see Stage 4).

---

## Stage Records

Record every refinement stage with `stage_transition.py` (`Shared_Pipeline_Stages.md` → Stage transition command): `--kind refine` for one story, `--kind sprint --story sprint-N` for an activity covering several. Pass `--state-file <refine state file>` and `--session-key <dev_session | tl_session | qa_session | ba_session | po_session>`; `Stage` stays yours to update.

---

## Stage 1 — Implementer Story Review

1. Orchestrator fetches all stories in the target sprint (using the story fetch method above), reads each story's `**Assigned:**` field, and groups stories by assignee role
2. **Orchestrator pre-fetches full story content** and passes it directly in each agent prompt — agents do not need to re-fetch stories
3. **Spawn** one agent per role that has assigned stories (**policy: standard** for Developer/QA/Business Analyst; **policy: design-review** for Technical Lead); record each handle with `stage_transition.py session` under `dev_session`, `tl_session`, `qa_session`, `ba_session`. If all stories belong to one role, spawn a single agent — no parallel spawn needed. If multiple roles are present, spawn them in parallel simultaneously.
4. Each agent reads its own instruction files (instructions + memory + rules)
5. Each agent reviews the story bodies passed in the prompt and performs two mandatory checks per story:
   - **API surface check:** For every endpoint, field, or behavior referenced in the ACs, confirm it exists in the project's API spec (check `docs/api/` or equivalent) or is explicitly scoped for delivery within the same sprint. If not found, flag as an open question to TL.
   - **Unit-test AC check:** If the story introduces new service-layer methods or functions, confirm an explicit unit-test AC is present (e.g., "Unit tests added for all new service methods"). If missing, flag as an open question to PO.
   - **Step-positioning check:** If an AC describes a position in a multi-step sequence using only outer boundaries (e.g., "after X and before Z"), and the sequence has intermediate steps not named in the AC, flag as an open question to PO — boundary-only positioning is ambiguous when middle steps exist.
6. For each story with open points, the agent records questions:
   - **GitHub mode:** post **one GitHub issue comment** following the `comment` skill's format; technical/design questions → tag **TL**; scope/AC questions → tag **PO**; a single comment per story may contain questions for both agents
   - **Strict mode:** append one comment entry to the story MD `## Comments` section (see `Strict_Mode_Story_Guide.md` §Comments Section format); mark with `→ TL` or `→ PO` per question type; one entry per story covers all questions
7. For each story with **no** open points, the agent still records an explicit **cleared note** through the same channel as step 6 — GitHub mode: one issue comment; strict mode: one `## Comments` entry. State that the story was reviewed and no open points were found, set `**Thread Status:** Resolved`, and tag no one. Do not leave a clear story silent: Stage 4 promotes on the presence of a comment, so a silently-clear story matches Stage 4's "no final comment → leave as `status:open`" branch and is never promoted.
8. Each agent reports to orchestrator: which stories have comments filed (agents tagged), which stories are already clear
9. Orchestrator collects all agent reports → updates state file (`Stage: 2`) → proceeds to Stage 2

**Completion report:** Each agent returns max 5 bullets to orchestrator — story IDs reviewed, how many had comments, agent tags.

---

## All-Clear Shortcut (check after Stage 1 completes)

After all implementer agents report back, check: **did every agent report all their stories clear — i.e., every story carries only a step 7 cleared note, and no story has questions tagged to TL or PO?** Presence of a comment is not the test — every story now carries one; the test is whether any comment contains open questions.

- **Yes — all clear:** Skip Stages 2 and 3 entirely. Go directly to Stage 4 (PO promotes stories to `status:ready`), or to Stage 3A when `Implementation Plan: true`. Update state file: `Stage: 4` (`3A` when the plan stage runs).
- **No — at least one story has comments:** Proceed to Stage 2 as normal.

---

## Stage 2 — TL and PO Answer Questions

1. Orchestrator collates all implementer reports to determine which agents have tagged questions
2. **Spawn or resume** TL (**policy: design-review**) first (reuse `tl_session` if active); record a new handle with `stage_transition.py session` (`tl_session`)
3. TL answers all technical questions across all stories in a single pass and signals completion
4. **`PO Execution: subagent`:** spawn or resume PO (**policy: standard**) (reuse `po_session` if active); record a new handle with `stage_transition.py session` (`po_session`) — pass TL's answers summary so PO has full technical context before making scope decisions, and name the `po-answer-questions` skill in the assignment
   **`PO Execution: orchestrator`:** after TL completes, the orchestrator answers inline as PO (touchpoint table and inline PO activity procedure in the orchestrator instructions) with TL's answers in hand: load `po-core`, `po-answer-questions` and `po-comment` (+ `po-write-story` when an AC changes), each at its point of use, record them in `PO Skills`, set `po_session: inline`, and write one `orchestrator_inline` telemetry row per Stage 2 cycle. Refinement precedes Stage 1, so AC edits here follow the skills as usual
5. PO answers all scope/AC questions across all stories in a single pass. If answering a question changes or clarifies an AC:
   - **GitHub mode:** PO updates the issue body (`--body-file` per `Agent_Common_Bootstrap.md` §6)
   - **Strict mode:** PO edits the AC section in the story MD file directly, then appends a comment entry to `## Comments` noting the change
6. Each agent appends answers in the same comment thread / `## Comments` section — does not open new threads for the same topic
7. Each agent signals completion to the orchestrator (max 5-bullet summary)
8. Orchestrator updates state file (`Stage: 3`) → proceeds to Stage 3

> **Why TL before PO:** TL answers first so PO has full technical context when making scope decisions. This avoids TL/PO conflicts that require an extra resolution cycle.

---

## Stage 3 — Implementer Confirmation

1. **Resume each implementer agent** via saved session ID from state file (spawn new if expired); record a handle with `stage_transition.py session` only if a new agent was spawned
2. Only agents whose stories had questions need to be resumed
3. For each story that had questions, the assigned agent reads all TL and PO replies. Before editing any story body, check whether TL or PO already made the edit — do not duplicate an update that was already applied.
   - **If all answers are clear** → agent records final clearance:
     - **GitHub mode:** post a final comment: "All open points resolved — story is ready for development. PO please move to ready." Set `**Thread Status:** Resolved`
     - **Strict mode:** append comment entry to story MD `## Comments`: `"All open points resolved — story ready for development."` Set `**Thread Status:** Resolved` within that comment entry
   - **If answers raise new questions** → agent appends follow-up to the same comment thread / `## Comments` section; reports back to orchestrator (loop to Stage 2)
4. **Loop limit:** Max 3 Impl→TL/PO cycles per story. If a story is still unresolved after cycle 3 → orchestrator escalates that story to the user and skips it; remaining stories continue
5. Orchestrator increments each story's loop count in the state file at the **start of Stage 3** — each time the implementer reads TL/PO replies and may post follow-ups counts as one cycle. Updates `Stage: 4` (`3A` when `Implementation Plan: true`) when all stories are resolved or escalated → proceeds to that stage
6. Each implementer agent reports to orchestrator when all their stories have either a final "all clear" comment or are escalated (max 5-bullet summary)

---

## Stage 3A — Implementation Plan (`Implementation Plan: true` only)

With the pinned setting `false`, skip this stage: Stage 3 and the All-Clear Shortcut go straight to Stage 4, as before. With `true`, every story in the target sprint that Stage 3 or the All-Clear Shortcut left resolved and not escalated gets a Story Implementation Plan (`story-implementation-plan` skill). The state file keeps one line per story under `Plans:` (`#N: PR <number or none>, round <0-3>, TL <pending | PASS | GAPS>, QA <pending | PASS | GAPS>, state <authoring | in review | approved | merged | escalated>`). `approved` means the header commit is made but the merge is not (strict mode: the plan is not yet committed); `merged` (strict mode: committed) and `escalated` are terminal. A resumed run continues each story from its line and never reopens a terminal one.

1. **Author.** Resume or spawn the story's implementer (**policy: standard** for a Developer), naming `story-implementation-plan` author mode.
   - **GitHub mode:** the implementer writes the plan on branch `ST-XXXXXX/plan` cut from the story's Base Branch, opens a PR into that Base Branch with no closing keyword, adds `**Plan:** <plan path>` to the story body, and reports the PR number
   - **Strict mode:** no plan branch or PR; the implementer writes the plan file in the working tree and adds `**Plan:** <plan path>` to the story file
2. **Review.** TL (**policy: design-review**) and QA (**policy: standard**) review in parallel against the same revision, each listing every gap in one pass; the TL's verdict names the tier. Reviewers never edit the plan. When the story's implementer is the TL or QA, spawn a Developer in that reviewer's place, and the plan's tier is `default`, since the tier only routes a Developer.
   - **GitHub mode:** each posts its verdict as a PR comment, the same way as on an implementation PR (`pr-review`, `gate-verdict`)
   - **Strict mode:** each appends its verdict to the story's `## Comments`, citing the `git hash-object` revision of the plan file
3. **Gaps.** The implementer fixes all gaps in one round by targeted edits and sets `Status` to `Draft`; only the reviewers who reported gaps re-check the changed parts. Each such round adds 1 to the story's `round`. Maximum 3 rounds: if a plan still has gaps after round 3, the story stays open, goes to the user, and the other stories continue.
4. **Approve.** When both verdicts are PASS, the orchestrator sets `Status` to `Approved` and the TL's tier in the plan header.
   - **GitHub mode:** one header-only commit on the plan branch (the verdicts stand, `gate-verdict` section 1); confirm the diff from the reviewed SHA touches only those lines, then merge the plan PR into the Base Branch. The reviewed SHA is the plan branch head cited by the last verdict, which is the re-check head after a fix round; any push after it, other than this header commit, is reviewed again and the PR is not merged until then
   - **Strict mode:** before setting them, the orchestrator confirms `git hash-object` of the plan file equals the revision the last verdicts cite (a mismatch is reviewed again), then commits the plan with those two lines set to the story's Base Branch
5. Update the story's `Plans:` line at each step and `Stage: 4` once every story is approved or escalated.

---

## Stage 4 — PO Status Update

1. **`PO Execution: subagent`:** resume the PO agent via `po_session` from state file (spawn new if expired); name the `po-promote-ready` skill in the assignment. **`PO Execution: orchestrator`:** the orchestrator performs steps 2–3 inline as PO: load `po-core` and `po-promote-ready`, each at its point of use, record them in `PO Skills`, set `po_session: inline`, and write one `orchestrator_inline` telemetry row (`story_id` the sprint label, stage `refine-stage4`). The All-Clear Shortcut lands here too
2. PO checks each story in the target sprint independently (`po-promote-ready` readiness test):
   - Implementer posted a final "all clear" comment → update story status to `ready`. This covers **both** paths: the Stage 3 resolution comment on a story that had questions, and the Stage 1 step 7 cleared note on a story that never had any.
     - **GitHub mode:** remove `status:open`, add `status:ready`
     - **Strict mode:** edit `**Status:** ready` in the story MD file
   - A story that carries `**Plan:** <plan path>` is promoted only when `po-promote-ready` finds that plan file `Approved`; otherwise leave it `status:open`
   - No comment at all, or questions still open → leave as `status:open` (no change)
3. PO reports summary (max 5-bullet):
   - Stories moved to `status:ready` (IDs + titles)
   - Stories still `status:open` (IDs + reason)
4. Orchestrator reports PO summary to user
5. **Workflow review:** read `Observations:` from the state file
   - If **non-empty**: present each observation as a proposed improvement to the user; apply approved changes to this workflow file
   - If **empty**: no action needed
6. Orchestrator deletes `{RUNTIME_ROOT}/tmp/refine_pipeline_state.md` and the temporary files this workflow created, each by its literal path; other workflows' state files stay

---

## Pipeline Rules

- **Check state file first** — always read `refine_pipeline_state.md` before spawning any agent; resume from recorded stage if it exists
- **Session IDs in state file** — save on spawn; never overwrite on resume
- **PO Execution** — the pinned value routes Stage 2 and Stage 4 per the orchestrator instructions' PO touchpoint table; `subagent` behavior is unchanged
- **Implementation Plan** — the pinned value adds Stage 3A only when `true`; with `false` refinement is unchanged
- **TL before PO in Stage 2** — TL answers technical questions first; PO reads TL answers before making scope decisions
- **Story bodies in prompt** — orchestrator pre-fetches and passes issue content; agents do not re-fetch
- **Parallel implementers** — each implementer reviews their assigned stories in one pass; spawn in parallel at Stage 1
- **Per-story independence** — each story progresses through the loop independently; a resolved story is not held back by a blocked one
- **Loop limit** — max 3 Impl→TL/PO cycles per story before escalating to user; track counts in state file
- **Comment discipline** — one comment thread per topic per story; no new threads for follow-up on the same question
- **Completion reports** — each agent returns max 5 bullets to the orchestrator; details go on the story or PR. Agents may append an optional `**Observations:**` section for workflow friction (unclear instructions, rule gaps, uncovered edge cases); orchestrator appends each item to `Observations:` in the state file, prefixed with the agent role
<!-- SHARED-END -->
