# Test Scenarios — ST-000275 Story Implementation Plan refinement review gate

**Story:** #275 · **PR:** #406 · **Validated head:** `0996e49c6501b28710b0a8ac76b4120d6f7939d2` · **QA run:** sprint17-20261212
**Type:** non-behavioral (Markdown, one Python settings script, bundle). No runtime service.

## Method
Matched clean worktree at the head; `python` shim to `python3`. Checks: static read of the diff against each AC, the settings script run against crafted `project_settings.json` files, a real bundle build plus plan/apply into scratch targets (github and strict) with the setting edited and the install re-applied, and the repository gates.

## Scenarios

| # | Scenario | Type | Expected | Result |
|---|---|---|---|---|
| S1 | `implementation_plan` absent (no file; file without the key) | edge | prints `false`, no report | PASS |
| S2 | value `true` / `false` | happy | printed as written | PASS |
| S3 | non-boolean: `"true"`, `1`, `null`, `[true]` (also `"yes"`, `0`, `{}` via unit tests, invalid JSON, `[]`) | error | `false`, one stderr report | PASS |
| S4 | `init` (github and strict) | happy | file written with `implementation_plan: false` | PASS |
| S5 | edit to `true`, re-plan/apply (sync/update) in github and strict | happy | value kept, `verify` passes | PASS |
| S6 | refine state file pins value; resume keeps it; state file predating the field resolves once then pins | happy | text present in workflow + orchestrator instructions, devkit and template | PASS |
| S7 | setting off: Stage 3 and All-Clear go straight to Stage 4 | regression | unchanged flow | PASS |
| S8 | story/sprint/start/resume workflows do not mention the setting | negative | no match | PASS |
| S9 | Stage 3A in devkit workflow, shared template (github and strict branches), bundle asset | happy | present in all | PASS |
| S10 | implementer writes plan, opens PR `ST-XXXXXX/plan` into Base Branch, no closing keyword; TL and QA review in parallel, PR comment verdicts | happy | specified | PASS |
| S11 | TL or QA is the implementer | edge | Developer replaces that reviewer, tier `default` | PASS |
| S12 | reviewers never edit; orchestrator sets `Approved` + tier in header-only commit after both PASS; only reviewers with gaps re-check | happy | specified; strict mode ties to `git hash-object` | PASS |
| S13 | round 3 still gaps | edge | story stays `status:open`, goes to user | PASS |
| S14 | `po-promote-ready` step 4: marker + plan not `**Status:** Approved`, or file missing | negative | stays `status:open`; never reads the setting | PASS |
| S15 | story without plan marker | regression | built/promoted as today | PASS |
| S16 | `dev-implement`, `tl-implement`, `qa-core` follow the plan, re-check current-state at start, post decisions to TL/QA/related role | happy | present, template copies match | PASS |
| S17 | `changes.json` unreleased entry, `CHANGELOG.md` bullet, bundle rebuilt | release | `build_bundle.py --check` exit 0 | PASS |

## Gate results (clean worktree at the head)
- `build_bundle.py --root . --output <bundle dir> --check` 0 (an unrelated empty output dir reports drift, expected)
- `validate_internal_harness.py` 0; `generate_wrappers.py --check` 0; `generate_common_blocks.py --check` 0
- `unittest scripts.test.test_internal_harness scripts.test.test_project_settings` 143 OK
- `validate_templates.py` 0; `bash scripts/test/run.sh` 405 OK (1 skipped)

## Not exercised
- A live Refine Sprint run with the setting on (orchestrator-driven, spawns agents); verified by reading the specified flow only.
- Windows.
