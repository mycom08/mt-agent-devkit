# ST-XXXXXX Implementation Plan: {story title}

**Base commit:** {full SHA the plan was written against}
**Status:** Draft
**Tier:** {small | default}
**Size:** {N} steps; {N} files touched; {N} lines to read; largest file {path} ({N} lines)

How to use: copy this blank template to `docs/feature/<feature_name>/plan/ST-XXXXXX_Implementation_Plan.md`, or `docs/plan/ST-XXXXXX_Implementation_Plan.md` for a story without a feature. Fill every section; write "none" with a one-line reason where one does not apply. Each fact appears once: steps cite impact-map rows (M1) and test rows (T1) rather than restating them. About 80 to 200 lines; much longer means repeated content or a story to split. Add project items from the project's own documents; do not copy any list from this template. Delete this paragraph.

## 1. Purpose and Scope

{One paragraph: what the story changes and why. In scope: {list}. Out of scope: {list}.}

## 2. Decisions

| # | Decision | Reason | Decided by |
|---|---|---|---|
| D1 | {choice made} | {why} | {role and issue comment} |

## 3. Current State at Base

Each claim about the existing code that this plan relies on, with its proof at the base commit.

| # | Claim | Proof at base (file:line, command and result) |
|---|---|---|
| C1 | {claim} | {proof} |

## 4. Code Impact Map

| # | File / unit | Change | Existing tests that cover it |
|---|---|---|---|
| M1 | {path, unit} | {add / modify / remove: what} | {test file and name, or "none"} |

## 5. Steps

`small` tier: one or two files per step, an exact instruction and a check. `default` tier: a goal and a check per step.

| # | Impact rows | Read | Instruction or goal | Check |
|---|---|---|---|---|
| S1 | M1 | {files or sections to read first} | {exact instruction, or goal} | {command and expected result} |

## 6. Tests

Every acceptance criterion maps to at least one row. This is the only section that traces acceptance criteria.

| # | AC | Kind (functional / non-functional) | Case | Expected |
|---|---|---|---|---|
| T1 | AC1 | {kind} | {case} | {result} |

## 7. Risks and Side Effects

- {Risk or side effect that applies, and how the plan handles it.}
- Considered, none apply: {the rest}.

**Story-specific stop conditions:** {conditions beyond the standard ones in the skill, or "none"}

## 8. Verification

{Commands and checks run after the last step, each with its expected result, ending with the local checks the project requires before a PR.}

## Amendments

{Optional. Dated one-line corrections, for example `2026-01-31: M2 path is src/b.txt, was src/a.txt`.}
