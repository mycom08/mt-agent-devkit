# Document Index — mt-agent-devkit

Quick lookup for all project documents and external references. This is the single document path list: `Project_Priming_Read_On_Demand.md §6` points here, and placement rules live in the `project-docs` skill. Update this file whenever a document is added, moved, or removed.

---

## Internal Project Documents

### Business & Product

| Document | Path |
|---|---|
| Business Requirements | `docs/requirements/Business_Requirements.md` |
| Project Roadmap | `docs/Project_Roadmap.md` |
| Implementation Roadmap | `docs/plan/Implementation_Roadmap.md` |
| Story Implementation Plan | `docs/feature/<feature_name>/plan/ST-XXXXXX_Implementation_Plan.md` |
| Story Implementation Plan (no feature) | `docs/plan/ST-XXXXXX_Implementation_Plan.md` |

### Technical

| Document | Path |
|---|---|
| Technical Analysis | `docs/technical/Technical_Analysis.md` |
| Architecture Overview | `docs/technical/Architecture.md` |
| Codex Internal Orchestration Policy | `.codex/harness/Orchestration_Policy.md` |
| Workflow Test Guide (testbed runs) | `docs/Workflow_Test_Guide.md` |

### Reviews and Improvement Guides

| Document | Path |
|---|---|
| Top Four Agent Harness Fixes — Implementation Guide | `docs/reviews/fix_guidline/Top_Four_Agent_Harness_Fix_Guide.md` |
| Four Agent Harness Fixes — Execution and Test Plan | `docs/reviews/fix_guidline/Four_Fix_Execution_and_Test_Plan.md` |
| Prompt Audit Findings (ST-000414) | `docs/feature/harness-simplification/Prompt_Audit_Findings.md` |
| Prompt Audit Proposed Changes (draft patch) | `docs/feature/harness-simplification/Prompt_Audit_Proposed_Changes.patch` |

### Sprint Docs

| Document | Path Pattern |
|---|---|
| ST-000254 QA Scenarios | `docs/sprints/ST_000254_Read_Manifest_Test_Scenarios.md` |
| ST-000262 QA Scenarios | `docs/sprints/ST_000262_Test_Scenarios.md` |
| ST-000264 Common Capability QA Scenarios | `docs/sprints/ST_000264_Common_Capability_Test_Scenarios.md` |
| ST-000392 QA Scenarios | `docs/sprints/ST_000392_Test_Scenarios.md` |
| ST-000393 QA Scenarios | `docs/sprints/ST_000393_Test_Scenarios.md` |
| ST-000394 QA Scenarios | `docs/sprints/ST_000394_Test_Scenarios.md` |
| ST-000398 QA Scenarios | `docs/sprints/ST_000398_Test_Scenarios.md` |

---

## External References

| Resource | URL / Location |
|---|---|
| GitHub repo | https://github.com/mycom08/mt-agent-devkit |
| Raw content base | Derived at use time, pinned to a release tag: `https://raw.githubusercontent.com/mycom08/mt-agent-devkit/v<version>` — never `/main`, which carries unreleased work |

---

## Agent Working Files

<!-- GitHub mode: stories are GitHub Issues — no local story MD files. -->

| What | Path |
|---|---|
| Sprint Retro Summaries | `{RUNTIME_ROOT}/retros/ST-XXXXXX_retro.md` |
| Agent Instructions | `.mt-agent-devkit/instructions/` |
| Agent Rules | `.mt-agent-devkit/rules/` |
| Agent Memory | `{RUNTIME_ROOT}/memory/` |
| Agent Working Records | `{RUNTIME_ROOT}/working-record/` |
| Devkit Templates (active) | `.mt-agent-devkit/distribution/phase2/templates/` |
| Legacy Templates and Sync Bridges (frozen) | `.claude/agents/templates/` |
| Internal Command Workflows | `.mt-agent-devkit/workflows/commands/` |
| Target Lifecycle Workflows (init/update/build/sync) | `{LIFECYCLE_ROOT}/agents/workflows/` (`.claude` or `.antigravity`) |
| Sprint Workflows | `.mt-agent-devkit/workflows/` |

---

**Last Updated:** 2026-12-25

## Multi-Provider Harness

- Design: `docs/feature/multi-provider-harness/Shared_Harness_Provider_Architecture.md`
- Migration: `docs/feature/multi-provider-harness/Phase_1_Migration_and_Verification.md`
- QA acceptance scenarios: `docs/feature/multi-provider-harness/test-scenarios/Phase_1_Harness_Acceptance_Scenarios.md` — native evidence limits and accepted deviations are recorded in the document; full harness compliance is not certified.
