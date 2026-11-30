# ST-000281 Test Scenarios

**Story:** ST-000281 (agents create their own missing Working Record and Memory files)
**Tested revision:** PR 389 at fa20805a0bc2d9d7e8b8717108e0114d1c4bd3d4, base 32263a2
**Environment:** Linux, scratch clones and scaffolded github and strict targets; no live agent run

## Scenarios

| ID | AC | Scenario | Method | Expected |
|---|---|---|---|---|
| T1 | 1, 2 | Fresh clone without `memory/` or `working-record/`, every provider, role and task | Run `read_manifest.py` build and validate on base and head | Base blocks on the own record; head builds and marks only own record and memory `absent: true` |
| T2 | 1, 2 | Scaffolded github and strict targets with both folders removed | Same as T1 | Same as T1 |
| T3 | 1, 2 | Every role, task, session state and single trigger | Compare outcomes with absent and with seeded files | No outcome differs |
| T4 | 2 | Worker creates the absent files and rebuilds | Create files, validate the old manifest, rebuild from its request | Old manifest blocks; attest refuses absent entries; rebuild succeeds |
| T5 | 1, 2 | Each role's spawn reads carry the creation rule or a pointer to it | Inspect the sources each manifest lists | Present for all six roles |
| T6 | 2 | Memory header shapes for two-tier, single-file and archive files | Read the `agent-memory` and `working-record` rules | A header shape is named for each file |
| T7 | 3 | End-of-session write step and exemption | Read role instructions, `po-core`, Common Bootstrap, diff | Every role keeps a write step; Stage 4 and clean single-session exemptions unchanged |
| T8 | 4 | Another role's absent record, own archive, dangling links, directory at the file path, missing adapter | Adversarial builds | All block; build creates no file |
| T9 | 5 | Working Record cap | Diff and read the cap rule in skills, rules, templates | Unchanged at 10,000 characters |
| T10 | 6 | `changes.json`, `CHANGELOG.md`, pre-PR gates, CI | Read entries, run gates, check CI on head | Entries present; all exit 0 |
| T11 | Regression | New tests against the base helper | Mutation check | New absent-file tests fail |

## Known edge cases

- A regular file where the `working-record/` or `memory/` folder should be is marked absent, not blocked.
- Init seed headers (`# QA Working_Record`, `No entries yet.`) differ from the creation headers.

## Not covered

- A live agent of each role creating its files on a fresh checkout.
- Windows.
