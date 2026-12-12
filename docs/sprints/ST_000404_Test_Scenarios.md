# ST-000404 Test Scenarios - Story Implementation Plan template and skill

**Scope:** PR 405 at 83ee044b237c8618c2a5815c2a2bd720156fb95d (matched worktree, clean). **Run:** sprint17-20261212.

| ID | Scenario | Expected | Result |
|----|----------|----------|--------|
| T1 | Template, skill, bundle entries and three provider wrappers (AC1, AC2) | Template and skill ship; bundle lists `skills/story-implementation-plan`, three wrappers and the template destination | PASS |
| T2 | Canonical skill and target SKILL_template identical; devkit and source template identical (AC2) | `diff`/`cmp` clean; skill 2,181 bytes, under 4,000 | PASS |
| T3 | Wrappers in `.claude`, `.antigravity`, `.codex` (AC2) | Each names the skill and points to the canonical file | PASS |
| T4 | Grep skill and template for project-specific language, technology, checklist (AC3) | No i18n, tenant, SEO, KV, admin API, content-model, framework or language names | PASS |
| T5 | Plan path in skill, Document_Index rows (devkit and target template) (AC4) | Feature path and `docs/plan/` path stated | PASS |
| T6 | Template header fields and size line (AC5) | Base commit, Status Draft, Tier small or default, Size: steps, files, lines to read, largest file | PASS |
| T7 | Template sections in order, Amendments after Verification, stop conditions under Risks (AC6) | Eight sections in order; Amendments last; story stop conditions line in section 7 | PASS |
| T8 | "none" with reason allowed per section (AC7) | Stated in template how-to and skill author mode | PASS |
| T9 | Current-state table, impact-map tests column, tests table AC column (AC8, AC9, AC10) | Claim plus proof; existing tests column; every AC maps to a row; only section tracing ACs | PASS |
| T10 | Step shape per tier (AC11) | small: one or two files, exact instruction, check; default: goal and check | PASS |
| T11 | Tier limits stated once (AC12) | One occurrence of "at most 8 steps"; 2,000 and 4,000 lines; no open design choice; not migration or performance | PASS |
| T12 | Review mode (AC13, AC14) | TL decides tier, over-limit gets default; TL and QA both review; Approved only after both | PASS |
| T13 | Execution contract (AC15, AC16, AC17) | Standard stops in skill; re-check at base; Amendments for small corrections; decision, scope, test change stops with owning-role re-review | PASS |
| T14 | Release metadata (AC18) | changes.json 0.1.61-SNAPSHOT (matches VERSION) has four ST-000404 entries; CHANGELOG bullet under 0.1.61 Unreleased; bundle `--check` exit 0 | PASS |
| T15 | Regression gates in a clean matched worktree | validate_internal_harness, generate_wrappers --check, generate_common_blocks --check, build_bundle --check, unittest (122), validate_templates, scripts/test/run.sh (17 passed) all exit 0 | PASS |

## Not tested

- Live install or sync into a target project and a fresh-session author/review run (user's end-of-sprint test).
- Windows.
- Observation: the devkit Document_Index rows sit in the roadmap table rather than a plans group (placement nit, non-blocking).
