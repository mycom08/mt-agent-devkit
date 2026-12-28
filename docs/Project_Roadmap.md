# Project Roadmap

**Readers:** Product Owner, Business Analyst, orchestrator. Implementers do not read this file; it is not part of Project Priming.
**Owner:** Product Owner
**Last updated:** 2026-12-28

One line per topic, linking to the topic's own roadmap or umbrella issue. Never list stories here; a topic's story list lives in its own roadmap. No dates. A topic moves bucket when its state changes, and a new topic is added when work on it starts.

## Now

- UX foundation: project UX standard, feature design docs and pipeline enforcement for UI stories — [#233](https://github.com/mycom08/mt-agent-devkit/issues/233)

## Next

## Later

- Stage-specific Developer and Common read profiles (on hold): profiles, manifest routing and efficiency comparison — [#263](https://github.com/mycom08/mt-agent-devkit/issues/263)
- Harness efficiency and process backlog: Developer token waste, refinement and review gates, retro-sourced fixes — [open enhancement issues](https://github.com/mycom08/mt-agent-devkit/issues?q=is%3Aopen+label%3Aenhancement)
- Parallel execution and efficiency benchmark (FIX-02) — [#218](https://github.com/mycom08/mt-agent-devkit/issues/218)
- Cross-tool dispatch and native-run telemetry accuracy — [#225](https://github.com/mycom08/mt-agent-devkit/issues/225), [#228](https://github.com/mycom08/mt-agent-devkit/issues/228)

## Done

- Harness simplification follow-ups (sprint 19): the four deferred prompt audit findings fixed and one command for pipeline bookkeeping and telemetry; released in v0.1.62 with a fix for the story total duration; run live with Claude in GitHub mode, not with Antigravity, Codex or strict mode; before/after comparison done in [#426](https://github.com/mycom08/mt-agent-devkit/issues/426) — [#424](https://github.com/mycom08/mt-agent-devkit/issues/424), [#425](https://github.com/mycom08/mt-agent-devkit/issues/425)
- Harness structure review: an inventory of pipeline stages, gates and rules with their reasons, and five experiment plans; no experiment was approved, and follow-ups are filed — [#415](https://github.com/mycom08/mt-agent-devkit/issues/415), [#424](https://github.com/mycom08/mt-agent-devkit/issues/424), [#425](https://github.com/mycom08/mt-agent-devkit/issues/425)
- Prompt audit fixes (sprint 18): one owner per role action, orchestrator-only merges, test documents that keep the approval, safer cleanup and stale facts, and no version history in loaded files; all 17 findings were decided in [#414](https://github.com/mycom08/mt-agent-devkit/issues/414) — [#93](https://github.com/mycom08/mt-agent-devkit/issues/93), [#273](https://github.com/mycom08/mt-agent-devkit/issues/273), [#416](https://github.com/mycom08/mt-agent-devkit/issues/416), [#175](https://github.com/mycom08/mt-agent-devkit/issues/175)
- Planning quality, agent cost and visibility (sprint 17): implementation plan template and skill, a refinement plan gate behind the `implementation_plan` setting, Haiku routing for approved small plans, agent tool limits, post-sync audit, project status reports and a quieter hook notice; not run live: the refinement plan stage and Haiku routing — [sprint-17 issues](https://github.com/mycom08/mt-agent-devkit/issues?q=label%3Asprint-17)
- Sprint-state and process fixes (sprint 16): shared sprint-state checks, a planned-story status, project-set sprint capacity, GitHub post and commit enforcement hooks and missing agent records; smoke tested on the testbed with Claude in GitHub mode, with the hooks not verified in native Antigravity or on Windows — [sprint-16 issues](https://github.com/mycom08/mt-agent-devkit/issues?q=label%3Asprint-16), [#385](https://github.com/mycom08/mt-agent-devkit/issues/385)
- Analyze Requirements workflow for target projects: intake to approved specs, ADRs, roadmap, design and backlog stories; accepted on a partial real run, with PDF or Word input, strict mode, resume, open topics, correction rounds and blocked documents not verified — [#244](https://github.com/mycom08/mt-agent-devkit/issues/244)
- Workflow test-run fixes (sprint 15): branch preflight judges the base by paths, the retro completion helper follows the installed runtime binding, and installed commands need no repository placeholder — [#372](https://github.com/mycom08/mt-agent-devkit/issues/372), [#371](https://github.com/mycom08/mt-agent-devkit/issues/371), [#370](https://github.com/mycom08/mt-agent-devkit/issues/370)
- Project-owned model and effort override (sprint 13): `agent_models` in `project_settings.json` overrides model and effort per role or policy, pinned per run and preserved by sync — [#322](https://github.com/mycom08/mt-agent-devkit/issues/322)
- Release metadata trim (sprint 13): `changes.json` keeps only the snapshot and the newest three released versions; legacy stamps from 0.1.51 still migrate and the coverage validator checks are retired — [#345](https://github.com/mycom08/mt-agent-devkit/issues/345), [#346](https://github.com/mycom08/mt-agent-devkit/issues/346), [#347](https://github.com/mycom08/mt-agent-devkit/issues/347)
- Role skills, remaining roles (sprint 12): Technical Lead and QA rules became `tl-*` and `qa-*` skills, shipped to targets, with the legacy rules files retired — [docs/feature/role-skills/](feature/role-skills/)
- Project roadmap and sprint-end docs sync (sprint 11): a planner-only status doc replaces the Priming status text, and a sprint-end check keeps roadmaps and entrypoints current — [#238](https://github.com/mycom08/mt-agent-devkit/issues/238), [#283](https://github.com/mycom08/mt-agent-devkit/issues/283)
- Role skills (sprint 10): Developer rules became `dev-*` and shared common skills, internally and in targets — [docs/feature/role-skills/](feature/role-skills/)
- Multi-provider harness: shared `.mt-agent-devkit/` harness with Claude, Antigravity and Codex adapters and the Phase 2 bundle — [docs/feature/multi-provider-harness/](feature/multi-provider-harness/)
