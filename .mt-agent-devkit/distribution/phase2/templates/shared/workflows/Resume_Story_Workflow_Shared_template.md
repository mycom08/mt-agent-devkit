<!-- Included by: templates/github/workflows/Resume_Story_Workflow_template.md, templates/strict/workflows/Resume_Story_Workflow_template.md -->

<!-- SHARED-START -->
# Resume Blocked Story Workflow

Triggered by: `"resume story ST-XXXXXX"` or `"/resume-story ST-XXXXXX"` in {{ROOT_FILE}}

Every worker spawn or resume uses the validated manifest dispatch in Shared Pipeline Stages and `.mt-agent-devkit/contracts/Read_Manifest.md`; routing comes only from the canonical registry, including specialist handoffs and safe resumes.

Use this when a story has `status:blocked` and the required external information has been provided.

---

**Analysis open topics (check first):** a story body (strict mode: story file) with an `**Analysis Open Topic:** <feature-slug> :: <document ID>` line is not resumed here. Change nothing and tell the user to run `analyze requirements <feature-slug>` with the answer.

Before resuming, run `stage_transition.py check --gate resume` when a pipeline state file exists (`Shared_Pipeline_Stages.md` → Stage transition command). A stage that runs again gets a new stage name.

**Scope-change escalation (`PO Execution: orchestrator`):** when the blocked request is a Scope-Change Escalation from `Shared_Pipeline_Stages.md`, the user's recorded decision is the scope decision. Apply exactly that decision (a split follows `Story_Standard.md §14`; an AC body edit is the user's, not the orchestrator's), restore the status the story held before the block, and resume the recorded stage from the pipeline state file instead of restarting at Stage 0. A missing decision keeps the story blocked; the orchestrator never fills the gap itself.

**If `Mode: github`:**
1. Fetch the story issue and read all comments — locate the blocked request comment and any replies
2. Validate that all items in the **Still Need From You** table have been answered
3. **If info is complete:**
   - Apply the provided values to any files with placeholders (docs, config, etc.)
   - Change label from `status:blocked` to `status:ready`
   - Proceed with [Shared Pipeline Stages](Shared_Pipeline_Stages.md) from Stage 0
4. **If info is still incomplete:**
   - Post an updated comment listing only the remaining missing items (using `{{AGENT_DIR_PREFIX}}/agents/rules/Blocked_Request.md`)
   - Notify the user what is still needed before the story can proceed

**If `Mode: strict`:**
1. Read `{{AGENT_DIR_PREFIX}}/agents/docs/stories/ST-XXXXXX.md` — locate the blocked request entry in the `## Comments` section and any subsequent replies
2. Validate that all items in the **Still Need From You** table in that comment entry have been answered (check for user replies appended after the blocked entry)
3. **If info is complete:**
   - Apply the provided values to any files with placeholders (docs, config, etc.)
   - Edit `**Status:** ready` in the story MD file
   - Also check `{{AGENT_DIR_PREFIX}}/agents/tmp/blocked_ST-XXXXXX.md` — if it exists, delete it
   - Proceed with [Shared Pipeline Stages](Shared_Pipeline_Stages.md) from Stage 0
4. **If info is still incomplete:**
   - Append an updated comment entry to the story MD `## Comments` section listing only the remaining missing items (using `{{AGENT_DIR_PREFIX}}/agents/rules/Blocked_Request.md` as the template)
   - Notify the user what is still needed before the story can proceed
<!-- SHARED-END -->
