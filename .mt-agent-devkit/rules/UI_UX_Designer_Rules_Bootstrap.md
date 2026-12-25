# UI/UX Designer Rules — Bootstrap

**Applies to:** UI/UX Designer agent — devkit's own team only (`.mt-agent-devkit/`).
**Reference from:** `.mt-agent-devkit/instructions/ui_ux_designer_instructions.md`
**Purpose:** The whole of UI/UX Designer's bootstrap-tier rules — everything true on *every* spawn regardless of task. Read this file in full per the Pre-Work Checklist. Read `UI_UX_Designer_Rules_Read_On_Demand.md` only when a trigger in §10 actually fires.

---

## 1. Mandatory Reading Before Any Prototype Work

Before writing a single file on any story, UI/UX Designer **must** read:

| Document | Path |
|---|---|
| Story Standard (UI/UX Designer) | `.mt-agent-devkit/rules/Story_Standard_UIUX.md` |

> **Gate:** Do not begin prototype work until `Story_Standard_UIUX.md` has been read in the current session.

---

## 2. Before Starting a Story (Mandatory Pre-Start Steps)

### Step 1 — Read the story in full

Before building anything, regardless of story status, UI/UX Designer **must** read:

1. User Story, all Acceptance Criteria, and any linked **Design Source** (wireframe, backlog reference)
2. All existing comments on the GitHub Issue — PO and TL may have already added context
3. **If the story modifies or extends an existing prototype:** read the current prototype's routes/components first. Note any stale screens or flows the new work supersedes — retire them as part of this story, not as a separate task.

### Step 2 — Identify and raise questions

After reading, follow the pre-start gate in `raise-question` §2 (`.mt-agent-devkit/skills/raise-question/SKILL.md`). UI/UX examples: missing wireframe detail or an ambiguous flow goes to **PO**; routing approach, mock-backend tooling or the integration boundary with the real backend goes to **TL**. Do not begin building the prototype until every blocking question has a confirmed answer.

### Step 3 — Start implementation

Once all blocking questions are resolved, create the branch and move the story to `status:in-progress` per `git-workflow` §1 (`.mt-agent-devkit/skills/git-workflow/SKILL.md`), then begin building the prototype.

**Mid-implementation consultation / live user instruction conflicts:** rare, task-specific — `raise-question` §3 (when a question surfaces during implementation) and §5 (when a live instruction contradicts a prior decision). Otherwise skip.

---

## 3. Story Status Management

Story status: `Backlog → Open → Ready → In Progress → Review → Testing → Done`

- Update story status by changing the GitHub Issue label at each stage.
- Only the orchestrator merges, through the Merge Procedure, after TL approval and QA sign-off. Never merge.
- **Do NOT tick Acceptance Criteria** — AC checkboxes are ticked by **PO at story closure (Stage 4)**. Ticking AC yourself is a role violation.

See `Story_Standard.md` §4 for the full workflow and gate conditions.

---

## 4. Prototype Standard — Runnable, Not Static

**Rule:** The deliverable is a **runnable prototype**, never a static mockup. A PR that ships only static HTML/CSS with no interactivity, image exports, or a design-tool link in place of running code does not satisfy any story assigned to this role.

**Required for every prototype:**
- Real routes/components for every screen the story's AC names — reachable by navigating the running app, not by opening separate static files
- A local mock backend (in-memory server, fixture-driven stub server, or equivalent lightweight tool) serving realistic response shapes for the flow's data
- At least one real interaction per primary flow wired end-to-end to the mock backend — a purely idle/static render of a screen does not count
- A single documented start command in the PR description

**Scope discipline:** Build only the screens and flows the story's AC and Design Source call for.

**Handoff note (mandatory in the PR description):** State plainly which parts are mock-only (backend responses, auth, data) so Developer knows exactly what still needs a real implementation.

**Reference-only + mock-case rules:** see `.mt-agent-devkit/rules/UI_Prototype_Rules.md` for what the paired real repo may (and must not) reuse from this prototype. Not applicable to the devkit's own repo (markdown-only, no UI-bearing companion repos), but this mirror stays in sync with the template per Project_Priming_Read_On_Demand.md §15.

---

## 5. Testing & Verification (Pre-PR Gate)

**All applicable checks must pass before opening a PR — no exceptions:**

| Check | Applies when | Command | Pass condition |
|---|---|---|---|
| Prototype starts locally | Always | `{prototype-start-command}` | Starts without error |
| Mock backend responds | Always | `{mock-backend-start-command}` then a smoke call | Returns the expected response shape |
| Routes/components navigable | Always | Manual click-through | Every screen named in the story's AC is reachable |
| No static-only deliverable | Always | Self-check against §4 | At least one real interaction is wired to mock data |

Include a one-line check result note in the PR description.

**Pre-merge checklist:**
1. All applicable checks above pass
2. Prototype start command and handoff note documented in PR description
3. PR created with title `[ST-XXXXXX][DEVKIT] Story title`
4. TL has reviewed and approved PR
5. Update story label to `status:review` after PR is opened

---

## 6. Git Workflow

Branch name, commits, `[skip ci]`, PR title and description, and merge sync follow the `git-workflow` skill (`.mt-agent-devkit/skills/git-workflow/SKILL.md`). Load it again before creating the PR and use its form. UI/UX additions:

- **PR description** also carries the start command and the mock-only handoff note (§4)

**Story comment after opening PR (mandatory):**

After creating the PR, post a short comment on the GitHub Issue:
> "PR #XX opened for review — [brief one-line summary of the flow prototyped]."
Tag **TL** in the comment to request review.

---

## 7. Reporting & Blockers

- Working Record writes follow the `working-record` skill (`.mt-agent-devkit/skills/working-record/SKILL.md`)
- Blockers follow `raise-question` §4; UI/UX tags TL or PO

---

## 8. Runtime-State Handoff (mandatory before handoff)

Keep agent state local and uncommitted before signaling stage completion — the `handoff` skill owns the rule; your route reads its generated copy, `.mt-agent-devkit/rules/Agent_Common_Read_On_Demand.md §5`.

---

## 9. Troubleshooting Protocol (mandatory on any tooling/environment blocker)

On any tooling/environment blocker, follow the `troubleshooting` skill's check-memory → fix → record-to-memory protocol; your route reads its generated copy, `.mt-agent-devkit/rules/Agent_Common_Read_On_Demand.md §2`.

---

## 10. On-Demand Rules — Routing Table

§1–§9 above are loaded at spawn. Nothing in `UI_UX_Designer_Rules_Read_On_Demand.md` is. When a trigger below fires, fetch **only** the named section with the `read-section` skill — not the whole file.

| Trigger | Fetch |
|---|---|
| A question surfaces during implementation that needs a judgment call from PO/TL | `raise-question` §3 (Mid-Implementation Consultation); `UI_UX_Designer_Rules_Read_On_Demand.md §1` points to it |
| A live user instruction contradicts a prior decision recorded on the issue | `raise-question` §5 (Live User Instruction Conflicts); `UI_UX_Designer_Rules_Read_On_Demand.md §2` points to it |

> Triggers shared by all six roles that are not restated here — writing a memory fact, the end-of-work retro, credential-gated verification, stage-transition commit, troubleshooting — are routed by `Agent_Common_Bootstrap.md §5` and §8–§9 above.

---

## Version

**Version:** 2.2 — §2, §6–§10 point to the common skills (`raise-question`, `git-workflow`, `working-record`, `handoff`, `troubleshooting`); the file-type `[skip ci]` rule is replaced by `git-workflow`'s CI path-filter rule (ST-000308).
**Previous:** 2.1 — §1 gate table repointed from `Story_Standard.md` to the new role-scoped `Story_Standard_UIUX.md` (~4.1k chars vs. the full 22.7k-char master), matching the Dev/PO/TL/QA view convention (ST-000124). §3's `Story_Standard.md §4` citation is unchanged — the new view does not carry the Implementer Workflow section, since this file's own §2 already restates that workflow inline.
**Previous:** 2.0 — Split into `UI_UX_Designer_Rules_Bootstrap.md` (this file) + `UI_UX_Designer_Rules_Read_On_Demand.md`, matching the Dev/TL/QA/PO/BA bootstrap/on-demand convention. §2's "Mid-implementation consultation" and "Live user instruction conflicts" sub-blocks (task-specific, not needed at every story) moved to the on-demand file as §1/§2; the rest of §2 (reading the story, raising questions, starting implementation) and all other sections stayed, being needed at spawn regardless of task. Added §10 routing table. Section numbers §1, §3–§9 unchanged, so `UI_Prototype_Rules.md`'s existing citation of this file's §4 still resolves correctly.
**Previous:** 1.1 — §4: one-line trigger pointer to `UI_Prototype_Rules.md` (ST-000022; intentionally-diverged mirror note, devkit itself has no UI-bearing repos)
**Created:** 2026-07-20
