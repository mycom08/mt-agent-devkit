# Document Index — {{PROJECT_NAME}}

Quick lookup for all project documents and external references. This is the single document path list: `Project_Priming.md §6` points here, and placement rules live in the `project-docs` skill. Update this file whenever a document is added, moved, or removed; a story's test scenario document needs no row of its own.

---

## Internal Project Documents

### Business & Product

| Document | Path |
|---|---|
| Business Requirements | `docs/requirements/Business_Requirements.md` |
| Project Roadmap | `docs/Project_Roadmap.md` |
| Implementation Roadmap | `docs/plan/Implementation_Roadmap.md` |
| Product Backlog (strict mode only) | `docs/plan/Product_Backlog.md` |

### Technical

| Document | Path |
|---|---|
| Technical Analysis | `docs/technical/Technical_Analysis.md` |
| Architecture Overview | `docs/technical/Architecture.md` |
| Development Standards | `docs/wiki/Development_Standards.md` |
| UX Quality Standard | not registered |
| Code Review Checklist | `docs/wiki/Code_Review_Checklist.md` |
| Testing Guidelines | `docs/wiki/Testing_Guidelines.md` |

### API Specification

| Document | Path |
|---|---|
| API Spec | `docs/api/{project-api-spec}.yaml` *(or a repo reference)* |

### Sprint & Feature Docs

| Document | Path Pattern |
|---|---|
| Sprint Overviews (strict mode only) | `docs/sprints/Sprint_N_Overview.md` |
| Feature Docs | `docs/feature/<feature_name>/` |
| Feature: Technical Implementation | `docs/feature/<feature_name>/<Feature_Name>_Technical_Implementation.md` |
| Feature: Test Scenarios | `docs/feature/<feature_name>/test-scenarios/` (one file per story) |
| Feature: Test Scripts | `tests/feature/<feature_name>/scripts/` |
| Feature: Test Reports | `tests/feature/<feature_name>/report/` |
| Feature: Context Anchoring | `docs/feature/<feature_name>/questions/` |
| Story Implementation Plan | `docs/feature/<feature_name>/plan/ST-XXXXXX_Implementation_Plan.md` |
| Story Implementation Plan (no feature) | `docs/plan/ST-XXXXXX_Implementation_Plan.md` |

### Feature Analysis Docs

Written by the `analyze requirements` workflow and the feature stages that follow it.

| Document | Path Pattern |
|---|---|
| Product Brief | `docs/feature/<feature-slug>/Product_Brief.md` |
| Requirement Specs | `docs/feature/<feature-slug>/requirements/SPEC-001_<Name>.md` |
| Architecture Decision Records | `docs/feature/<feature-slug>/adr/ADR-001_<Decision>.md` |
| UI/UX Design | `docs/feature/<feature-slug>/ui-ux/<Feature_Name>_Design.md` |
| Feature Roadmap | `docs/feature/<feature-slug>/roadmap/Feature_Roadmap.md` |
| Test Strategy | `docs/feature/<feature-slug>/testing/Test_Strategy.md` |
| Test Designs | `docs/feature/<feature-slug>/testing/Test_Design_SPEC-001.md` |
| Temporary analysis files (not in Git) | `docs/feature/<feature-slug>/tmp/` |

---

## External References

| Resource | URL / Location |
|---|---|
| Project Wiki | *(add link if applicable)* |

---

## Agent Working Files

<!-- GitHub mode: stories are GitHub Issues — no local story MD files. -->
<!-- Strict mode: all agent docs are local and gitignored under {{AGENT_DIR_PREFIX}}/agents/. -->

| What | Path |
|---|---|
| Sprint Retro Summaries | `{{AGENT_DIR_PREFIX}}/agents/retros/sprint_N_summary.md` |

---

**Last Updated:** {{DATE}}
