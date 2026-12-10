# Audit Rules — Mode-Adaptation Drift Detection Spec

**Applies to:** the mode-adaptation drift check inside the audit offered as the last step of `sync devkit`.
**Scope:** only the model-merged files of **this sync**: every `create` or `replace` operation with `adapted: true`, across each plan this sync applied. Never a stock file, a `preserve` operation, a retired file or a planned file that was not applied.

This file defines **what counts as a finding** for a target-project scan. It is the injectable, detect-only counterpart of the devkit's own (devkit-internal) `Audit_Rules.md` — that file's Tier A classes (`D-n`/`RP-n`/`C-n`/`X-n`, cross-file dedup, canonical-block merging) do not apply here and are **not** part of this spec. A target-side scan has no access to `{{AGENT_DIR_PREFIX}}/agents/templates/` — target projects never receive that directory — so it cannot compare a written file against its source template, cannot propose a canonical merge target, and cannot tell duplication from intentional shared structure. This file exists to catch the **one finding class a target-side scan actually can detect with no template access**: damage introduced by the mode-adaptation step itself, visible from the written file's own internal content.

---

## 1. Why This Scan Is Report-Only, Always

Findings from this scan are never applied as edits by the audit — `## Agent File Integrity` in this project's `{{ROOT_FILE}}` marks `rules/`, `instructions/`, and `{{ROOT_FILE}}` itself as protected paths, writable only by `sync devkit`'s normal merge step (the one exception is the sprint-end Docs Sync step, which may correct two outside-block fields in `{{ROOT_FILE}}`). Findings go to the user; the workflow file says when an upstream problem may be filed against the devkit repository.

---

## 2. The Only Finding Class: `MA-n` (Mode-Adaptation Artifact)

A finding is a place in a scanned file where the content is only explicable as **incomplete or incorrect adaptation to this project's `**Mode:**`**, not a general writing-quality complaint. Four recognizable shapes, all filed under the same `MA-n` prefix:

| Shape | What it looks like |
|---|---|
| **Orphan heading** | A `#`/`##`/`###` heading whose entire body was mode-specific and got stripped, leaving the heading followed immediately by another heading, an empty line, or near-empty filler with no real instruction content. |
| **Dangling GitHub reference** | In a file written for `Mode: strict` — a surviving reference to `gh` CLI commands, `status:` issue labels, "GitHub Issue"/"GitHub PR" language, or GitHub Actions, that the strict-mode adaptation should have replaced with the local-file/`**Status:**`-field equivalent. |
| **Internal contradiction from partial strip** | The same file states two different procedures for the same subject (same actor, same artifact, same action) because only one branch of a `**GitHub mode:**` / `**Strict mode:**` conditional was removed during adaptation, leaving the other branch's instruction standing alone but now contradicted by a neighboring unconditional statement. |
| **Broken internal cross-reference** | A `§N` / `§Name` section-anchor citation, or a bare file-name reference, pointing at a heading or file that adaptation removed or renamed within the same written file or another file written in this same run. |

### Absolute exclusion

- **`<!-- audit:keep -->`** — any content marked with this comment is never flagged, under any circumstance. Checked before every other rule below.

### Explicitly out of scope

- **Anything not traceable to mode adaptation.** Generic prose quality, phrasing preferences, or content that would read the same regardless of `Mode: strict` vs `Mode: github` is never a finding — this scan is not a style pass.
- **Project-specific customizations.** Content this project's own agents wrote or edited (tech stack references, tooling commands, project conventions preserved by the merge step) is never flagged, even if it looks unusual — it is out of the devkit's control by design.
- **Anything already reachable through normal editing.** If a defect is something the project's own agents could and should fix as ordinary work (a typo, a stale internal doc link the agents maintain), it is not this scan's concern — this scan exists only for damage that traces back to the sync/update pipeline itself.

---

## 3. Report Format

One line per finding, inside the audit report and in its line format. Start the description with `MA-n` and name the shape (orphan heading / dangling GitHub reference / internal contradiction / broken cross-reference):

```
- <severity> | sync-introduced | <file>:<line-or-line-range> | MA-1: <one-clause description of the drift and its shape>
```

No drift is the expected, common case and adds no line.

**Reviewability over exhaustiveness.** When in doubt whether something is genuinely traceable to mode adaptation versus a general content judgment call, it is not a finding — a report padded with marginal items defeats the purpose of a cheap, rarely-triggered scan.

---

## Version

**Created:** 2026-07-31 (ST-000037) — injectable counterpart of the devkit-internal `Audit_Rules.md` (ST-000035), scoped down to the single finding class a template-blind, detect-only target-side scan can actually support.
**Updated:** 2026-12-10 (ST-000394) — drift check of the offered post-sync audit.
