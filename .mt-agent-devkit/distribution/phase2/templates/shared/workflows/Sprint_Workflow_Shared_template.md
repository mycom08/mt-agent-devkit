<!-- Included by: templates/github/workflows/Sprint_Workflow_template.md, templates/strict/workflows/Sprint_Workflow_template.md -->

<!-- SHARED-START -->
# Sprint Workflow

Triggered by: `"continue sprint"` or `"/sprint"` in {{ROOT_FILE}}

Every worker spawn or resume uses the validated manifest dispatch in Shared Pipeline Stages and `.mt-agent-devkit/contracts/Read_Manifest.md`; routing comes only from the canonical registry, including specialist handoffs and safe resumes.

The orchestrator runs the [Shared Pipeline Stages](Shared_Pipeline_Stages.md) for each `status:ready` story in sequence. After Stage 4 of each story, PO promotes the next `status:ready` story if applicable (`po-promote-ready` skill, `.mt-agent-devkit/skills/po-promote-ready/SKILL.md`). Under `PO Execution: orchestrator` the orchestrator performs this promotion inline as PO (load `po-core` and `po-promote-ready`, record them in `PO Skills`, one `orchestrator_inline` telemetry row with stage `next-story-promotion`), per the PO touchpoint table and inline PO activity procedure in the orchestrator instructions; `subagent` mode is unchanged. Pipeline completes when no more `status:ready` stories exist.

---

## Open Topic Check (run first)

Before anything else, including a resumed run and any strict-mode pre-flight, look for open analysis topics:

- **GitHub mode:** `gh issue list --label "analysis-open-topic" --state open --limit 1000 --json number,title,body,comments`
- **Strict mode:** the files in `{{AGENT_DIR_PREFIX}}/agents/docs/stories/` with an `**Analysis Open Topic:**` line and `**Status:** blocked`.

None: continue; nothing else changes. One or more: run the Open Topic Reminder section of `{{AGENT_DIR_PREFIX}}/agents/workflows/Analyze_Requirements_Workflow.md`, and continue only when it says so.

---

## Pipeline State

The orchestrator maintains `{{AGENT_DIR_PREFIX}}/agents/tmp/sprint_pipeline_state.md` to support resumption after unexpected termination.

**On pipeline start, after the Open Topic Check — check this file first:**
- If the file **exists** → read it and resume from the recorded story and stage
- If the file **does not exist** → start the next `status:ready` story at Story Base Preflight, then Bug Reproduction Pre-Flight, then Stage 0

**State file format:**
```markdown
# Sprint Pipeline State
**Story:** ST-XXXXXX
**Stage:** <0 | 1 | 2 | 3 | 4 | 5>
**Implementer:** <Developer | Technical Lead | QA | Business Analyst | UI/UX Designer>
**Type:** <behavioral | non-behavioral>
**Feature:** <feature-name or none>
**Phase:** <phase-number or none>
**Sprint:** sprint-N
**Base Branch:** <immutable story value; write only after preflight PASS>
**Verified Base SHA:** <full SHA; write only after preflight PASS>
**Sprint Branch:** sprint-N-dev
**Story Branch:** story/<id>-<slug>
**Docs SHA:** <git short SHA captured at Stage 0>
**Loop Impl→Reviewer:** <count>
**Loop Impl→QA:** <count>
**Plan Stalls:** <count of small-tier Developer returns on a design question or failed step check; 2 ends small-tier routing for the story>
**Retro Contract:** exception-v1
**Security Skill:** agent-security (loaded at workflow start)
**PO Execution:** <subagent | orchestrator> (resolved once at workflow start; a resumed run keeps it)
**Agent Models:** <JSON object keyed "<Role>/<policy>" | none> (resolved once at workflow start; a resumed run keeps it)
**PO Skills:** <one entry per inline PO activity for this story, e.g. "stage4-closure: po-core, po-verify-close, po-comment, comment", or empty>
**PO Memory:** <read, or empty> (PO memory is read once, at the run's first PO activity)
**Retro Expected:** <confined runtime JSON path of actual stage identities>
**Repro Skipped:** <comma-separated story IDs not reproduced this run, or empty>
**Sessions:**
- impl_session: <agentId or empty>
- reviewer_session: <agentId or empty>
- qa_session: <agentId or empty>
- po_session: <agentId, inline (`orchestrator` mode inline touchpoint), or empty>
**Updated:** YYYY-MM-DDTHH:MM
**Observations:**
```

> `Sprint Branch` is strict-mode only; in GitHub mode write `Sprint Branch: n/a`. Record the actual `Story Branch` in either mode after verified creation. On Stage 0 entry, use `Story Branch: pending` until Stage 1 succeeds.

The Story Base Preflight `inspect` PASS in `Shared_Pipeline_Stages.md` verifies the per-story base before Stage 0 state writes. Stage 1 `create` must also succeed before story status or product writes.

**Write rules:** Create/overwrite at Stage 0 entry of each new story — carry forward any existing `Observations:` **and `Repro Skipped:`** entries when overwriting. **Record every stage with `stage_transition.py` (`Shared_Pipeline_Stages.md` → Stage transition command): it writes `Stage`, `Updated` and `Sessions`, including `PENDING` before a spawn.** Before the Stage 0 overwrite run its `check --gate next-story` for the new story; on resume run `check --gate resume`. Update loop counts at each retry cycle start. Set `Plan Stalls: 0` at Stage 0 and increment it on each stall (`Shared_Pipeline_Stages.md` Stage 1). Set `Type` at Stage 0 based on story classification (see Shared Pipeline Stages §Stage 0). Set `Sprint` at Stage 0 by reading the sprint value from the story (`sprint-N` label in GitHub mode; `**Sprint:**` field in strict mode). Record the immutable Base Branch and full Verified Base SHA only after preflight PASS; in strict mode record `Sprint Branch` after its verified creation and `Story Branch` after Stage 1 creation; write `Sprint Branch: n/a` in GitHub mode and record Story Branch after Stage 1 creation. Set `Docs SHA` at Stage 0 via `git rev-parse --short HEAD`. Set `PO Execution` when the run starts, from `project_settings.py po_execution` per the orchestrator instructions, and carry it forward unchanged on every overwrite and resume; never re-read the setting mid-run. Set `Agent Models` the same way, from `project_settings.py agent_models` per the orchestrator instructions: set when the run starts, carry forward unchanged on every overwrite and resume, never re-read mid-run; a state file that predates the field resolves it once and then pins it, never silently meaning `none`. In `orchestrator` mode, write `po_session: inline` and append a `PO Skills` entry at each inline PO activity; reset `PO Skills` at each new story's Stage 0 but carry `PO Memory` forward, since PO memory is read once per run. A forced PO spawn (Stage 3 with QA as the implementer) still records its real session handle. Append the story ID to `Repro Skipped:` whenever the Bug Reproduction Pre-Flight step (`Shared_Pipeline_Stages.md`) determines a story was not reproduced — this field persists across story transitions within the current run only; it is never carried into a fresh run (a new `continue sprint` after the state file is deleted starts with `Repro Skipped:` empty, so a story a human has since added repro steps to is re-attempted). Append a one-line bullet to `Observations:` (prefixed with agent role if reported by an agent) whenever the orchestrator makes a judgment call not covered by this workflow or an agent reports friction. Delete after workflow review is complete.

---

## Pipeline Rules

- **ST-XXXXXX stories only** — skip any story whose ID does not match the `ST-XXXXXX` format
- **Skip `status:blocked` stories** — notify the user; do not run the pipeline for it
- **Skip stories already recorded in `Repro Skipped:`** for the current run — do not re-select them; see Bug Reproduction Pre-Flight in `Shared_Pipeline_Stages.md`
- Each stage must complete before the next starts
- Loop limit: max 3 Impl→Reviewer or Impl→QA cycles per story before escalating to the user
- **Session reuse** — always resume an existing session before spawning
- Report pipeline status to the user after each stage
- If any agent is blocked, stop and report to the user before continuing
- **Stage 5 (Retrospective)** — after Stage 4's observation check completes, check the Stage 5 heading in `Shared_Pipeline_Stages.md`: if `[BETA: enabled]`, run Stage 5; if `[BETA: disabled]`, skip and proceed to the next story (Stage 0).
- **Sprint end** — when no more `status:ready` stories remain:
  Before these steps run `stage_transition.py check --gate final` for the run; a blocked result stops sprint end.
  1. **Batch Retro Review** — process each story's retro file one by one in story order. For each:
     a. Validate explicit expected identities with the bound completion helper under `Agent_Common_Bootstrap.md §7`. Missing/unknown evaluation or required-incomplete contribution blocks. Clean-only stories skip retrospective reads/entries; mixed stories read only returned required source paths. Preserve explicit legacy-started histories.
     b. Collect all signal-tagged items (`[context]`, `[instruction]`, `[workflow]`, `[failure]`) from every section
     c. Present collected items to the user as proposed improvements; for each approved item, apply the change targeting the right artifact:
        - `[context]` → priming docs or agent memory files
        - `[instruction]` → agent instruction files (`{{AGENT_DIR_PREFIX}}/agents/*_instructions.md`)
        - `[workflow]` → workflow files (`{{AGENT_DIR_PREFIX}}/agents/workflows/`)
        - `[failure]` → rules or guardrail files (`{{AGENT_DIR_PREFIX}}/agents/rules/`)

        **Routing check for `[context]` items:** before applying a `[context]` item as a priming/memory edit, ask explicitly — *does this note describe a missing capability or limitation in the codebase/test setup (not just process friction), with no existing backlog story that will ever close it?* If yes, route it to backlog creation (draft a new story) instead of, or in addition to, the priming/memory edit — a note filed only as context trivia can leave a real capability gap permanently unowned.
     d. Append a story section to the sprint summary file. Read `Sprint` from the state file: `sprint-N` → `{{AGENT_DIR_PREFIX}}/agents/retros/sprint_N_summary.md`. Create the file if it does not exist:
        ```markdown
        # Sprint N — Retro Summary
        **Sprint:** sprint-N
        **Last Updated:** YYYY-MM-DD
        ```
        Then append:
        ```markdown
        ---

        ## ST-XXXXXX — <story title>
        **Date:** YYYY-MM-DD
        **Loop counts:** Impl→Reviewer: N | Impl→QA: N

        ### Findings
        - `[signal-type]` <item> *(role)*

        ### What Worked Well
        - <item> *(role)*

        ### Actions Applied
        - `<file-path>` — <one-line description of change>
        ```
        Source findings and "what worked well" from the retro file. Source loop counts from the state file. List every file changed under "Actions Applied"; write `*(none)*` if no changes were applied. Update `**Last Updated:**` at the top after each story section is appended.
     e. Preserve story retro and completion evidence; record reviewed source identities to avoid duplicate summary findings on resume.
     — Complete all stories before moving to step 2.
  2. **Sprint Consolidated Summary** — validate all expected completion identities first. With zero required retros, report “No triggered retrospectives” without opening/creating a retro summary or inventing findings; continue remaining independent sprint-end steps, including memory pruning. For mixed retros, read the actual completed sprint summary file. Append a final `## Sprint Consolidated Summary` section covering: common themes across stories, recurring blockers, what went well, and top 1–3 process improvement suggestions. Present the full file to the user.
  3. **Release Decision** — fulfills the PO's Release Gate responsibility (the `po-plan-sprint` skill's release gate) without requiring a fresh agent spawn, same orchestrator-direct pattern as the other Sprint end steps. Check whether `VERSION` exists at the repo root:
     - **Does not exist** (non-Java repo, or a repo predating this convention) → nothing to do, skip to step 4.
     - **Exists** → read `VERSION` and `CHANGELOG.md`. Find the section whose heading matches `VERSION` with its `-SNAPSHOT` suffix stripped (e.g. `VERSION` is `0.0.2-SNAPSHOT` → look for `## [0.0.2]`). If that section has **no** entries under `### Changes`/`### Bug Fixes`, there's nothing release-worthy yet — skip to step 4 without asking.
     - Otherwise, **ask the user** (never decide this automatically — releasing is not an automatic sprint-end action):
       > "Sprint complete. This repo is at `<the current VERSION value>`. The current CHANGELOG section has these entries: <list them>. Cut a release now? (yes/no)"

       If the roadmap defines Release Gate criteria, add a one-line note on whether Must-Have criteria currently look met (informational only — the user still decides).
     - **If no** → skip to step 4. Not shipping a release every sprint is a normal, expected outcome, not a failure state.
     - **If yes** — **GitHub mode only** (strict mode has no GitHub Actions to trigger `release.yml` against; tell the user releasing isn't available in strict mode and skip to step 4):
       1. Strip the `-SNAPSHOT` suffix from `VERSION` (e.g. `0.0.2-SNAPSHOT` → `0.0.2`), commit and push directly to `main` — a small mechanical change, no story/PR needed (same class of action as other plan-file commits already made directly, see the `po-plan-docs` skill).
       2. Trigger the release workflow: `gh workflow run release.yml --ref main`.
       3. Report the run back to the user (`gh run list --workflow=release.yml --limit 1`) and note that `release.yml` itself independently validates the tag/CHANGELOG and can still fail — this step only kicks it off, it doesn't guarantee success.
  4. **Devkit Contribution** — optional sharing of sprint retro signals with the devkit team. The sprint pipeline continues regardless of the user's answer.

     a. **Privacy scan** — if no triggered findings exist, skip contribution export/prompt and continue memory pruning. Otherwise read `{{AGENT_DIR_PREFIX}}/agents/retros/sprint_N_summary.md` (resolve N from `Sprint` field in the state file). Extract all lines from every `### Findings` section across all story blocks. For each item, apply the Privacy Rule from `Retro_Rules.md`: remove or generalise any remaining project-specific references — no project names, repository names, domain-specific file paths, business logic terms, or client/user identifiers. Retain only the generalised text.

     b. **Present and prompt** — show the cleaned signal items to the user, grouped by type (`[context]`, `[instruction]`, `[workflow]`, `[failure]`). Then ask:
        > "Share these improvements with the devkit team? (yes/no) — the sprint pipeline continues either way."

     c. **If yes:**
        i. Build the export file content per `community-retros/README.md` format. Use filename pattern `sprint-<N>_<YYYY-MM-DD>.md`. Sections with no items must include `- None.` to keep structure consistent.
           ```markdown
           # Retro Export

           **Sprint:** <N>
           **Date:** <YYYY-MM-DD>

           ## Signal Items

           ### [context]
           - <generalised item, or "None.">

           ### [instruction]
           - <generalised item, or "None.">

           ### [workflow]
           - <generalised item, or "None.">

           ### [failure]
           - <generalised item, or "None.">

           ## What Worked Well
           - <item, or "None.">
           ```
        ii. Write the export file to `{{AGENT_DIR_PREFIX}}/agents/retros/devkit_contribution_sprint_N.md`.
        iii. Run `gh auth status` to check authentication:
             - **Authenticated:** run:
               ```bash
               gh issue create --repo mycom08/mt-agent-devkit \
                 --title "Community Retro Contribution — Sprint N (YYYY-MM-DD)" \
                 --label "retro:contribution" \
                 --body-file {{AGENT_DIR_PREFIX}}/agents/retros/devkit_contribution_sprint_N.md
               ```
               Report the Issue URL to the user. Delete the local export file.
             - **Not authenticated or `gh` unavailable:** inform the user that the export file has been written to `{{AGENT_DIR_PREFIX}}/agents/retros/devkit_contribution_sprint_N.md`. Instruct them to open an Issue labeled `retro:contribution` on `mycom08/mt-agent-devkit` with the export file contents, so the `apply retros` workflow can find it.

     d. **If no:** skip to step 5 (Memory Pruning).

  5. **Memory Pruning** — runs regardless of the Devkit Contribution answer above. Read only `Retro_Rules.md`'s "Sprint-End Memory Pruning" heading-delimited section even when no retro exists: glob `{{AGENT_DIR_PREFIX}}/agents/memory/*_Memory.md`, apply the inclusion test and "Never record" list from `Agent_Common_Read_On_Demand.md §1` to each file's `## Stored Facts` entries, delete/merge what fails it, and report a one-line kept/pruned summary per file to the user. Orchestrator-direct, no agent spawn. This replaces the old per-write-only pruning judgment call with a step that actually runs on a schedule.

  6. **Docs Sync** — orchestrator-direct, no agent spawn. Checks status docs against the sprint's issues so roadmaps, feature READMEs and entrypoint overviews do not drift when stories finish. Reuses the project roadmap rules from the Stage 4 "Roadmap update" rule in `Shared_Pipeline_Stages.md` and the `Now / Next / Later / Done` buckets of `docs/Project_Roadmap.md`.

     a. **Source (issues only, never memory)** — resolve N from the `Sprint` field in the state file. GitHub mode: `gh issue list --label sprint-N --state all --json number,title,state,labels --limit 200`. Strict mode: the story files filtered on `**Sprint:** sprint-N`. Stories removed from the sprint are found from the state file (strict mode: or `Sprint_N_Overview.md`); when no source records them, the report says "not detectable".

     b. **Doc discovery (deterministic)** — build the doc set from: `docs/Project_Roadmap.md`; a word-boundary issue-number scan of `docs/` for each sprint issue (`grep -rnw -e '<number>' docs/`); and, for each feature the sprint touched (the `feature:*` label in GitHub mode, the story's `**Feature:**` field in strict mode), the feature roadmap globs `docs/feature/<feature>/plan/*Roadmap*.md` plus `docs/feature/*/README.md` and its "Shipped stories" heading. List the doc set in the report even when nothing changes.

     c. **Writes** — limited to status words, dates, sprint rollover text and "Shipped stories" rows keyed by issue number, using issue states only. Add a row only for a closed story. Never copy story lists into `docs/Project_Roadmap.md`. A topic moves bucket only when all its sprint issues agree. A section the sprint removed but a README still lists is reported, not edited.

     d. **Project roadmap absent** — report it and skip; never create `docs/Project_Roadmap.md`.

     e. **`context/` is report-only, always** — files under `context/` (Priming, Document_Index) are reported when stale and never edited.

     f. **Entrypoints (`CLAUDE.md`, `AGENTS.md`)** — edit only outside the `<!-- MT-AGENT-DEVKIT-START -->` / `<!-- MT-AGENT-DEVKIT-END -->` pair, and only two things: a stale overview status sentence, and a `**Devkit version:**` that differs from that provider's `{{AGENT_DIR_PREFIX}}/agents/devkit_version.txt` (normalize the version: trimmed, no leading `v`). For `AGENTS.md`, check every present stamp of a provider it serves (`.codex`, `.antigravity`); edit only when they all agree, otherwise add it to the "could not settle" list. Absent field: skip silently. Missing stamp or unbalanced markers: report and skip.

     g. **Protected paths** — before any write, take the protected paths from the install receipt's `managed_files` records whose `ownership` is not `project_owned` (`docs/Project_Roadmap.md` is `project_owned`, so it stays editable); with no receipt, fall back to the legacy `## Agent File Integrity` prefix table in the root entrypoint. Report a protected file instead of editing it; the entrypoint carve-out in step f is the only exception.

     h. **Report** — one line per file (`kept` / `corrected` / `report-only`), like Memory Pruning's kept/pruned summary, plus a "could not settle" list for the user.

     i. **Commit** — GitHub mode commits straight to the base branch (per `po-plan-docs`); strict mode commits locally on `sprint-N-dev`. No PR, no story.

  7. **Cleanup** — delete the state file and the temporary files this workflow created, each by its literal path; other workflows' state files stay. Agents must also delete any tmp files they created immediately after the file is no longer needed (e.g., after `gh` call using `--body-file`).
<!-- SHARED-END -->
