# Agent Common Memory

Load on observed keyword match or durable fact write. Standing Checks and Keyword Index are bounded entry reads; failure activates Troubleshooting Facts. Legacy single-file memories retain full safe reads until explicit migration.

## 1. Project Memory

<!-- BEGIN GENERATED agent-memory part facts: edit .mt-agent-devkit/distribution/phase2/templates/skills/agent-memory/SKILL_template.md, then regenerate -->
**Purpose.** Memory stops a repeated mistake: a fix worked out, a convention the user asked for, a project-specific trick.

**Missing file:** a required read or write that finds your own memory absent creates it, never skips: `# <Role> Memory` with `## Stored Facts` (Dev, QA, TL: `## Standing Checks`, `## Keyword Index`, `## Troubleshooting Facts`; their archive: `# <Role> Memory Archive`, `## Stored Facts`). Never another role's.

Record **durable facts only** for future sessions (not task state or conversation context); update an existing fact rather than add a duplicate; keep entries short.

**Inclusion test** (before adding or keeping a line): *would losing it make someone repeat a mistake or re-derive something expensive?* If no, cut it.

**Never record:** anything recoverable from the story, PR diff or Working Record; history driving no future action; a fact whose premise expired; narrative of how one story was verified.

**Fact-writing rules:**

1. **Rule-first format.** Line 1 = the reusable rule/decision; evidence and context follow in 1–3 sentences. Soft cap **~100–120 words per fact**; never bury the rule in a multi-paragraph narrative.
2. **Corrections rewrite in place.** Edit a superseded fact to the current truth, keeping one `Corrected: <date> — <what changed>` line; never stack addenda under stale text.
3. **Prune on write, verified on schedule.** On adding a fact, merge or delete any fact it obsoletes; Sprint-End Memory Pruning in `Retro_Rules.md` catches broader staleness.
4. **Point, don't mirror.** If the substance lives in a committed doc or another role's session artifacts, store a one-line pointer plus your role-specific delta. Issue comments too (every downstream role re-reads them): cite a fact already in memory (`Developer_Memory.md` Fact N), never re-explain it (the Commenter gate in the `comment` skill).

**Enforced file-level cap:** the **`**Memory file cap:**`** value in this project's entrypoint (`CLAUDE.md` or `AGENTS.md`) (default **10,000** characters if absent), `wc -c`; `≤ 200 lines` is non-enforced guidance only.

**Format:** `## Stored Facts` uses this four-field shape for all six roles:

```md
## Stored Facts

### Fact N
- **Rule:** the reusable decision/convention (line 1, rule 1)
- **Applies when:** the trigger condition that makes an agent need this
- **Evidence:** one-line pointer — story ID, `file:section` (rule 4)
- **Expires when:** the premise whose failure makes this fact wrong
```

> **Dev, QA and TL use the two-tier variant below.**
<!-- END GENERATED agent-memory part facts -->

<!-- BEGIN GENERATED troubleshooting part format: edit .mt-agent-devkit/distribution/phase2/templates/skills/troubleshooting/SKILL_template.md, then regenerate -->
`## Troubleshooting Facts` keeps its own shape, distinct from `## Stored Facts`:

```md
## Troubleshooting Facts

### Fix N — <short label>
- **Problem:** Short label (e.g., "Docker sandbox fails to start")
- **Symptoms:** Exact error message or observable behavior
- **Root Cause:** Why it happened
- **Fix:** Exact commands/steps to resolve
- **Prevention:** What to check upfront to avoid this next time
```

> PO and BA record `## Stored Facts` only — the `## Troubleshooting Facts` section applies to roles that run tooling (Developer, Technical Lead, QA). The Stored Facts shape applies uniformly across all six roles; Troubleshooting Facts stays scoped to Dev/TL/QA.
<!-- END GENERATED troubleshooting part format -->

---

## 8. Two-Tier Memory (Developer, QA, Technical Lead only)

<!-- BEGIN GENERATED agent-memory part two-tier: edit .mt-agent-devkit/distribution/phase2/templates/skills/agent-memory/SKILL_template.md, then regenerate -->
Dev, QA and TL split `## Stored Facts` across two files:

- **`<Role>_Memory.md`** (live; bounded Standing Checks/Keyword Index reads at fresh or expired entry): **Standing Checks** — unconditional always-do actions (leave `*(none yet)*` if none qualify) — plus a **Keyword Index**: one line per fact, `### Fact N — <short title>` + a `Keywords:` line, no fact body. `## Troubleshooting Facts` stays here.
- **`<Role>_Memory_Archive.md`** (open only on a keyword match): full four-field bodies.

**Retrieval:** bounded read only, never the full archive — use the `read-section` skill (`.mt-agent-devkit/contracts/Read_Section.md`, heading marker `^### Fact `).

**Writing a fact:** append the body to the archive under the next number, then its index line — both files change together; an entry in only one is a defect. Never reuse or renumber; retire gaps.

**Caps:** the memory file cap also bounds the archive until a retention policy is settled.
<!-- END GENERATED agent-memory part two-tier -->

---

