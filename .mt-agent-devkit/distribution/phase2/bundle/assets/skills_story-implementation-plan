---
name: story-implementation-plan
description: Story Implementation Plan - author mode, review mode and the execution contract, with the tier limits and standard stop conditions. Load before writing, reviewing or building from a plan.
---

# Story Implementation Plan

**Requires:** `project-docs`, `comment`

A plan a fresh session can build from. Template: `.mt-agent-devkit/templates/plan/Story_Implementation_Plan.md`; it holds the sections, so none are restated here. Path: `docs/feature/<feature_name>/plan/ST-XXXXXX_Implementation_Plan.md`, or `docs/plan/ST-XXXXXX_Implementation_Plan.md` for a story without a feature.

## 1. Author

Copy the template; fill the header (base commit, `Status: Draft`, tier, size line) and every section, or "none" with a one-line reason. Prove each current-state claim at the base commit. List the existing tests that cover each changed unit. Map every acceptance criterion to a test row. Add project items from the project's own documents, never from this skill. Also: a story that splits a component names who owns each shared rule or resource (for example styles) after the split and how precedence is preserved; run each "proved by a unit test" equivalence claim once while writing the plan and record the result; a plan whose largest touched file is over 2,000 lines names Developer checkpoints, steps after which the Developer commits and reports so a fresh session resumes there. Before review, check that every step orders and cites its dependencies, every test row names a spec and case with a failure path, and every command and path runs or exists as written.

## 2. Tier

`small` only if all hold: at most 8 steps; no touched file over 2,000 lines; at most 4,000 lines to read; no open design choice; not a migration or performance story. Otherwise `default`. `small` steps name one or two files, an exact instruction and a check. `default` steps may give a goal and a check. A `small` plan needs no checkpoints. The orchestrator re-checks the size line against these limits before routing. Each adapter maps the tier to a model; one with no `small` mapping treats it as `default`.

## 3. Review

Technical Lead and QA both review. The Technical Lead decides the tier; a plan over any limit gets `default`. Reviewers also open or grep every endpoint, file, route map or selector the plan cites, and confirm each view a rule covers is tested. `Status` becomes `Approved` only after both pass. Fix gaps by targeted edits, not a rewrite.

## 4. Execution Contract

Before starting, re-check the current-state section against the current base; a claim no longer true stops work.

Standard stop conditions: a current-state claim fails; a step's check fails twice; the work needs a file outside the impact map; a decision, the scope or a test must change.

- **Small correction** (a line number, a path): record it in a dated Amendments note; no new approval.
- **Change to a decision, the scope or the tests:** stop. Comment on the story, update the plan file on the story branch, then the owning role re-reviews: Technical Lead for a decision, Product Owner for scope, QA for tests.
