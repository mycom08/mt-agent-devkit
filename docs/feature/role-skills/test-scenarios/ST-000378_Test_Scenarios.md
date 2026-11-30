# ST-000378 Test Scenarios

**Story:** ST-000378 - Commit-message hook
**Under test:** PR 388, head `6db993367c6a477653b55b5565794fca339b3442`
**Host:** Linux, `python3` only. Windows is out of scope.

Commits are made with real `git commit` in throwaway repositories. This clone's git configuration and installed hook are not touched. AC numbers follow the issue body revised 2026-11-30, counted top to bottom.

| ID | AC | Scenario | Expected |
|---|---|---|---|
| S1 | 1, 9 | Scratch install, GitHub and strict mode | `commit-msg` written to `.git/hooks/`, mode 755, outside the receipt; commits are checked |
| S2 | 9 | Upgrade from the previous release; a stale marked hook; the `commit-hook` command | Hook added or refreshed |
| S3 | 2 | GitHub headers: every type, scope optional, wrong type or shape; story branch footer present, missing, other ID; non-story branch; detached HEAD; 50 and 51 characters | Blocks per AC; length only warns |
| S4 | 3 | Strict: ST and external ID forms against matching and other branches; other branches; 60 and 61 characters; no type or footer | Blocks per AC; length only warns |
| S5 | 4 | No `[skip ci]`; merge, revert, fixup, squash, `Agent:`, `prototype adaptation:` in both modes, with real git commands where git writes the header | Pass |
| S6 | 5 | Existing hook, symlinked hook, `core.hooksPath` local and global | Left unchanged and reported |
| S7 | 6 | Configured session-start command: missing hook, second run, no repository; devkit clone and installed target | Installed and reported once |
| S8 | 7 | Git configuration before and after install, session start and commits | Identical |
| S9 | 8 | No Python, missing script, broken script, corrupt receipt; linked worktree | Commit passes when the hook cannot start; rules still apply in a worktree |
| S10 | 9 | Hook installed in this devkit clone against the engine's copy | Identical, executable |
| S11 | 10 | Test suite covers S1-S9; tests fail when a rule is removed | Pass at head, fail under mutation |
| S12 | 11 | `changes.json`, `CHANGELOG.md`, all pre-PR gates, CI at head | All exit 0 |
| S13 | Regression | Commit commands the devkit and its targets prescribe, fed to the hook | None blocked |

## Results at 6db9933 (2026-11-30)

- PASS: S1-S12 (all 11 AC).
- FAIL: S13. `Audit_Agent_Files_Workflow.md` Stage 4 step 8 prescribes `audit: apply <N> finding(s) ...`, which the hook blocks.
- Report: issue comment 7268151406. No sign-off; re-run S13 and the gates after the fix.
- Not verified: Windows and `run.ps1`, native provider session behaviour, a published-release sync. Upgrades were run from v0.1.59 with the local lifecycle and with the old installed engine.

## Re-check at 2d5e070 (2026-11-30)

| ID | AC | Scenario | Result |
|---|---|---|---|
| S13 | Regression | New audit header committed on an `audit/apply-` branch with the hook; old header; sweep of tracked files for other prescribed headers | PASS (new commits, old blocked, no other blocked header found) |
| S14 | 10 | `PrescribedMessages` test with the old audit header restored | PASS (it fails there) |
| S1-S12 | 1-11 | Probe matrix (245 checks), upgrade matrix, mutation check, gates (386 tests, 17 fixtures), CI | PASS |

- Signed off: issue comment 7268547429.
- Still not verified: Windows and `run.ps1`, native provider session behaviour, a published-release sync.
