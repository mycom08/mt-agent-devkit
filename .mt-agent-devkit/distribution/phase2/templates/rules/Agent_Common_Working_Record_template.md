# Agent Common Working Record

## 1. Trigger and Snapshot

Interruption, blocking, multi-session continuation or clearing a recorded blocker, watch-out or in-progress entry activates this capability. Read/write only own bound record after guidance; initialize missing own record locally. Clean single-session work is exempt. Sync authoritative tracker status before reporting.

<!-- BEGIN GENERATED working-record part format: edit .mt-agent-devkit/distribution/phase2/templates/skills/working-record/SKILL_template.md, then regenerate -->
   **When to write:** only when work is interrupted, blocked or continues in another session, or to clear a recorded blocker, watch-out or in-progress entry. A clean finished session writes nothing. A write uses rewrite-in-place snapshot semantics — the record holds only the current-state snapshot, not an append-only log; nothing outside the owning agent ever reads it, so nothing is lost by replacing rather than appending. A write overwrites Completed / In Progress / Impediments with the current state (never appended alongside a prior session's). Access control: read and update only your own record, never another agent's. Exception: the orchestrator acting as PO under `po_execution: orchestrator` owns the PO record and memory for that activity.

   **Missing file:** when a required read or write finds your own record absent (a manifest entry marked `absent: true` included), create it and its folder with `# <Role> Working Record` and the snapshot format below, never skip it; then rebuild any manifest from the same request. Creating the empty record is initialization, not a session update.

   **Retention:** keep only the 3 most recent story entries (unit is story entries, not calendar days) — delete older entries before writing the new one. Enforced cap: the **`**Working record cap:**`** value in this project's entrypoint (`CLAUDE.md` or `AGENTS.md`) (default **4,000** characters if the field is absent), measured with `wc -c`, not a line count; `≤ 60 lines` is non-enforced structural guidance only. Gitignored — never commit.

   **Snapshot entry format**, one per story: **Story:** ST-XXXXXX · **Completed:** what was done, with file paths/PR numbers · **In Progress:** current work and next priorities · **Impediments:** blockers/questions/dependencies (none if clear). Bullets, not paragraphs — 3–6 one-line bullets under Completed (story ID + outcome + PR/commit ref), one bullet per open hand-off under In Progress. Evidence by pointer — link to the retro/PR/issue/memory fact, never re-narrate the session; key decisions only, no session trivia.

   **Blockers & Watch-outs** (own section, ≤ 5 lines): sprint-scoped conditions too transient for memory and too cross-story for a per-story retro (e.g. "a shared fixture is flaky — expect a retry" for the rest of the sprint). Unlike the snapshot above, this section carries forward across rewrites — not replaced — until resolved or the sprint ends.

   **Inclusion test:** would the next agent take a different action if this line were missing? If no, cut it.
<!-- END GENERATED working-record part format -->
