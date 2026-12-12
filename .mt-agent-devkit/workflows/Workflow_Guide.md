# Workflow Guide

Triggered by: `"workflow help"`

Read this file and present its contents to the user as a formatted summary. Do not spawn any agents.

---

## What Are These Workflows?

This project uses the selected provider as an AI Scrum team. Workflows are commands you type in the chat that trigger a multi-agent pipeline — the orchestrator coordinates specialized agents (Product Owner, Technical Lead, Developer, QA) to plan, implement, review, and close stories automatically.

---

## Sprint Lifecycle — Run in This Order

```
1. create stories       ← Create new stories in the backlog
2. plan next sprint     ← Assign backlog stories to a sprint, create sprint plan (PO + TL)
3. refine sprint        ← Raise and resolve questions before work starts
4. continue sprint      ← Execute all ready stories (implement → review → QA → close)
```

Steps 1–3 are **pre-sprint setup**. Step 4 is the **execution loop** — run it each time you want to advance the sprint.

---

## All Workflows at a Glance

| Command | When to use |
|---|---|
| `create stories` | You have requirements and want Claude to draft stories — saved as GitHub Issues |
| `plan next sprint [feature]` | Backlog stories exist and you are ready to plan the next sprint |
| `refine sprint` | Stories are planned and need questions answered before development |
| `continue sprint` | Stories are `ready` and you want to run the full pipeline |
| `start story ST-XXXXXX` | You want to run the pipeline for one specific story only |
| `resume story ST-XXXXXX` | A story is `blocked` and you have provided the missing information |
| `workflow help` | Show this guide |

---

## Scenario: Starting a Brand-New Sprint

```
Step 1 — create stories
         Describe the stories you need. Claude drafts them, you confirm, then
         they are saved to the backlog as GitHub Issues.

Step 2 — plan next sprint [feature-name]
         PO verifies current sprint is done, then PO + TL assign backlog stories
         to the next sprint and create the sprint plan.

Step 3 — refine sprint
         Developer, TL, and QA review each planned story and post any questions
         as comments. PO and TL answer. Stories are marked ready when clear.

Step 4 — continue sprint
         Claude picks up all status:ready stories and runs each through the full
         pipeline: implement → code review → QA → PO closes.
         Re-run "continue sprint" any time to pick up the next ready story.
```

---

## Scenario: Mid-Sprint

| Situation | Command |
|---|---|
| Stories are ready and you want to continue | `continue sprint` |
| You want to run just one story | `start story ST-XXXXXX` |
| A story got blocked and you have answered the questions | `resume story ST-XXXXXX` |
| A new story was added and needs refining | `refine sprint` |

---

## When NOT to Run a Workflow

- Do **not** run `plan next sprint` before `create stories` — the plan workflow expects stories to already exist in the backlog.
- Do **not** run `plan next sprint` if any story in the current sprint is still open — the workflow will stop and warn you, but save yourself the wait.
- Do **not** run `continue sprint` if no stories have `ready` status — there is nothing to pick up.
- Do **not** run `resume story` unless the blocked story's missing information has actually been provided — the workflow validates this and will stop if items are still missing.

---

## One-off Migration: `status:open`

Run once after upgrading, when planned stories still carry the backlog status. Ask the orchestrator to run it; nothing changes until you confirm.

1. List the open `status:backlog` issues that carry a `sprint-N` label: `gh issue list --state open --label "status:backlog" --limit 1000 --json number,title,labels --repo mycom08/mt-agent-devkit --jq '.[] | select(any(.labels[].name; test("^sprint-[0-9]+$"))) | "#\(.number) \(.title) [\([.labels[].name] | join(", "))]"'`
2. Show the list to the user and ask for confirmation. An empty list or no confirmation: change nothing and stop.
3. Only after the user confirms, create `status:open` if missing (`gh label create "status:open" --color c2e0c6 --description "Story is planned, not yet refined" --repo mycom08/mt-agent-devkit`), then for each listed issue run `gh issue edit <number> --remove-label "status:backlog" --add-label "status:open" --repo mycom08/mt-agent-devkit`.

---

## Story Status Flow

```
backlog → open → ready → in-progress → review → testing → done
                                          ↑
                               blocked (waiting on input)
                               resolved via "resume story ST-XXXXXX"
```

---

## Key Files for New Users

| What | Where |
|---|---|
| Project overview and architecture | `.mt-agent-devkit/context/Project_Priming_Bootstrap.md` |
| All workflow trigger mappings | `.mt-agent-devkit/instructions/orchestrator_instructions.md` §Sprint Workflows (Devkit) |
| Agent roles and instruction files | `CLAUDE.md` §Agent Roster |
| Product Owner procedures (one skill per PO activity) | `.mt-agent-devkit/skills/po-core/SKILL.md` and the other `po-*` skills under `.mt-agent-devkit/skills/` |
| Who runs each PO activity (`po_execution: subagent` or `orchestrator`) | `.mt-agent-devkit/project_settings.json`; routing in `.mt-agent-devkit/instructions/orchestrator_instructions.md` §PO Touchpoints by `PO Execution` |
| Refinement plan stage (`implementation_plan`, a boolean, default `false`) | `.mt-agent-devkit/project_settings.json`; resolved at Refine Sprint start; the plan stage is in `.mt-agent-devkit/workflows/Refine_Sprint_Workflow.md` |
| Model and effort per role or model policy (`agent_models`, for example `{"agent_models": {"Developer": {"model": "opus"} } }`) | `.mt-agent-devkit/project_settings.json`; precedence and fallback in `.mt-agent-devkit/instructions/orchestrator_instructions.md` §Agent model overrides |
| CI/CD story validation | `.mt-agent-devkit/rules/CICD_Validation_Guide.md` |

---

## Agent Tool Limits and Starting Context

Every agent request carries the definitions of the tools the agent can use, so an unused tool costs context on each request.

**Role limits (Claude Code).** Each role wrapper `.claude/agents/<role>.md` blocks tools with `disallowedTools`; browser tools and other MCP tools stay available. Where the artifact tools ship as `claude-artifacts` MCP tools (seen on Claude Code 2.1.341), blocking `Artifact` removes them too, including read, list and comment. A project that needs them overrides that role's list with `agent_tools`, leaving `Artifact` out.

| Role | Blocked by default |
|---|---|
| Developer, Technical Lead, QA, UI/UX Designer | `Artifact` |
| Product Owner, Business Analyst | `Artifact`, `NotebookEdit` |

The devkit's own wrappers are generated from `.mt-agent-devkit/contracts/migration-inventory.json` and carry the same defaults. The `agent_tools` setting in `project_settings.json` applies to target projects, where deployment renders it.

**Project-wide options (Claude Code, `.claude/settings.json`).** These also cover the main session and agents the devkit does not ship:

| Option | Effect |
|---|---|
| `"enableArtifact": false` | Turns the Artifact tool off |
| `"permissions": {"deny": ["Artifact"]}` | A bare tool name removes that tool from context; a scoped rule such as `Bash(rm *)` only blocks matching calls |
| `"permissions": {"deny": ["mcp__<server>"]}` | Removes one MCP server's tools |

**Other providers.** Antigravity and Codex have no equivalent per-role control in the devkit: their agents inherit every tool.
