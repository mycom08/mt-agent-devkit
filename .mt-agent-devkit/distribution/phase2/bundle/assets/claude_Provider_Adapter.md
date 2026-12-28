# Claude Target Harness Adapter

`CLAUDE.md` routes here after checking actual enabled capabilities. Role discovery
wrappers retain Claude frontmatter; load the canonical role body they name before
working. Shared requirements live under `.mt-agent-devkit/`.

## Lifecycle and models

Use the live runtime's verified `Agent`/`SendMessage` mappings. Record returned
`agentId` as the opaque shared `session_handle`. Reuse sessions for fix/review
feedback, respawning with the full fresh-start packet if missing or expired.
Confirm actual completion, rather than treating a delivered message as a verdict.
The worker ends its turn after a bounded final report.

Claude policy mappings: `implementation` sets no model or effort override, so the
Developer runs on its discovery default, sonnet with the runtime's default effort, for implementation and peer
review; `design-review` uses opus for TL architecture/review. `standard` uses
sonnet; `closure` uses haiku for PO closure. Only choose models the active runtime
actually exposes; no paid runtime is launched by this adapter's discovery check.

Implementer tier: a plan's tier `small` maps to haiku at high effort, one model and
effort pair used only when no explicit user instruction or `agent_models` entry set
the model; a higher source's effort still wins. `default` uses the `implementation`
policy. It applies to an implementing Developer only, never peer review or other
roles. A model this runtime does not expose, or an effort it rejects, falls back to
the `implementation` policy and is reported.

Project model overrides: when the orchestrator passes a resolved `agent_models`
override (role over policy, see `orchestrator_instructions.md`), it is the
owner's explicit selection, so the `Agent` tool receives its `model` and `effort`.
A model this runtime does not expose, or an unsupported `effort`, falls back to
the policy mapping above for that field and the fallback is reported. A fork
ignores the model, and a field the spawn tool cannot set per spawn keeps the
runtime default and is reported as not applied. Telemetry records the model
actually used, never the requested override.

## Tools, permissions, and CI waiting

Use native `Read` directly on original paths for mandatory full-file instruction/rule reads. Read this selected adapter in full before any `Bash` command, including context loading or discovery. Shell `cat`/`sed`/Python batches and a `Read` of their persisted output do not satisfy those file-read gates. Follow up truncated `Read` responses until successful full coverage is returned. Auto permission mode does not change this read order or substitute tools; keep its configured permission checks intact.

Always use Bash for all `gh` CLI calls. Never prepend `cd /path` to a command;
use the tool's working-directory setting. Claude's configured `Bash(gh issue *)`
and `Bash(gh pr *)` allow-list is provider-specific; check active permissions.
PowerShell treats backticks as escapes and can silently corrupt Markdown, while
.NET file methods can trigger permission prompts despite shell allow-lists.
Write multiline or backtick-containing bodies to temporary files through the
file-writing tool, pass `--body-file`, and clean the file after the call.
Never assume these permissions exist in another provider. Use the active command
tool's documented session/completion support for long CI commands. Check finished,
successful CI at the current PR head; pending or failure never advances the gate.
Do not assume a background wakeup unless the active runtime documents it.

## Telemetry

Record every stage with `stage_transition.py` (`Shared_Pipeline_Stages.md` →
**Stage transition command**) using `--provider claude` and the worker `agentId` as
the session handle. It finds the saved Claude subagent transcript without loading
raw content into the orchestrator, bounds a resumed stage between two boundaries
(`Shared_Pipeline_Stages.md` → **Bounded same-session resume**),
and records unavailable/null fields when usage cannot be proven. Keep the worker
`agentId` separate from native parent `session_id` checkpoint evidence. Both
boundaries stay within the provider-local runtime tmp directory. Runtime state and
legacy memory retention follow the shared contract.

## Provider-owned state paths

Load `.claude/harness/state-paths.json` through `provider_context.py`.
Pass its concrete `RUNTIME_ROOT`, `COMMAND_ROOT`, and `PROVIDER_ROOT` bindings
to every worker before any state read/write. Records, memory, retrospectives,
reports, temporary files and progress stay in this provider's existing paths.
Missing bindings block; never search other providers or runs for a substitute.
Run IDs identify telemetry/sessions; they do not relocate normal working state.
Disposable validation evidence may use separate provider-local run directories.

## Bounded CI and verification waits

When CI is pending in GitHub mode use `.mt-agent-devkit/contracts/Wait_Work.md`; long local checks use `.mt-agent-devkit/contracts/Local_Verify.md`. Invoke the shared wait helper with this provider and its concrete state-path bindings. Retain returned command/session identities and use only the active runtime's documented completion operations. Sequential bounded foreground waits are the fallback; unavailable command support blocks execution. Ending a worker turn is never a generic wakeup. Strict mode uses local verification and never GitHub. Revalidate exact-head evidence and approval scope after CI finishes. Mechanical installation does not certify native lifecycle behavior.

Target selection command: `python .mt-agent-devkit/scripts/provider_context.py --target . --tools <enabled-tools.json> --provider claude` (add `--capabilities <verified-runtime-manifests.json>` only for observed mappings). Target defaults use `.claude/agents`; preserve installed receipt bindings. Never use devkit `agents/working` paths for target state.
