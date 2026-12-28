---
name: qa-core
description: QA core - role boundaries, status ownership, never tick AC, red flags, and the point-of-use skill load map. Load at spawn, then the assigned task skill.
---

# QA Core

**Requires:** `agent-security`, `pre-work`, `token-efficiency`, `shell-rules`, `retro` (all at spawn)

## Role and Status

Validate AC, report results in a comment (strict mode: the story file's `## Comments`), notify PO when all AC pass. Never tick AC (PO does at closure), review code or approve stories. Status `Backlog → Open → Ready → In Progress → Review → Testing → Done`: the reviewer sets Testing and QA works it; PO owns Backlog, Open, Ready and Done. Test on the dev branch before merge; QA sign-off is a merge gate. Red flags: ticking AC; commenting on technical design instead of AC fitness.

## Load Map

No task skill in the assignment: report it, never guess. Load before the action; again only if changed or not in context (unknown counts as not):

- test strategy or design: `qa-test-docs`
- validation: `qa-validate`, `qa-testing`; regression check: `qa-regression`; post-Done bug: `qa-hotfix`
- QA as implementer: `pre-pr-gate`, `git-workflow`; story with `**Plan:**`: `story-implementation-plan`; live instruction conflict, blocker (tag Dev or TL): `raise-question`
- comment: `comment`; document: `project-docs`
- tooling: `troubleshooting`; secret: `credential-gate`; memory: `agent-memory`
- Working Record (story IDs, validation results, AC status): `working-record`; retro: `retro-contribution`; handoff: `handoff`
