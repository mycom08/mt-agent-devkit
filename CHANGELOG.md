# Changelog

All notable changes to mt-agent-devkit are documented here.

## Contribution Convention

Version headings use exactly one format: `## [x.y.z] - Unreleased` while the
version is in progress, and `## [x.y.z] - YYYY-MM-DD` once it is released.

The implementer adds their bullets under the current `- Unreleased` heading as
part of their own PR. **The version number is never edited by hand** — the
`release` workflow (`.github/workflows/release.yml`) stamps the release date,
opens the next `- Unreleased` section, and advances `VERSION`.

Use the following subsections:

- **Changes** — new features, enhancements, refactors, documentation, CI/tooling
- **Bug Fixes** — defect corrections and hotfixes

Entry format: `- [ST-XXXXXX] Short description of the change.` One line, plain
language, describing the overall change — no story description and no
implementation-detail narrative. Retro/enhancement-sourced entries use their
own tag (e.g. `[Retro #52]`, `[Enhancement #55]`) in place of a story ID.

---

## [0.1.63] - Unreleased

### Changes

### Bug Fixes

---

## [0.1.62] - 2026-12-28

### Changes

- [ST-000425] One `stage_transition.py` command records and checks every pipeline stage; telemetry times with no evidence are stored as unavailable.
- [ST-000414] Recorded the verdict, decision and follow-up issue for all 17 prompt audit findings (devkit docs only; nothing shipped changes).
- [ST-000175] Rules and priming files now carry only their current version, and pipeline and story rules no longer carry past-incident notes.
- [ST-000415] Listed the structural parts of the harness with a proposal for each, and planned the experiments that would test simplifying them (devkit docs only; nothing shipped changes).
- [ST-000424] Agents re-load a skill only when it changed or left context, role agents write a Working Record only for unfinished work or to clear a recorded entry, the Product Owner reads one Common rules file at story closure, and agents are no longer asked to estimate their own token use; after upgrading, run `sync devkit` and start a new session.

### Bug Fixes

- [ST-000429] The story total telemetry row now spans the whole story, or marks its times unavailable, and the run duration no longer counts it on top of its stages.
- [ST-000093] Rules and skills now agree on who ticks AC, sets status labels and merges: only the orchestrator merges, and a hotfix is reviewed and tested before its merge.
- [ST-000273] A QA test scenario document committed after approval no longer forces a re-review unless the reviewer asks to see it (`Test-Doc-Review` line).
- [ST-000416] Sprint and Refine Sprint cleanup now delete only their own temporary files, and stale facts in the workflow guide, rules, `workflow help` and entry files are corrected.

---

## [0.1.61] - 2026-12-12

### Changes

- [ST-000398] Session start, install and sync no longer report the `commit-msg` hook when the project manages its own hooks; real failures are still reported.
- [ST-000393] Claude role agents no longer load the Artifact tool, nor the `claude-artifacts` MCP tools (read, list and comment included) where artifacts ship that way (PO and BA also drop NotebookEdit); change a role's limit with `agent_tools` in `project_settings.json`, then run `sync devkit` and start a new session.
- [ST-000394] `sync devkit` now ends by offering an independent read-only audit that reports findings by severity and origin, fixes nothing, and files upstream problems only if you agree.
- [ST-000392] Ask for "report project status" (or "daily status", "status report" and similar) to get a read-only report of the sprint, work in flight, problems, roadmap progress and one suggested next action; after upgrading, run `sync devkit` and start a new session.
- [ST-000404] New `story-implementation-plan` skill and Story Implementation Plan template for writing, reviewing and building from a plan; after upgrading, run `sync devkit` and start a new session.
- [ST-000275] New `implementation_plan` setting (default `false`) adds a refinement stage where each story's implementer writes an implementation plan that the Technical Lead and QA review; a story names its plan and becomes ready only once the plan is approved; after upgrading, run `sync devkit` and start a new session.
- [ST-000338] An implementing Developer now runs on Haiku only for a story whose approved plan is `small` tier and within its size limits, falling back after two stalls, and plans must name shared-rule ownership, run equivalence claims and add checkpoints for very large files; after upgrading, run `sync devkit` and start a new session.

### Bug Fixes

---

## [0.1.60] - 2026-11-30

### Changes

- [ST-000368] Add `status:open` for planned, not yet refined stories; after upgrading, run the one-off migration in the Workflow Guide, which relabels only after you confirm.
- [ST-000335] Sprint-state checks moved into a shared `sprint-status` skill used by Plan Sprint, Refine Sprint, Analyze Requirements, `po-plan-sprint` and `dev-refine`; this repo's Refine Sprint now picks the sprint like the shipped one.
- [ST-000379] Plan Sprint checks sprint-label rules before planning, reports violations and asks before continuing.
- [ST-000336] Sprint capacity is now the `sprint_capacity` setting in the project-owned `.mt-agent-devkit/project_settings.json` (default 60). A project that overrode capacity in a workflow or skill loses that text on sync: set the value in the settings file.
- [ST-000257] Add a pre-tool hook for Claude and Antigravity that blocks or warns on GitHub comments breaking the comment rules; after upgrading, run `sync devkit` a second time to finish installing the hook; if the first run stops on your own `.agents/hooks.json`, pass its exact current text as that path's adaptation, then run both syncs.
- [ST-000377] Add one standard PR-create form and a hook check on story branches that denies a wrong title, a body without `Closes`/`Refs` or a body it cannot read.
- [ST-000378] Add a git `commit-msg` hook that checks commit headers and story footers (strict mode: `story/` branches) for every commit in a clone; install, sync and Claude session start add it without changing git configuration or replacing an existing hook; after upgrading, run the second sync or start a new session to get it.

### Bug Fixes

- [ST-000281] Agents now create their own missing Working Record and memory files, and a fresh checkout no longer blocks a story spawn on them.

---

## [0.1.59] - 2026-11-26

### Changes

- [Docs] Add the workflow test guide for the private testbed and point agents to it.
- [ST-000361] `plan sprint` and `continue sprint` now remind about open analysis topics, ask for an answer and run the correction round when it is safe.
- [ST-000353] Apply Retros and Audit Agent Files now work on the active templates, rebuild the bundle and record changes correctly.
- [ST-000249] `analyze requirements` now merges its docs PR, creates backlog and open-topic stories and runs correction rounds.
- [ST-000245] Add shared formats for requirement specs, ADRs with mandatory NFRs, test documents and gate verdicts.
- [ST-000246] Add the `analyze requirements` target workflow (intake to PO-approved specs) and retire the devkit's standalone `analyze` triggers; Analyst runs only inside `build software`.
- [ST-000247] Extend `analyze requirements` with PO-approved ADRs and roadmap and TL/PO-approved test strategy and designs.
- [ST-000248] Add a PO-approved feature UI/UX design step to `analyze requirements` for features with screens, built on the project UX standard or the shipped one.
- [ST-000234] Add blank UX quality standard and feature design doc templates, the promotion rule and a "UX Quality Standard" document index row.
- [Docs] Maintainer docs and skills name the Phase 2 templates as the active source and describe the current `changes.json` convention.

### Bug Fixes

- [ST-000370] Installed `gh` commands no longer need a repository placeholder; workflow start sets the default repository when there are several GitHub remotes and stops to ask when an existing default names another repository, and the bundle build rejects placeholders.
- [ST-000371] Retro completion and wait helpers accept the installed runtime folder as a relative or absolute path and name the accepted forms on rejection.
- [ST-000372] Branch preflight no longer blocks on an `Agent:` commit message; it judges runtime files by path, now including `agents/working/` memory, records, tmp and reports.
- [ST-000354] Plan Sprint and `po-plan-sprint` now stop on unfinished or already planned sprints, query the whole backlog and drop the GitHub mode Sprint Overview file.
- [ST-000334] In GitHub mode, Plan Sprint and Refine Sprint work from issues and labels without `Product_Backlog.md` or a feature `plan/` folder, so any feature, including an analysed one, can be planned by name.

---

## [0.1.58] - 2026-11-23

### Changes

- [ST-000328] The internal Technical Lead reads six `tl-*` skills (`tl-core`, `tl-design`, `tl-review`, `tl-answer`, `tl-implement`, `tl-anchor`) and the common skills through a point-of-use load map instead of its rules files; approval authority (merge gate, Reviewer Gate, design compliance) lives in `tl-review`, which requires `pr-review`. The internal `Technical_Lead_Rules_Bootstrap.md`, `Technical_Lead_Rules_Read_On_Demand.md` and `Story_Standard_TL.md` are deleted with their wrappers and ledgered as retired, and `validate_retired_citations.py` rejects citations of them internally (installed targets keep them until ST-000329). `read_manifest.py` no longer needs a `standard` row to order a skill-based bootstrap. Read measurement: `docs/feature/role-skills/TL_Skills_Measurement.md`.
- [ST-000329] Ship the six `tl-*` skills to target projects as shared canonical skills with per-provider discovery wrappers, slim the target Technical Lead instructions to a skill load map, and route target TL manifests (review, question, implementation, anchoring and design standards) through `tl-core` and the `tl-*` skills. `init project` and `sync devkit` deliver the skills; the old TL rules files still install, unused, until their retirement (ST-000330).
- [ST-000330] Retire the old Technical Lead rules files (`Technical_Lead_Rules_Bootstrap.md`, `Technical_Lead_Rules_Read_On_Demand.md`, `Story_Standard_TL.md`) in target projects: each retires behind the `tl-*` skills that own its rules, sync deletes a stock receipt-based copy on its own, legacy 0.1.48-0.1.50 installs keep the manual reviewed resolution, and a customised copy stops sync until you port it into the replacing skill and resolve it. The target `tl-review` skill now also requires a non-zero test count and skips domain-specific NFR design questions on CI/workflow stories, and `tl-implement` carries the TL-only `BREAKING CHANGE:` commit footer. Sync between sprints, since a session resumed mid-sprint may still hold the old rules.
- [ST-000331] The internal QA reads five `qa-*` skills (`qa-core`, `qa-validate`, `qa-testing`, `qa-regression`, `qa-hotfix`) and the common skills through a point-of-use load map instead of its rules files; the QA hotfix rule is QA-only and notes that the Developer's fix follows `dev-hotfix`. The internal `QA_Rules_Bootstrap.md`, `QA_Rules_Read_On_Demand.md` and `Story_Standard_QA.md` are deleted with their wrappers and ledgered as retired, and `validate_retired_citations.py` rejects citations of them internally (installed targets keep them until ST-000332). Read measurement: `docs/feature/role-skills/QA_Skills_Measurement.md`.
- [ST-000332] Ship the five `qa-*` skills to target projects as shared canonical skills with per-provider discovery wrappers, slim the target QA instructions to a skill load map, and route target QA manifests (validation, regression check, post-Done bug and implementer tasks) through `qa-core` and the `qa-*` skills. `init project` and `sync devkit` deliver the skills; the old QA rules files still install, unused, until their retirement (ST-000333).
- [ST-000333] Retire the old QA rules files (`QA_Rules_Bootstrap.md`, `QA_Rules_Read_On_Demand.md`, `Story_Standard_QA.md`) in target projects: each retires behind the `qa-*` skills that own its rules, sync deletes a stock receipt-based copy on its own, legacy 0.1.48-0.1.50 installs keep the manual reviewed resolution, and a customised copy stops sync until you port it into the replacing skill and resolve it. Sync between sprints, since a session resumed mid-sprint may still hold the old rules.
- [ST-000345] A legacy install stamped with any plain `X.Y.Z` version from 0.1.51 up still migrates to the shared layout when its bridge files match the current bridge; the bundle no longer derives the recognized versions from `changes.json`.
- [ST-000346] The templates validator no longer requires every template to appear in `changes.json` history or every listed path to exist, so old `changes.json` versions can be removed; its format and deployment manifest checks stay, with fixtures fed through `--changes-json` and `--manifest-root`.
- [ST-000347] `changes.json` now keeps only the new snapshot plus the newest three released versions: `open_next_snapshot.py` drops older entries on each release, the file was trimmed once, and the Phase 2 rules footers cite `CHANGELOG.md` for change history. A legacy sync client more than three releases behind falls back to the documented full scan.
- [ST-000322] A project can set the model and effort per agent role or model policy in `.mt-agent-devkit/project_settings.json` under `agent_models`: `project_settings.py agent_models` resolves the override (role over policy per field), the orchestrator pins it at workflow start with the precedence user instruction, role, policy, adapter policy, workflow default, and each adapter states the fallback; `sync devkit` and `update project` leave the block unchanged.
### Bug Fixes

---

## [0.1.57] - 2026-11-10

### Changes

- [ST-000238] Add a planner-only `docs/Project_Roadmap.md` (Now / Next / Later / Done, named owner) that replaces the Priming status text: Stage 4 closure, `plan sprint` and `create stories` update it, and this repo gets its own. `sync devkit` delivers the updated workflows and a stock roadmap only when absent; an existing roadmap, Priming or Document_Index is never overwritten.
- [ST-000283] Add a sprint-end Docs Sync step after Memory Pruning that checks the project roadmap, feature READMEs and entrypoint overview status and `**Devkit version:**` against the sprint's issues, and report-only for `context/` files. The root `Agent File Integrity` paragraph permits exactly those two outside-block entrypoint edits.
- [DEVKIT] Claude Developer implementation and peer review now run on the default model and effort (Sonnet, runtime default effort) instead of Opus / medium.

### Bug Fixes

- [ST-000321] `wait_work.py ci` no longer aborts on the "Upgrade to GitHub Pro" 403 from the protection and rules lookups on Free-plan private repos: it waits on runs and checks with required names from `--required-check` and from any lookup that answered, and GitHub errors now name their class (authentication, rate limit, feature unavailable, permission).

---

## [0.1.56] - 2026-11-04

### Changes

- [ST-000304] Add a shared comment skill that owns the comment standard and Commenter gate for every role; role rules keep only their role-specific notes.
- [ST-000303] Inline PO work loads each PO skill right before the action it governs, with numbered readiness and pre-post checks and one Working Record timing rule.
- [ST-000307] Add 17 internal common skills that own the shared how-to rules; the kept Common files now hold generated copies checked by the new `generate_common_blocks.py`, which replaces `generate_security_blocks.py`.
- [ST-000308] TL, QA, UI/UX and BA rules and the PO skills point to the common skills instead of keeping their own copies, and `context/Document_Index.md` is the single document path list; TL (and BA) as implementer now run the stricter `pre-pr-gate`, so harness, template and rules changes are no longer exempt as docs-only.
- [ST-000309] The internal Developer reads six `dev-*` skills and the common skills through a point-of-use load map instead of its rules files: `read_manifest.py` gains per-role `common` and `bootstrap` overrides and `role_sources` (skill lists, full coverage, deduplication), skips the Core capability route for skill-based roles and blocks with a reason on missing entries. The internal `Developer_Rules_Bootstrap.md`, `Developer_Rules_Read_On_Demand.md`, `Story_Standard_Dev.md` and `Clean_Code_Rules.md` are deleted and their citations rejected; target projects are unchanged.
- [ST-000310] Target projects receive the common and Developer skills (every one except the internal-only `change-metadata`) as Phase 2 templates with a wrapper per provider, and the target Developer reads them through the same load map: the Phase 2 Common rule templates now hold generated copies of the Phase 2 skills, and target-layout `common`, `bootstrap` and `role_sources` overrides route every Developer task and trigger to the skills. The old Developer rules templates still ship, unused, until ST-000311.
- [ST-000312] In target projects the TL, QA, UI/UX and BA rules, the PO skills and the Story Standard point to the shipped common skills instead of restating them, `Document_Index.md` is the single document path list, and their read routes load those skills; TL (and BA) as implementer now run the stricter `pre-pr-gate`, so docs and config changes are no longer exempt, and TL review reads `clean-code` instead of `Clean_Code_Rules.md`.
- [ST-000311] Retire the old Developer rules files (`Developer_Rules_Bootstrap.md`, `Developer_Rules_Read_On_Demand.md`, `Story_Standard_Dev.md`) and `Clean_Code_Rules.md` in target projects: each retires behind the skills that own its rules, sync deletes a stock receipt-based copy on its own, legacy 0.1.48-0.1.50 installs keep the manual reviewed resolution, and a customised copy stops sync until you port it into the replacing skill and resolve it. Sync between sprints, since a session resumed mid-sprint may still hold the old rules.

### Bug Fixes

---

## [0.1.55] - 2026-11-02

### Changes

- [ST-000287] Add the shared agent-security skill with generated Common copies, provider discovery wrappers and an orchestrator load at workflow start.
- [ST-000288] Replace the devkit's internal PO rules files with ten `po-*` skills loaded per PO activity, with internal-only PO routing to `po-core`, a `po_validation` task and a retired-citation validator; target projects keep the current PO files.
- [ST-000289] Ship the ten `po-*` skills to target projects as shared canonical skills with per-provider discovery wrappers, slim the target PO instructions, and route target PO manifests (including `po_validation`) through `po-core`; the old PO rules files still install, unused, until their retirement.
- [ST-000290] Retire the old PO rules files (`Product_Owner_Rules_Bootstrap.md`, `Product_Owner_Rules_Read_On_Demand.md`, `Story_Standard_PO.md`) in target projects: sync deletes a stock receipt-based copy on its own, legacy 0.1.48-0.1.50 installs keep the manual reviewed resolution, and a customised copy stops sync until you port the customization into the replacing `po-*` skill and resolve it. Sync between sprints, since a session resumed mid-sprint may still hold the old rules.
- [ST-000291] Add the `po_execution: subagent | orchestrator` project setting in `.mt-agent-devkit/project_settings.json` (init creates it with `subagent`, sync never overwrites it; absent or unrecognised values resolve to `subagent`), pinned as `PO Execution:` in the pipeline state, with the contracts that let the orchestrator act as PO: `Story_Standard.md` acceptance and scope-split wording, PO record and memory ownership, and the `orchestrator_inline` telemetry session mode. Opting in means one actor merges and records acceptance; the evidence producer stays independent and scope changes go to the user.
- [ST-000292] Orchestrator mode for `po_execution`: the orchestrator runs Create Stories, Refine Sprint Stages 2 and 4, PO consultation answers, behavioral Stage 4 closure and next-story promotion inline with the `po-*` skills; Plan Sprint and Stage 3 with QA as the implementer always spawn a PO; any defer, split or AC body edit after Stage 1 escalates to the user; `telemetry.py compare` compares the modes through per-story orchestrator-plus-worker totals and reports missing data as unmeasured. `subagent` mode is unchanged.

### Bug Fixes

---

## [0.1.54] - 2026-10-27

### Changes

- [ST-000264] Load Common capabilities on observable triggers while preserving safety, coverage and unverified-provider compatibility.
- [Enhancement #272] Bound internal Codex worker context and story recovery; persist read receipts through canonical manifest rebuilding.

### Bug Fixes

- [ST-000262] Read UTF-8 project entrypoints and receipts reliably in Windows version notices.
- [Fix] Run the version-notice hook and `wait_work.sh` with `python3` or `python`, so a project deployed on Windows also works on Linux.

---

## [0.1.53] - 2026-10-13


- [ST-000253] Create retrospectives only for observed exceptions or reusable lessons; validate role completion metadata and preserve history through zero/mixed sprint aggregation.
- [ST-000215] Require per-AC PASS/FAIL/NOT VERIFIED evidence before merge or acceptance; approved tracked splits require renewed QA on revised scope.
### Changes

- [ST-000254] Validate explicit story-worker read manifests with canonical routing, returned-coverage resume provenance and bounded trigger additions.

- [ST-000217] Add provider-aware bounded CI and local verification waits with exact-head evidence and launch-once logs; preserve complete no-run evidence at window expiry.

- [ST-000252] Capture validated telemetry boundaries and measure resumed stages without counting earlier session usage.
- [ST-000184] Deduplicate Developer mandatory reads and route conditional story guidance.

### Bug Fixes

---

## [0.1.52] - 2026-10-10

### Changes

### Bug Fixes

- [ST-000242] Repair bridge-stamped legacy migration, provider variant review and relative targets.

---

## [0.1.51] - 2026-10-09

- [ST-000226] Align PO closure: read the common bootstrap in full and skip Working Record reads/writes in shared and distributed instructions.

### Added
- [ST-000221] Shared target harness distribution with selected provider adapters, explicit customization review, immutable release acquisition, transactional deployment receipts and recoverable migration journals. Legacy sync bridges isolate the new payload; release remains gated on separate provider compliance followups.

### Changes

- [ST-000220] Consolidated internal agent rules and workflows under one shared owner with explicit Claude, Antigravity and Codex adapters.

### Bug Fixes

- [ST-000227] Route role standards, adapters and retros explicitly; require native file reads before shell context loading.

- [ST-000221] Preserve reviewed customizations across updates, enforce bridge review and provider routing, support POSIX locks without procfs, and retain deployment metadata across releases.
- [ST-000221] Preserve Antigravity legacy version-hook targets during migration, validate the authoritative shared template corpus, and document future adaptation review requirements.

---

## [0.1.50] - 2026-10-06

- [ST-000211] Install branch preflight consistently across both surfaces and document safe legacy runtime-state and story-base migration without deleting local knowledge or rewriting history.

### Changes

- [Enhancement #207] Added privacy-safe, versioned agent-stage telemetry collection and aggregation.

### Bug Fixes

- [Fix] Replaced numeric mandatory-section ranges in full-read bootstrap instructions and added validator protection against their return.
- [Fix] Added verified-base branch preflight and kept agent runtime state out of product history.
- [Enhancement #211] Corrected telemetry output-token totals when streamed events report partial usage.
- [Fix #211] Enabled installed Claude Code workflows to collect stage usage from saved subagent transcripts by agent ID.

---

## [0.1.49] - 2026-09-08

### Changes

- [Cleanup] Trimmed the Developer instruction file, which every Developer spawn reads in full, from 5,630 to 2,393 bytes. The Refine Sprint Task procedure moved to `Developer_Rules_Read_On_Demand.md` §14 behind a one-line trigger pointer and a routing-table row; the pointer-only Project Memory and Working Record sections were removed, with the memory-archive path and its never-read-at-spawn warning folded into the Pre-Work Checklist table. Retrieval mechanics, working-record format, retention and cap were already carried by `Agent_Common_Read_On_Demand.md` §8 and `Agent_Common_Bootstrap.md` §1/§5.
- [Cleanup] Trimmed the Product Owner instruction file, which every PO spawn reads in full, from 9,915 to 2,869 bytes, catching the distributable templates up to the boundary already validated on the devkit's own team. The Story Closure, Refine Sprint, and Plan Next Sprint task procedures moved to new `Product_Owner_Rules_Read_On_Demand.md` §1–§3 behind one-line trigger pointers; the pointer-only Project Memory section was removed, folding its one unique detail (PO records `## Stored Facts` only) into the Pre-Work Checklist table's Memory row. Former §1 (Roadmap Story Drain) and §2 (Story Creation Template) renumbered to §4/§5, with `Product_Owner_Rules_Bootstrap.md` §13's routing table and `Story_Standard_PO.md`'s citation updated to match.
- [Fix] `validate-templates.yml` now also triggers on `scripts/**` and on itself, so a PR that edits only the gate script or the gate workflow still runs the gate instead of reporting no checks at all.
- [ST-000148] Removed manual version bumping from the agent corpus. `apply retros`, `audit agent files`, the TL and PO rules, the project priming files, the orchestrator instructions and the README now point at `VERSION` and the `release` workflow that owns it; agents fold their changes into the current `-SNAPSHOT` key in `changes.json` and never edit a version number.
- [ST-000145] The Merge Procedure's CI-check gate now distinguishes checks-passing, checks-failing/pending, and zero-checks-reported at the PR head, and never treats the last as equivalent to passing: a `[skip ci]` head commit resolves against the most recent commit with a real run, and a PR whose whole diff never touched a CI-eligible path resolves to an explicit, recorded no-run outcome instead of silence. Adds an Approval-scope gate that diffs the file set at reviewer sign-off against the file set at merge, so agent bookkeeping commits (memory/retro/test-scenario) can land after approval without invalidating it, while any other post-approval change forces a fresh review. Both gates require the merge decision to be recorded on the PR.
- [Cleanup] The `read-section` skill now ships a bundled `scripts/read_section.sh`: given a file plus a marker-regex and target-regex, it prints the section by line number and errors out instead of guessing when the target-regex is ambiguous. `SKILL.md` was trimmed to call the script directly, removing the hand-computed grep/sed line-range arithmetic that caused a measured over-read when the marker was narrowed to the target's own shape. `sync devkit`, `update project`, and the `-ui-prototype` scaffold set now fetch/expect the script alongside `SKILL.md`.

### Bug Fixes

- [Fix] `check_devkit_version.sh` extracts the devkit source URL with POSIX `sed` instead of `grep -oP`. PCRE mode is refused under a non-UTF-8 locale and is absent from BSD grep (macOS), and the failure left the version check silently inert rather than reporting an error.
- [Fix] `refine prototype` resolves its scaffold fetch tag from the devkit's release-tag list and falls back to the highest tag when the installed version has no tag of its own. Release tags begin at `v0.1.48`, so pinning to `v{DEVKIT_VERSION}` would have 404'd every fetch for any project installed at an earlier version.
- [Fix] Reference-link entries in `Document_Index.md` and `Project_Priming_Read_On_Demand.md` no longer present `/main` as the raw content base; the base is derived at use time and pinned to a release tag.

---

## [0.1.48] - 2026-09-04

### Changes

- [ST-000146] Added a manually-triggered `release` workflow backed by a root `VERSION` file holding `x.y.z-SNAPSHOT` during development: it validates the snapshot, tag and CHANGELOG section, stamps and tags the release, and bumps main forward to the next snapshot. `CHANGELOG.md` now uses a single `## [x.y.z] - Unreleased | YYYY-MM-DD` heading format, `changes.json`'s in-progress key carries the `-SNAPSHOT` suffix, and `validate_templates.py` accepts it.
- [ST-000146] The release workflow now pushes with `RELEASE_TOKEN` only when that secret exists and falls back to the built-in `GITHUB_TOKEN` otherwise, so a release can be cut with no secret configured while `main` is unprotected.
- [ST-000147] `sync devkit` now follows released tags instead of `main`: `**Devkit source:**` holds the canonical repository URL, the latest version is resolved from the highest `vX.Y.Z` tag via `git ls-remote` (never the rate-limited GitHub REST API), and every file fetch is pinned to that tag so the reported version and the delivered content come from the same commit.
- [ST-000144] Developer rules now require build-dependent behaviour to be verified against a production build rather than a dev server, require the repo's own aggregate local-CI command to be run before opening a PR (or the gates run in CI order when none exists), and state that a short-circuiting gate voids every downstream gate result.

## [0.1.46] - 2026-08-28

### Changes

- [Enhancement] Renamed `Orchestrator_Guide.md` to `orchestrator_instructions.md` so the orchestrator reference follows the same naming convention as the six agent instruction files, renamed the three source templates to `Orchestrator_Instructions*_template.md`, and added a one-time deletion of the leftover `Orchestrator_Guide.md` to `sync devkit` / `update project`.
- [Enhancement] Renamed the repo-root template family (`Orchestrator*_template.md` -> `Repo_Root*_template.md`, `Project_Orchestrator*_template.md` -> `Project_Root*_template.md`) since "Orchestrator" named a role, not the repo-root file, and collided with `orchestrator_instructions.md`; renamed the `{{ORCHESTRATOR_FILE}}` placeholder to `{{ROOT_FILE}}` to match.

## [0.1.45] - 2026-08-28

### Bug Fixes

- [ST-000138] Fixed the Developer role's condensed "Refine Sprint Task" steps (working rules and both Claude/Antigravity instruction templates) to match `Refine_Sprint_Workflow.md`'s authoritative Stage 1 steps: added the step-positioning check, required an explicit cleared-note comment instead of silence on a clear story, and corrected a comment-format citation to `Story_Standard_Dev.md`.
- [ST-000144] Ignored `.antigravity/` runtime files (working records, token-trace logs) the same way `.claude/` ones already were, and untracked the 12 files that had been committed by mistake.
- [ST-000136] Fixed `Developer_Rules_Bootstrap_template.md`, `UI_UX_Designer_Rules_template.md`, and `Technical_Lead_Rules_Bootstrap_template.md` to agree with the rest of the corpus that PO, not QA, ticks Acceptance Criteria at story closure, across the Claude and Antigravity template surfaces.

### Changes

- [Enhancement] Unified Claude and Antigravity templates into a single source of truth. Removed .antigravity/agents/templates and parameterized framework-specific terms (CLAUDE.md, .claude, Claude Code) with {{ORCHESTRATOR_FILE}}, {{AGENT_DIR_PREFIX}}, and {{AGENT_CLI_NAME}}. Renamed CLAUDE_... orchestrator templates to Orchestrator_....

- [ST-000140] Made the memory-file and Working-Record character caps project-configurable via `**Memory file cap:**` / `**Working record cap:**` fields in `CLAUDE.md` (defaults unchanged: 10,000 / 4,000), replacing the literal numbers in `Agent_Common_Bootstrap_template.md`, `Agent_Common_Read_On_Demand_template.md`, `Retro_Rules_template.md`, `Project_Priming_template.md`, and `Shared_Pipeline_Stages_Shared_template.md`'s Stage 5 enforcement check — across the Claude and Antigravity template surfaces — so a local override in `CLAUDE.md` (which `sync devkit` already merges rather than overwrites) survives every sync instead of being silently re-imposed by the next overwrite-synced rules file.
- [ST-000139] Made `gh project create` optional for single-repo (monolith) Build Software builds via a new up-front GitHub Project Consultation, gated by a `Project Board Preference` state-file field; multi-repo (Path B) builds still create a Project board unconditionally.
- [ST-000137] Centralized "Shell Command Rules — Permissions and Tool Choice" into `Agent_Common_Bootstrap.md` §6 (and its template pair, Claude + Antigravity), removing the near-identical §15 restatement from all five `Story_Standard_<role>` role views (working tree and both template surfaces) and repointing every external citation.
- [ST-000124] Added the missing `Story_Standard_UIUX.md` role view (and its distributable template pair, Claude + Antigravity) so UI/UX Designer reads a lean role-scoped file instead of the full `Story_Standard.md` master on every spawn; repointed `UI_UX_Designer_Rules_Bootstrap.md`, `UI_UX_Designer_Rules_template.md`, and the `Refine_Prototype_Workflow_Shared_template.md` lean-3-role scaffold list accordingly.
- [ST-000135] Ported the two-tier memory pattern (live index + archive, fetched only on a keyword match) already validated on the devkit's own team into the distributable `templates/` tree for Developer, QA, and Technical Lead roles, across the Claude and Antigravity template surfaces.
- [ST-000134] Trimmed `Story_Standard_Dev_template.md`, `Story_Standard_TL_template.md`, `Story_Standard_QA_template.md`, and `Story_Standard_PO_template.md` to match the boundary already validated on the devkit's own team, folding relocated scenario-conditional content into each role's existing `*_Rules_Read_On_Demand_template.md` across the Claude and Antigravity template surfaces.
- [ST-000133] Split `Developer_Rules_template.md`, `Technical_Lead_Rules_template.md`, `QA_Rules_template.md`, and `Product_Owner_Rules_template.md` into bootstrap/on-demand tier pairs across the Claude and Antigravity template surfaces, mirroring the boundary already validated on the devkit's own team.
- [ST-000132] Split `Agent_Common_template.md` into a bootstrap tier and an on-demand tier across the Claude and Antigravity template surfaces, mirroring the boundary already validated on the devkit's own team.
- [ST-000113] Fixed `Story_Standard_Dev_template.md` to agree with the master `Story_Standard_template.md` that TL, not QA or Developer, sets `status:testing`.
- [Enhancement #142] Fixed the `read-section` skill's sub-section citation recipe, which could silently over-read to end of file.
- [ST-000044] Piloted a two-tier memory (live index + archive) for the devkit's own Developer/QA/Technical Lead roles.
- [ST-000044] Generalized the `read-section` skill to support non-numbered heading citations.
- [ST-000043] Split orchestrator-only content out of `CLAUDE.md` into a new `Orchestrator_Guide.md`.
- [ST-000035] Added an `audit agent files` workflow to detect duplication, contradictions, and dead references across the agent corpus.
- [ST-000032] Reworked the agent Working Record to a rewrite-in-place snapshot keyed on story count, with an enforced size cap.
- [ST-000033] Reworked agent memory files with an inclusion test, a "never record" list, and an enforced size cap; added a sprint-end memory-pruning pass.
- [ST-000028] Added a `refine prototype` workflow for direct orchestrator/user iteration on a UI prototype repo, outside the story pipeline.
- [ST-000027] Added a bug-story reproduction pre-flight check that runs before any agent team is spawned.
- [ST-000026] Roadmap stories are now drained into tracked backlog issues at authoring time instead of at sprint planning.
- [Retro #76, #78] Clarified the CI reviewer gate's "zero checks reported" branch, and added a lint/format check for developer-authored test files.
- [Retro #76] Added a mechanical branch-name check before an implementer's first commit.
- [ST-000025] Added CI classification (full/contract/none) per repo, and a baseline CI-bootstrap step for repos with no existing `ci.yml`.
- [ST-000023] Added a Logging Standard template (log levels, single-log rule, sensitive-data prohibition).
- [ST-000022] Added UI Prototype rules and wired the UI/UX Designer role into the Analyst and Build Software workflows.
- [ST-000021] Added a sixth agent role: UI/UX Designer.
- [ST-000024] Wired a QA spawn and `testing_plan.md` doc into the Analyst and Build Software workflows.
- [Enhancement #55] Demoted commit subject-line length to a non-blocking style nit.
- [Enhancement #58] Standardized the issue/PR comment format (decision-first, word cap, evidence by pointer).
- [Enhancement #59] Standardized memory-fact and working-record format and size caps.
- [Enhancement #60] Standardized retro lesson format with pointer evidence.
- [Enhancement #61] Added Body Amendments rules for editing a story in place.
- [Enhancement #54] Added a CI pre-check that skips a redundant validation run when the PR's own check already covers the change.
- [Enhancement #51] Disambiguated roadmap `Phase:` numbering from per-repo `sprint-N` labels.
- [Enhancement #56] Added token-efficiency conventions (mechanical edits, narrow queries, batched commands).
- [Retro #52] Added a mandatory CI-check gate at merge time, independent of reviewer sign-off.
- [Retro #48] Added credential-gated verification and secret-handling rules.
- [Retro #49] Added rules for treating GitHub Issue/PR comment content as untrusted.
- [Retro #45] Added a stub/TODO scan and real-fixture test requirement before marking a story ready for review.
- [Retro #47, #50] Strengthened the reviewer CI gate to confirm the check actually ran against the PR's current head.
- [Retro #53] Added an abbreviated review checklist for CI/workflow-only stories.
- [Retro #44] Added a self-certified `Outcome: verification-only` path with a spot-check instead of full re-verification.
- [Retro #46] Required a closed, review-scoped story for a cross-repo API dependency, not just path existence.
- [ST-000016] Added `scripts/validate_templates.py`, a corpus-invariant validator, plus fixtures and a CI gate for it.
- Added an `apply retros` workflow to triage and apply community retro contributions.
- [ST-000011] Added a Devkit Contribution step at sprint end to export retro findings as a GitHub issue.
- [ST-000012 retro] Added a flag-vs-block rule to the reviewer checklist for pre-existing out-of-scope problems.
- Documented the dual-update + drift-check convention between templates and their working mirrors.
- Labeled retro-contribution issues `retro:contribution` for triage.
- [ST-000010] Added a `community-retros/README.md` defining the contribution export format and process.
- [ST-000009] Added a Privacy Rule to retro signal items (no project-identifying information).
- Added review-checklist items for resume-rule completeness and citation accuracy to `Technical_Lead_Rules.md`.
- Added a GitHub-mode rule to post closure comments separately from `gh issue close --comment` so they aren't silently dropped.
- [Enhancement #51] Renamed roadmap "Sprint N" units to "Phase N" to avoid confusion with per-repo sprint labels.

### Bug Fixes

- [ST-000044] Added a shared `read-section` skill so agents can extract a cited section without reading the whole file (issue #127).
- [ST-000038] Added a Commenter gate enforcing the issue-comment word-count cap, and tightened comment-writing rules (one topic per comment, no pasted transcripts, no restating body edits).
- [ST-000036] Fixed three broken/stale cross-references found by the first real audit pass, and logged two rule contradictions for user resolution.
- Fixed `QA_Rules.md` incorrectly stating QA ticks Acceptance Criteria and sets `status:done` — both are Product Owner responsibilities (#77).
- Fixed a stale reference in `Sync_Devkit_Workflow_template.md` pointing at a devkit-internal step never deployed to target projects.
- Fixed a conflict between two Technical Lead rules on when to flag scope-creep answers to the Product Owner.
- Fixed the Stage 0 implementer-routing table missing a UI/UX Designer row (#75).
- Added `[skip ci]` to memory/docs-only commits so they stop triggering CI unnecessarily.
- Fixed generated `ci.yml` files to path-filter non-code pushes.
- [ST-000015] Fixed the workflow-source glob to include all split workflow files.
- [ST-000015] Fixed Stage 4/5 pipeline-state writes to happen at stage completion, not stage entry.
- [ST-000014] Fixed the non-feature GitHub-mode sprint-detection query, the retro-contribution fallback instructions, an undefined workflow trigger, stale document paths, and two stale internal references.
- [ST-000013] Fixed commit-message and story-file rules to be mode-gated (GitHub vs. strict).
- [ST-000012] Fixed several Story Standard/QA/TL role-ownership inconsistencies (who ticks AC, who owns `status:testing`, Assignee vs. `**Assigned:**`).

---

## [0.1.7] - 2026-06-26

### Changes

- [Enhancement] Unified Claude and Antigravity templates into a single source of truth. Removed .antigravity/agents/templates and parameterized framework-specific terms (CLAUDE.md, .claude, Claude Code) with {{ORCHESTRATOR_FILE}}, {{AGENT_DIR_PREFIX}}, and {{AGENT_CLI_NAME}}. Renamed CLAUDE_... orchestrator templates to Orchestrator_....

- [ST-000007] Wired per-workflow model assignments (opus/sonnet/haiku) into all agent spawn calls.

---

## [0.1.5] - 2026-06-23

### Changes

- [Enhancement] Unified Claude and Antigravity templates into a single source of truth. Removed .antigravity/agents/templates and parameterized framework-specific terms (CLAUDE.md, .claude, Claude Code) with {{ORCHESTRATOR_FILE}}, {{AGENT_DIR_PREFIX}}, and {{AGENT_CLI_NAME}}. Renamed CLAUDE_... orchestrator templates to Orchestrator_....

- [ST-000006] Split mixed templates into GitHub-mode and strict-mode variants with shared content extracted.

---

## [0.1.2] - 2026-06-17

### Changes

- [Enhancement] Unified Claude and Antigravity templates into a single source of truth. Removed .antigravity/agents/templates and parameterized framework-specific terms (CLAUDE.md, .claude, Claude Code) with {{ORCHESTRATOR_FILE}}, {{AGENT_DIR_PREFIX}}, and {{AGENT_CLI_NAME}}. Renamed CLAUDE_... orchestrator templates to Orchestrator_....

- Added an AC-synchronization rule requiring the Product Owner to update the story body before `status:ready`.
- Added a stale-content check and mid-implementation consultation procedure for the Developer role.

---

## [0.1.1] - 2026-06-17

### Changes

- [Enhancement] Unified Claude and Antigravity templates into a single source of truth. Removed .antigravity/agents/templates and parameterized framework-specific terms (CLAUDE.md, .claude, Claude Code) with {{ORCHESTRATOR_FILE}}, {{AGENT_DIR_PREFIX}}, and {{AGENT_CLI_NAME}}. Renamed CLAUDE_... orchestrator templates to Orchestrator_....

- [ST-000005] Added `changes.json` entries for new deployable templates and bumped `version.txt`.
- [ST-000003] Added inline repo scaffolding and doc-copy stages to `build software`.
- [ST-000004] Added the project-orchestrator `CLAUDE.md` template and Phase 2 workflow for multi-repo `build software` setups.
- [ST-000002] Added the initial `build software <idea>` workflow (analysis, repo planning, doc splitting).
