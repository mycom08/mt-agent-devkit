<!-- Included by: templates/github/workflows/Start_Story_Workflow_template.md, templates/strict/workflows/Start_Story_Workflow_template.md -->

<!-- SHARED-START -->
# Start Story Workflow

Triggered by: `"start story ST-XXXXXX"` or `"/story ST-XXXXXX"` in {{ROOT_FILE}}

Every worker spawn or resume uses the validated manifest dispatch in Shared Pipeline Stages and `.mt-agent-devkit/contracts/Read_Manifest.md`; routing comes only from the canonical registry, including specialist handoffs and safe resumes.

The orchestrator runs the [Shared Pipeline Stages](Shared_Pipeline_Stages.md) for the specified story only. **Pipeline stops after Stage 4 — PO does NOT promote the next story.**

---

## Stage Entry Check (run before anything else)

**Analysis open topics (check first):** a story body (strict mode: story file) with an `**Analysis Open Topic:** <feature-slug> :: <document ID>` line is never started. Change nothing and tell the user to run `analyze requirements <feature-slug>` with the answer.

**If `Mode: github`** — read the story's current GitHub label and route:

| Story label | Entry point |
|---|---|
| `status:backlog` or `status:open` | Stop — story is not refined yet; notify user (`plan next sprint`, then `refine sprint`) |
| `status:ready` | Story Base Preflight, Bug Reproduction Pre-Flight, then Stage 0 — Implementer Routing |
| `status:in-progress` | Resume the recorded story and stage from the pipeline state file; use the existing story branch and session. Do not rerun new-story `inspect` or `create`. If the state file is missing or names another story, stop for state recovery before any write. |
| `status:review` | Stage 2 — Review |
| `status:testing` | Stage 3 — QA Validation |
| `status:blocked` | Stop — story is blocked on external input; notify user to run `resume story ST-XXXXXX` once the required information has been provided |
| `status:done` | Stop — story is already closed; notify user |

**If `Mode: strict`** — read `**Status:**` field from `{{AGENT_DIR_PREFIX}}/agents/docs/stories/ST-XXXXXX.md` and route using the same table above (status values are identical — see `Strict_Mode_Story_Guide.md` §Status Values).

> If the status is missing or unrecognised, stop and notify the user before proceeding.
> Bug Reproduction Pre-Flight runs only for a new `status:ready` entry (see `Shared_Pipeline_Stages.md`). A resumed `status:in-progress` story continues from its recorded stage without repeating preflight or branch creation. If pre-flight determines **not reproduced**, report the result to the user and stop — do not proceed to Stage 0.

---

## Pipeline Rules

- Targets only the story specified in the trigger command
- Loop limit: max 3 Impl→Reviewer or Impl→QA cycles before escalating to the user
- **Session reuse** — always resume an existing session before spawning
- **Bug Reproduction Pre-Flight not-reproduced outcome** — report to the user and stop; do not proceed to Stage 0 (see `Shared_Pipeline_Stages.md`)
- **Pipeline stops after Stage 4 completes for the targeted story**
- **Stage 5 (Retrospective)** — after Stage 4's observation check completes, check the Stage 5 heading in `Shared_Pipeline_Stages.md`: if `[BETA: enabled]`, run Stage 5; if `[BETA: disabled]`, skip and go directly to Retro Review.
- **Retro Review** — after Stage 5 (or immediately after Stage 4 if Stage 5 is disabled):
  1. Run the bound completion helper check under `Agent_Common_Bootstrap.md §7` for all expected identities. Unknown/missing/required-incomplete results block. Evaluated-clean results skip retro reads/summary entries; otherwise read only returned source paths. Explicit legacy-started runs preserve/review their existing history.
  2. Collect all signal-tagged items (`[context]`, `[instruction]`, `[workflow]`, `[failure]`) from every section
  3. Present collected items to the user as proposed improvements; for each approved item, apply the change targeting the right artifact (same routing as the Batch Retro Review in Sprint_Workflow.md)
  4. Read `Sprint` from the state file; append a story section to `{{AGENT_DIR_PREFIX}}/agents/retros/sprint_N_summary.md` (see Sprint_Workflow.md for format; create the file if it does not exist)
  5. Preserve the source retro and completion evidence; record reviewed sources so resumed reviews do not duplicate summary findings.
  6. Delete the state file, after `stage_transition.py check --gate final` is clear for this story

> The pipeline state file format and write rules are defined in [Sprint_Workflow.md](Sprint_Workflow.md) — the same file is shared between Sprint and Start Story workflows.
<!-- SHARED-END -->
