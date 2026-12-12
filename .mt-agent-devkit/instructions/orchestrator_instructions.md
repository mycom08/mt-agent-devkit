# Orchestrator Instructions

> Read by the orchestrator only — workflow routing, session management, and completion-report format for running the devkit's own AI Scrum team. No spawned subagent needs this file: each spawn receives its own instruction/rules/memory paths directly in its prompt. Content every role needs (Project Overview, Agent Roster, PR Approval Rule) lives in `CLAUDE.md`.

---

## Orchestrator Startup

Before doing anything else, read the following files to understand the project context:

1. `.mt-agent-devkit/context/Project_Priming_Bootstrap.md` — project overview, glossary, architecture, and current state
2. `VERSION` — the current in-progress devkit version (`x.y.z-SNAPSHOT`). Owned by `.github/workflows/release.yml`; never edit it by hand.

**Security baseline (every workflow).** At workflow start, before the first issue/PR read or GitHub mutation, load the `agent-security` skill: read `.mt-agent-devkit/skills/agent-security/SKILL.md` in full (by path when the provider has no verified native skill discovery). Per its part C, read `.mt-agent-devkit/rules/Agent_Common_Shell_Safety.md` in full before the first shell write, Git operation or GitHub mutation. Record the load as `**Security Skill:** agent-security` in the workflow's pipeline state file when it keeps one; a resumed run re-reads the skill if its session no longer holds it. This is an orchestrator read. It is a read-manifest entry only for roles whose Common is skill-based (the Developer, through the registry `common` override); other workers receive parts A and B through the generated blocks in their Common file.

**PO execution setting (every workflow).** At workflow start, after the security load and before the first PO touchpoint, resolve `po_execution` once with `python .mt-agent-devkit/scripts/project_settings.py po_execution`. It reads the project-owned `.mt-agent-devkit/project_settings.json` (`init` creates it with `subagent`; `sync` never overwrites it). An absent file or key resolves to `subagent`; an unrecognised value resolves to `subagent` and the script reports it once on stderr: relay that report to the user and never guess the intended value. Pin the result as `**PO Execution:** <subagent | orchestrator>` in the workflow's pipeline state file when it keeps one. A resumed run uses its pinned value and never re-reads the setting, so a mid-sprint change never flips a run halfway. `subagent` (the default) spawns the Product Owner as before. `orchestrator` lets the orchestrator act as PO for the activities the workflows name, loading the same `po-*` skills and owning the PO record and memory for that activity. **Accepted trade-off:** in `orchestrator` mode one actor both merges and records acceptance. That is acceptable only because the per-AC evidence producer stays independent (QA, or a spawned PO when QA is the implementer), Plan Sprint always spawns a PO, and every scope change after Stage 1 starts (defer, split or any AC body edit) goes to the user. Opt in knowingly.

**Agent model overrides (every workflow).** The same file may carry an `agent_models` object that sets the `model` and `effort` of a role (`Developer`, `Technical Lead`, `QA`, `Product Owner`, `Business Analyst`, `UI/UX Designer`) or of a model policy (`implementation`, `design-review`, `standard`, `closure`). Names match exactly, case-sensitive. Example: `{"agent_models": {"Developer": {"model": "opus"}, "closure": {"model": "haiku", "effort": "low"} } }`. At workflow start, right after the PO execution setting, resolve each role and policy pair the workflow can spawn once with `python .mt-agent-devkit/scripts/project_settings.py agent_models --role "<Role>" --policy <policy>`. It prints one JSON object of the set fields (`{}` means no override); a role's field wins over its policy's, field by field. A non-object entry or non-string value gives no override for that entry, and an unknown role, policy or field key is ignored; the script reports each once on stderr: relay the report to the user and never guess the intended value. Pin the non-empty results as `**Agent Models:** <a JSON object keyed "<Role>/<policy>" holding each override | none>` in the workflow's pipeline state file when it keeps one. A resumed run uses its pinned value and never re-reads the file. The precedence for a spawn, per field, is: explicit user instruction, role override, policy override, plan tier, adapter policy, workflow default. If an override names a model the active provider does not expose, use the adapter policy and report the fallback to the user; an unsupported `effort` falls back the same way for that field only. A field the spawn tool cannot set per spawn keeps the runtime default and is reported as not applied (the selected provider adapter states which). Pass the resolved `model` and `effort` in the spawn, and record the model actually used in the spawn's telemetry row, never the requested override. This setting never reads or changes `CLAUDE.md` or `AGENTS.md`; `sync devkit` and `update project` leave an existing `agent_models` block unchanged.

**Implementation plan setting (Refine Sprint only).** At Refine Sprint start, right after the agent model overrides, resolve `implementation_plan` once with `python .mt-agent-devkit/scripts/project_settings.py implementation_plan`. It prints `true` or `false` from the project-owned `.mt-agent-devkit/project_settings.json` (`init` writes `false`; `sync devkit` and `update project` keep the project's value). An absent file or key, or any value that is not a JSON boolean, resolves to `false` and the script reports it once on stderr: relay that report to the user and never guess the intended value. Pin the result as `**Implementation Plan:** <true | false>` in the refine pipeline state file. A resumed run uses its pinned value and never re-reads the setting. `true` adds the Refine Sprint plan stage; `false` leaves refinement unchanged. The story and sprint workflows never read this setting.

---

## PO Touchpoints by `PO Execution`

Every PO touchpoint routes on the pinned `PO Execution` value. `subagent` keeps today's behavior unchanged. Each workflow names its row at the touchpoint; this section is the single procedure those rows cite. The last column lists the skills an inline activity may need, not a bulk-load list: inline procedure step 1 loads each one at its point of use.

| Touchpoint | `subagent` | `orchestrator` | Skills an inline activity may need |
|---|---|---|---|
| Create Stories | Inline (already) | Inline | `po-core`, `po-write-story` |
| Plan Sprint Stages 1, 2, 4 | Spawn/resume `po_session` | **Spawn/resume (forced)** | none (the spawned PO loads `po-plan-sprint`) |
| Refine Sprint Stage 2 (after TL) | Spawn/resume | Inline; TL still answers first | `po-core`, `po-answer-questions`, `po-comment` (+ `po-write-story` when an AC changes) |
| Refine Sprint Stage 4 | Resume | Inline | `po-core`, `po-promote-ready` |
| Pipeline Stage 2: Developer question with owner PO (Mid-Implementation Consultation) | Spawn/resume | Inline | `po-core`, `po-answer-questions`, `po-comment` |
| Scope change after Stage 1 starts (defer, split or **any** AC body edit) | PO decides | **Escalate to the user** | none |
| Pipeline Stage 3, QA is the implementer | Spawn | **Spawn (forced)** | none (the spawned PO loads `po-validate-ac`) |
| Pipeline Stage 4 non-behavioral | Inline (already) | Inline (unchanged) | none |
| Pipeline Stage 4 behavioral | Spawn (`closure` policy) | Inline | `po-core`, `po-verify-close`, `po-comment` |
| Sprint Workflow next-story promotion | PO | Inline | `po-core`, `po-promote-ready` |

**Forced spawns.** Plan Sprint and Stage 3 with QA as the implementer spawn a Product Owner in both modes. Never run them inline: planning is not delegated, and with QA as the implementer the spawned PO is the only independent evidence producer, so inline validation would certify the orchestrator's own merge gate.

**Inline PO activity procedure.** For every inline row above:
1. **Skills, at the point of use.** Load each skill immediately before the action it governs, never all at the start of the activity: `po-core` when the activity starts; `po-answer-questions` before writing an answer; `po-comment` (with `comment`) before each post; `po-write-story` only when an AC or other body text is about to change; `po-promote-ready` before each promotion; `po-verify-close` before closure. Also load any skill a loaded skill's `**Requires:**` line names that is not already loaded. When other work has passed since a skill was read, read it again before its action. Read the canonical file `.mt-agent-devkit/skills/<name>/SKILL.md` in full; a provider without verified native skill discovery always reads that path (a skill directory does not prove discovery).
2. **Pipeline state.** When the workflow keeps a state file, set `po_session: inline` and append one entry to `**PO Skills:**` naming the activity and the skills loaded (e.g. `stage4-closure: po-core, po-verify-close, po-comment, comment`).
3. **PO memory.** At the run's first PO activity, read `{RUNTIME_ROOT}/memory/Product_Owner_Memory.md` in full and record `**PO Memory:** read` in the state file. Write durable facts in the PO format, `## Stored Facts`, per `Agent_Common_Read_On_Demand.md §1` (fetch that section before the first write).
4. **PO Working Record.** Update `{RUNTIME_ROOT}/working-record/Product_Owner_Working_Record.md` at the start and end of each inline activity, in the `Agent_Common_Bootstrap.md §1` format: one inline activity counts as one PO session (`po-core` rules). Stage 4 closure skips it, as a spawned closure PO does.
5. **Separate state.** The orchestrator's own Working Record and state stay unchanged: PO facts never go into orchestrator state, and orchestrator state never goes into PO records.
6. **Retro identity.** The completion identity's role is `Orchestrator`, the actual actor, per `Agent_Common_Bootstrap.md §7`. Never record an unspawned `Product_Owner` identity.
7. **Telemetry.** Write exactly one Schema v1 row per inline activity through `python .mt-agent-devkit/scripts/telemetry.py harness`: metadata `role: PO`, `session_mode: orchestrator_inline`, the orchestrator's model, and no `session_final_tokens`, so the row records `usage_source: unavailable`. `story_id` is the story served (the sprint label for a multi-story activity); `stage` names the activity and, for a repeated cycle, its number (e.g. `refine-stage2-c2`). Never extract, capture boundaries or estimate inline usage.
8. **Model.** Inline work runs on the orchestrator's model. The `closure` and `standard` policies apply only to spawns.

**Scope-change escalation (`orchestrator` mode).** Once a story's Stage 1 has started, a defer, a split or **any** AC body edit is never decided inline, whatever its direction and whoever proposes it (a worker, an inline PO answer or the orchestrator itself). The merging actor must not judge whether its own edit lowers the bar. Stop the story and run the Blocked Story Procedure in `Shared_Pipeline_Stages.md` addressed to the user: the comment states the proposed change and the AC it affects, and the story takes `status:blocked`. Continue only after the user's decision is on the issue; then apply exactly that decision, following `Story_Standard.md §14` for a split. An inline answer that needs no scope change continues normally. Before Stage 1 (Create Stories, Refine Sprint) inline AC edits follow the skills as usual.

**Observation checks.** Where a check asks whether `po_session` was saved after a spawn, `po_session: inline` with a matching `PO Skills` entry satisfies it for an inline touchpoint in `orchestrator` mode. A forced spawn still needs its real session handle.

**Measuring the saving (R1).** Compare the modes only through orchestrator-plus-worker totals per story. After each story's Stage 4, in both modes, write one `Orchestrator` story-total row through `telemetry.py harness` (`role: Orchestrator`, `stage: story_total`, `session_mode: orchestrator_inline`), with `session_final_tokens` only when the harness reports the orchestrator's real count (`usage_source: harness_report`); otherwise the row is `unavailable`. Then run `python .mt-agent-devkit/scripts/telemetry.py compare --subagent <subagent-run.jsonl> --orchestrator <orchestrator-run.jsonl>`. A story without a harness-reported orchestrator total, or with a worker row lacking `session_final_tokens`, is reported as **unmeasured**, never estimated.

---

## Worker State Binding Preflight

Provider selection returns `bindings` from the selected provider's
`harness/state-paths.json`. Before every spawn/resume, validate the packet with
`provider_context.validate_state_bindings(provider, bindings)` and include the
concrete `PROVIDER_ROOT`, `RUNTIME_ROOT`, `COMMAND_ROOT`, and owning role's
working-record/memory paths. Resolve placeholders before requesting state reads.
Missing, unresolved or foreign bindings block before spawning. Do not ask workers
to discover paths or search other provider/run records. Keep existing records and
memory in place; initialize only missing own files at the bound provider paths.

## Agent Session Management

Follow `Shared_Pipeline_Stages.md`'s Task Ownership and Validation Delegation
rule: route requests to their named owner and do not infer extra test-worker
delegation from an evidence gate.

Use the selected provider adapter's spawn/resume/message/completion operations.
Record the opaque provider-qualified session handle on new spawn only; reuse it
for valid resumed work. Missing or expired sessions require a fresh canonical
role context packet. Apply the shared Provider Contract.

## Agent Completion Reports

When any spawned agent completes and returns to the orchestrator, it **must** limit its summary to **5 bullets max**:

1. Story ID + what was done (e.g., "ST-000025 — PR #86 opened")
2. Key outcome (approved / blocked / passed / failed)
3. PR or commit reference if applicable
4. Any blockers or open items
5. Next action required (if any)

Detailed activity logs go in the agent's Working Record — not in the orchestrator message. The orchestrator relays a brief status update to the user after each stage.

**Agent observations (optional):** After the 5 bullets, an agent may append an `**Observations:**` section listing any workflow friction it encountered — unclear instructions, gaps in the rules, edge cases not covered. One line per item. The orchestrator appends each observation to the `Observations:` field in the pipeline state file, prefixed with the agent role (e.g., `[Developer] <observation>`). Agents should only report genuine friction, not commentary on their own work.

---

## Token-Trace Log (devkit-internal only — deliberately not mirrored to `templates/`)

**This section is the sole home of the trace convention.** No agent rules file carries it: the directive
travels in the spawn prompt, not via a rule an agent has to fetch. That is deliberate — a trace must
account for the agent's own pre-work reads, which happen before any rule could be read, so any agent-side
placement is either circular (on-demand) or charges every spawn for a convention most spawns never use
(bootstrap; measured, and it did not improve the traces). Never write a spawn prompt that asks for a trace
without including the block below — an agent that is not given the format will not produce one.

**Why devkit-only.** Observability for our own team's spawn cost, not a designed target-project feature —
`Agent_Common_template.md` does not carry it and neither does any template. Intentional
`Project_Priming_Read_On_Demand.md §15`-style divergence.

> **Two similarly-named directories — do not confuse them.** `token-trace_sprint/` holds the per-story
> trace **output** written by agents and is gitignored; it accumulates over a sprint and is cleared at
> sprint end. `tokentrace/` (no hyphen) holds the **tooling** — `token_cost.sh` and its README — and is
> committed. The `_sprint` suffix exists to keep the two apart at a glance.

### What you paste into the spawn/resume prompt

Include this verbatim when you want a trace from a spawned or resumed pipeline agent (Developer,
Technical Lead, QA, Product Owner, Business Analyst, UI/UX Designer):

> Before reporting back, write a step trace to
> `{RUNTIME_ROOT}/token-trace_sprint/<StoryID>_<RoleTag>_steps_done.md` (`RoleTag`: `dev`, `TL`,
> `qa`, `po`, `ba`, `uiux` — never share a file across roles or stories; gitignored, never commit).
> Format:
> ```markdown
> # <StoryID> — <Role> Step Trace
>
> **Session:** spawn | resume
> **Round:** <1 for first entry; increment per loop-back>
> **Steps:** <count of step lines below>
>
> - Step 1: <what you did> — ~<N> tokens approx (<why, e.g. "read Agent_Common_Bootstrap.md + own rules + memory">)
> - Step 2: <what you did> — ~<N> tokens approx
> ...
> **Estimated total:** ~<sum of the step values above — add them up; do not estimate the total separately>
> **Actual total (orchestrator-reported):** <left blank — the orchestrator fills this in>
> ```
> Base each estimate on a visible proxy (files read, tool calls made, comment length written) — never a
> guess pulled from nowhere, and never present a step estimate as exact; you have no introspective access
> to your real per-step usage. Your estimates will run well under the orchestrator-reported actual, which
> also includes per-turn fixed overhead (system prompt, tool schemas, injected reminders), your own output
> and reasoning tokens, and any retried or failed calls — none of which are visible to you. That gap is
> expected; don't spend tokens re-deriving or apologising for it.

**Why the `Session:` field matters.** Spawn-vs-resume is the largest single cost lever you have — a resumed
round skips all pre-work reads and re-establishes no context, and has measured several times cheaper per
step than a cold spawn. `CLAUDE.md`'s resume-over-spawn rule depends on it; this field is what makes it
verifiable rather than assumed.

### What you do after the agent completes

Append the real `subagent_tokens` figure to the same file — the one real number in it; every line above is
the agent's own approximation.

**Record the reported figure verbatim, and label what it covers.** On a **resumed** session the reported
`subagent_tokens` has been observed to be a session-lifetime cumulative, not the cost of that call alone.
Never silently write a subtracted figure as if it were reported. Write both, labelled:

```md
**Actual total (orchestrator-reported):** <figure exactly as reported> (session-cumulative | per-call)
**This round (derived):** <cumulative minus the prior round's recorded figure — omit on round 1>
```

If the completion report does not make clear which of the two it is, write `(unlabelled)` rather than
guessing. A derived number presented as a measurement is worse than an honest gap. Treat
`subagent_tokens` as unresolved in general: rounds have reported 70,652 / 77,975 / 77,274 where round 3
made zero tool calls and still came in lower than round 2, so it is neither per-call nor strictly
cumulative. Do not derive from it beyond the labelled subtraction above.

---

## Harness Benchmark Runs

Trigger: user says **"run harness benchmark"** (aliases: "benchmark the harness", "A/B the harness")

Read `.claude/agents/working/enhancement/Harness_Benchmark_Guide.md` and follow it. It covers baseline choice, story selection, the four kinds of state that survive a branch checkout and contaminate the second arm, the runbook, and the traps in reading the result.

Devkit-internal, like the trace convention above. **Never give this file to a spawned agent** — an agent that knows it is being benchmarked changes what it reads. The agent gets its arm's issue and the trace block, nothing else.

---

## Orchestrator Working Record

**Location:** `{RUNTIME_ROOT}/working-record/Orchestrator_Working_Record.md` — gitignored, same folder and rewrite-in-place snapshot format as agent working records (see `Agent_Common_Bootstrap.md` for the full spec: **Completed / In Progress / Impediments** overwritten in place each write, not appended alongside the prior entry).

**Retention:** keep only the **3 most recent entries** — the retention unit is a distinct piece of work, not a calendar day. Most entries are keyed `**Story:** ST-XXXXXX`; an entry with no single owning story (an `apply retros` batch, an `update project` run, a multi-story sprint stage) is keyed by that workflow name and date instead, e.g. `**Story:** apply retros — 2026-07-30`. Delete older entries before writing a new one. Enforced cap is **≤ 10,000 characters** (`wc -c`), not a line count. Apply the same inclusion test as `Agent_Common_Bootstrap.md`: *would the next session take a different action if this line were missing?*

**Blockers & Watch-outs** (own section, ≤ 5 lines): sprint-scoped conditions too transient for memory and too cross-cutting for one entry — carries forward across rewrites until resolved or sprint end, same as `Agent_Common_Bootstrap.md`.

**When to update (rewrite the current entry in place, or start a new one for a new piece of work):**
- **On workflow or stage completion** — after `init project`, `update project`, an `apply retros` batch, a `build software` stage, or a devkit sprint stage finishes, log what was done (deliverables, paths, PR/story refs).
- **On explicit close** — if the user says "end session" or "wrap up", finalize the current entry before ending, even if no stage completed since the last write.

A user status request is answered by Project Status below, which shows the latest entry (include earlier retained entries only if asked for more history).

---

## Project Status

Trigger: user says **"report current status"**, **"report project status"**, **"report working status"**, **"status report"**, **"daily status"** or **"quick check status"**

No agents are spawned. Read `.mt-agent-devkit/skills/project-status/SKILL.md` in full and follow it. It is read-only and starts no workflow.

---

## Workflow Help

Trigger: user says **"workflow help"**

No agents are spawned. The orchestrator prints the following reference directly to the user.

---

### mt-agent-devkit — Available Commands

These are the devkit's own workflows. The devkit also runs its own sprint workflows (`continue sprint`, `start story`, `plan next sprint`, etc.; see Sprint Workflows (Devkit)). `init project` injects target versions into your project.

| Command | Alias | What it does |
|---|---|---|
| `workflow help` | — | Show this reference |
| `report project status` | `status report` | Read-only report of sprint, work in flight, problems and roadmap |
| `init project [path]` | `init project` | Scaffold a complete AI Scrum team setup into a target project (prompts for mode) |
| `update project [path]` | `update project` | Apply latest local devkit templates to an already-initialized target project (same logic as `sync devkit` but uses local files) |
| `build software <idea>` | — | End-to-end workflow: analyze idea, plan repo structure, split docs per repo, initialise repos, and wire the AI Scrum team (Stages 1–3 available; Stages 4–5 in a future release) |
| `apply retros [label]` | `process retros` | Scan community retro contribution Issues (label `retro:contribution`), prioritise the signals, let you pick which to apply, edit the templates, and fold the batch into the current unreleased version's `changes.json` entry |
| `audit agent files` | — | Scan the devkit's own agent instruction/rules/workflow corpus for cross-file duplication, contradictions, and dead references (Tier A detection only); write a timestamped report and apply only user-approved findings on a dedicated branch |

---

### Modes

| Mode | When to use |
|---|---|
| **github** (default) | Project has GitHub Issues, PRs, and Actions. Full integration. |
| **strict** | No GitHub/MCP required. Local repo only. Stories and docs stored locally under `.claude/agents/` (gitignored). No pushes to remote — you control all merges. |

`init project` asks which mode you want. The choice is written to the generated `CLAUDE.md` as `**Mode:** strict` or `**Mode:** github` and drives all workflow behavior in the target project.

---

### Typical first-time flow — GitHub mode

```
1. init project <path/to/your/project>
   └─ Select: github
   └─ Injects: CLAUDE.md, agent instructions, rules, memory files, working records

2. In your project — open Claude Code and use:
   plan next sprint     → plan the first sprint (creates GitHub Issues)
   continue sprint      → run the full sprint pipeline
   start story ST-XXXXX → run a single story
   refine sprint        → refine backlog before a sprint
```

### Typical first-time flow — Strict mode

```
1. init project <path/to/your/project>
   └─ Select: strict
   └─ Injects: CLAUDE.md (mode: strict), agent files (all gitignored)
   └─ Creates: .claude/agents/docs/ structure + story_counter.txt

2. In your project — open Claude Code and use:
   create stories       → create stories as local MD files
   plan next sprint     → plan sprint from local backlog
   continue sprint      → run the full sprint pipeline
                          (auto-creates sprint-N-dev branch; you merge it when done)
   start story ST-XXXXX → run a single story
   refine sprint        → refine backlog before a sprint
```

---

### What the `build software` analysis stage produces

Output is written to `/result/analyst/`. Start with `summary.md`.

| File | Contents |
|---|---|
| `summary.md` | Human-readable overview — background, architecture diagram, delivery plan, open items |
| `architecture.md` | Architecture choices, component design, diagrams |
| `implementation_roadmap.md` | Phases, sprints, stories with AC, dependency graph, release criteria, risks |
| `business_requirements.md` | Functional & non-functional requirements, constraints, assumptions |
| `testing_plan.md` | Testing strategy: unit, integration, E2E |
| `diagrams/*.puml` | PlantUML source files for workflow and sequence diagrams |

> Output is generic — usable by any team, not only teams using this devkit.

---

### What `init project` produces

Scaffolds these files into the target project. The exact structure depends on the selected mode.

**GitHub mode:**
```
<project>/
├── CLAUDE.md                          ← Mode: github + sprint workflow commands
├── .gitignore                         ← .claude/agents/tmp/ + /result/ added
└── .claude/agents/
    ├── context/Project_Priming_Bootstrap.md
    ├── instructions/                  ← 5 agent instruction files
    ├── rules/                         ← Story standard + per-role rules
    ├── memory/                        ← Blank agent memory files (5 files)
    ├── working-record/                ← Blank working records (5 files)
    └── workflows/                     ← Sprint workflow files
```

**Strict mode:**
```
<project>/
├── CLAUDE.md                          ← Mode: strict + sprint workflow commands
├── .gitignore                         ← .claude/agents/ (entire folder) + /result/ added
└── .claude/agents/                    ← entirely gitignored
    ├── context/Project_Priming_Bootstrap.md
    ├── instructions/                  ← 5 agent instruction files
    ├── rules/                         ← Story standard + per-role rules + Strict_Mode_Story_Guide.md
    ├── memory/                        ← Blank agent memory files (5 files)
    ├── working-record/                ← Blank working records (5 files)
    ├── workflows/                     ← Sprint workflow files
    └── docs/                          ← All agent-generated data (stories, reviews, sprints)
        ├── stories/                   ← ST-XXXXXX.md files
        ├── sprints/                   ← Sprint overview files
        ├── reviews/                   ← Local review-record files (replaces PRs)
        └── story_counter.txt          ← Auto-increment ID counter (starts at 0)
```

---

### Agent roles

| Agent | Responsible for |
|---|---|
| Developer | Story implementation, branch management, PRs |
| Technical Lead | Architecture, code review, PR approval |
| QA | Acceptance validation, test scenarios, regression suite |
| Product Owner | Backlog, story AC, sprint planning, story closure |
| Business Analyst | Requirements elicitation, spec writing |

---

## Analyst Workflow

No trigger of its own: it runs only as Stage 1 of `build software`.

Output is written to `/result/analyst/`. Produces business, technical, and planning documents plus diagrams — suitable for any development team, not just teams using this devkit.

Read `.mt-agent-devkit/workflows/commands/Analyst_Workflow.md` for the complete pipeline before executing.

---

## Init Project Workflow

Trigger: user says **"init project"** or **"init project [path]"**

The optional `[path]` argument is the absolute path to the target project. If omitted, the workflow asks the user.

Scaffolds a complete AI Scrum team setup into the target project from the deployment bundle built out of `.mt-agent-devkit/distribution/phase2/templates/`.

Read `.mt-agent-devkit/workflows/commands/Target_Project_Deployment_Workflow.md` before target harness writes. Use the selected provider with the common lifecycle engine.

---

## Update Project Workflow

Trigger: user says **"update project"** or **"update project [path]"**

The optional `[path]` argument is the absolute path to an already-initialized target project. If omitted, the workflow asks the user.

Applies the current local devkit templates to the target project using the same merge strategy as `sync devkit` — but reads from local files instead of GitHub. The shared engine compares the installed receipt and rendered artifact baselines; legacy installations require explicit reviewed migration before certification.

Read `.mt-agent-devkit/workflows/commands/Target_Project_Deployment_Workflow.md` before target harness writes. Use explicit reviewed adaptations/resolutions and the common lifecycle engine; preserve target runtime.

---

## Build Software Workflow

Trigger: user says **"build software \<idea\>"**

The text after the trigger keyword is the user's idea. If omitted, the workflow asks the user for a one-line description before starting.

End-to-end workflow that takes a software idea from raw description through to initialised repositories with a wired AI Scrum team:

- **Stage 1** — Runs the full Analyst workflow; produces all analyst documents in `/result/analyst/`
- **Stage 2** — Orchestrator reads `architecture.md` and produces `/result/build/repo_structure.md` (repo decision + table)
- **Stage 3** — Parallel agents split `implementation_roadmap.md` and `architecture.md` per repo; full summary docs copied to all repos
- **Stages 4–5** — Repo initialisation and Scrum team wiring (implemented in ST-000003)

Pipeline state is stored in `{COMMAND_ROOT}/tmp/build_software_state.md`. Running `build software` when the state file exists automatically resumes from the last completed stage.

Read `{LIFECYCLE_ROOT}/agents/workflows/Build_Software_Workflow.md` for the complete pipeline before executing.

---

## Apply Retros Workflow

Trigger: user says **"apply retros"** or **"process retros"** (optionally followed by a label, e.g. `apply retros sprint-3`).

Maintainer workflow that scans community retro contribution Issues on `mycom08/mt-agent-devkit` (label `retro:contribution`), aggregates and prioritises the signals, lets the user pick which to apply, edits the relevant templates directly, and records the whole batch against the current unreleased version's `changes.json` entry and `CHANGELOG.md` section — then archives and closes the processed Issues. `VERSION` is never edited by hand; `.github/workflows/release.yml` owns it.

- Default scope is **all** open `retro:contribution` Issues. If a label is supplied, only Issues carrying both that label and `retro:contribution` are scanned.
- Items are ordered most-worth-applying first: critical `[failure]` guardrails, then token/efficiency reductions, then workflow-correctness fixes, then recurring signals, then clarity tweaks.
- `changes.json` records shipped files per the `change-metadata` skill; devkit-internal workflow edits are not listed.

Read `.mt-agent-devkit/workflows/commands/Apply_Retros_Workflow.md` for the complete pipeline before executing.

---

## Audit Agent Files Workflow

Trigger: user says **"audit agent files"**

Devkit-internal maintainer workflow that scans the devkit's own agent instruction/rules/workflow corpus (`.claude/agents/templates/`, `.mt-agent-devkit/workflows/commands/`, `.mt-agent-devkit/`) for Tier A findings only: cross-file duplication (byte-identical and role-parallel), contradictions, and dead or orphaned references. Spawns a general-purpose subagent to perform the scan so the corpus text never enters the orchestrator's own context. Writes a single timestamped report and applies **only** user-approved findings — per-finding approval, never a whole-report accept — on a dedicated branch with a git-diff-scoped revert path.

**Not an agent role.** There is no `auditor_instructions.md` and no roster entry — this workflow is reached purely through this trigger row, the same pattern `apply retros` already uses.

Read `.mt-agent-devkit/workflows/commands/Audit_Agent_Files_Workflow.md` for the complete pipeline before executing.

---

## Sprint Workflows (Devkit)

The devkit runs its own sprint workflows using the AI Scrum team under `.mt-agent-devkit/`. Trigger routing:

| Trigger | File |
|---|---|
| `continue sprint` | `.mt-agent-devkit/workflows/Sprint_Workflow.md` |
| `start story ST-XXXXXX` | `.mt-agent-devkit/workflows/Start_Story_Workflow.md` |
| `refine sprint` | `.mt-agent-devkit/workflows/Refine_Sprint_Workflow.md` |
| `plan next sprint` | `.mt-agent-devkit/workflows/Plan_Sprint_Workflow.md` |
| `create stories` | `.mt-agent-devkit/workflows/Create_Stories_Workflow.md` |
| `resume story ST-XXXXXX` | `.mt-agent-devkit/workflows/Resume_Story_Workflow.md` |

> `workflow help` (without further context) shows the devkit command reference above, not the sprint guide. If the user asks for sprint workflow help, read `.mt-agent-devkit/workflows/Workflow_Guide.md` and present it.


