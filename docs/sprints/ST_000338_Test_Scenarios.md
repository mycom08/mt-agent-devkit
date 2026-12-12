# Test Scenarios — ST-000338 Haiku routing for small approved plans and plan checks

**Story:** #338 · **PR:** #407 · **Validated head:** `05b5f9c2d830be90ae19fbe2837b117074570d92` · **QA run:** sprint17-20261212
**Type:** non-behavioral (Markdown, one test string, bundle). No runtime service. Live issue has 10 AC.

## Method
Matched clean worktree at the head; `python` shim to `python3`. Static read of the diff against each AC, cross-copy greps (devkit, template, bundle asset), and the repository gates.

## Scenarios

| # | Scenario | Type | Expected | Result |
|---|---|---|---|---|
| S1 | Claude adapter maps `small` to haiku at high effort, `default` to `implementation` | happy | present in `.claude/harness/Provider_Adapter.md`; bundle asset identical | PASS |
| S2 | Routing only for `Status: Approved` and `Tier: small`; otherwise no change; peer review unaffected; user and `agent_models` still win | happy/negative | Stage 1 plan-tier rule in `Shared_Pipeline_Stages.md` and shared template | PASS |
| S3 | Size-line check before routing against steps, largest file, lines to read; over any limit uses `implementation` | edge | present; plan template carries `Size:` line | PASS |
| S4 | Precedence order: user, `agent_models` role, policy, plan tier, adapter policy, workflow default | happy | same order in stages, orchestrator instructions, both templates; test string updated | PASS |
| S5 | Tier is implementer-only (QA, TL, PO, peer review keep policy models) | negative | stated in adapter and Stage 1 rule | PASS |
| S6 | Stall = small Developer returns on design question or failed step check; 2 stalls then `implementation`; `Plan Stalls` field set to 0 at Stage 0, absent reads 0 | edge | in stages and `Sprint_Workflow.md` (devkit, template, bundle) | PASS |
| S7 | Adapter without a `small` mapping (Codex, Antigravity) treats `small` as `default` | edge | in Stage 1 rule and plan skill (fix round) | PASS |
| S8 | Plan checks: split ownership and precedence; equivalence claim run once; checkpoints above 2,000 lines | happy | in `story-implementation-plan` SKILL.md (3133 bytes, under 4,000) and SKILL_template | PASS |
| S9 | Release: `changes.json` unreleased entries with `[ST-000338]` clauses, CHANGELOG bullet, bundle rebuilt | release | `build_bundle.py --check` exit 0 | PASS |

## Regression results (head `05b5f9c`, matched worktree)

| Check | Result |
|---|---|
| `python scripts/validate_internal_harness.py` | exit 0 |
| `generate_wrappers.py --check` | exit 0 |
| `generate_common_blocks.py --check` | exit 0 |
| `python -m unittest scripts.test.test_internal_harness` | 122 tests OK |
| `python scripts/validate_templates.py` | OK, all Layer-1 invariants |
| `bash scripts/test/run.sh` | exit 0 (17 passed, 0 failed in final suite; all fixture checks passed) |
| `build_bundle.py --root . --output <phase2/bundle> --check` | exit 0 |

Blast radius: init/update/sync deliver the new text through the rebuilt bundle; github and strict share the changed workflow text; no script logic changed.

## Not exercised
A live Stage 1 spawn on Haiku, a real stall sequence and Windows were not run; behavior is rule text for the orchestrator.
