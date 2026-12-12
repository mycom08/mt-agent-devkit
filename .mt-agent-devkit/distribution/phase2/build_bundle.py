#!/usr/bin/env python3
"""Build isolated target-layout prototype assets without editing legacy sources."""
from pathlib import Path
import argparse
import hashlib
import json
import re
import shutil
import tempfile
import subprocess

# Skills shipped as a shared canonical file plus per-provider discovery wrappers.
PO_SKILLS = ("po-core", "po-comment", "po-plan-docs", "po-write-story", "po-roadmap-drain",
             "po-plan-sprint", "po-answer-questions", "po-promote-ready", "po-verify-close", "po-validate-ac")
# Common and Developer skills (ST-000310); change-metadata is devkit-internal only.
COMMON_SKILLS = ("pre-work", "token-efficiency", "shell-rules", "working-record", "agent-memory", "troubleshooting",
                 "credential-gate", "retro", "retro-contribution", "handoff", "raise-question", "project-docs",
                 "git-workflow", "pre-pr-gate", "pr-review", "clean-code", "gate-verdict")
# Checks shared by workflows and role skills (ST-000335).
WORKFLOW_SKILLS = ("sprint-status", "project-status", "story-implementation-plan")
DEV_SKILLS = ("dev-core", "dev-implement", "dev-deliver", "dev-verify", "dev-refine", "dev-hotfix")
# Technical Lead skills (ST-000329); the TL rules templates were retired in ST-000330.
TL_SKILLS = ("tl-core", "tl-design", "tl-review", "tl-answer", "tl-implement", "tl-anchor")
# QA skills (ST-000332); the QA rules templates were retired in ST-000333.
QA_SKILLS = ("qa-core", "qa-validate", "qa-testing", "qa-regression", "qa-hotfix", "qa-test-docs")
SHARED_SKILLS = ("agent-security", "comment") + PO_SKILLS + COMMON_SKILLS + DEV_SKILLS + TL_SKILLS + QA_SKILLS + WORKFLOW_SKILLS
# Rules files whose templates left the bundle (ST-000290 PO, ST-000311 Developer, ST-000330 Technical Lead, ST-000333 QA).
# Each installed copy retires behind its own survivors, present in every plan: the
# shared canonical skill IDs that own its rules (never a provider-suffixed
# operation ID) plus the slim role instructions that load them.
# The shipped tool limit of each Claude role wrapper (a block list, so a tool the
# devkit does not name stays available). A project replaces it with `agent_tools`.
ROLE_DISALLOWED_TOOLS = {"developer": "Artifact", "technical_lead": "Artifact", "qa": "Artifact",
                         "product_owner": "Artifact, NotebookEdit", "business_analyst": "Artifact, NotebookEdit",
                         "ui_ux_designer": "Artifact"}
# Tool limit of the post-sync auditor, an anonymous subagent and not a role: an
# allow list, so no write or MCP tool reaches it. Its prompt is in the sync workflow.
SYNC_AUDITOR = ("---\nname: sync-auditor\ndescription: Read-only check after sync devkit, spawned only by that workflow\n"
                "tools: Read, Grep, Glob, Bash\nmodel: sonnet\n---\n\nFollow the prompt you were given. Change nothing.\n")


def survivors(skills, instructions=None):
    return tuple("skills/" + name for name in skills) + ((instructions,) if instructions else ())


PO_SURVIVORS = survivors(PO_SKILLS, "instructions/product_owner_instructions.md")
DEV_INSTRUCTIONS = "instructions/developer_instructions.md"
TL_INSTRUCTIONS = "instructions/technical_lead_instructions.md"
QA_INSTRUCTIONS = "instructions/qa_instructions.md"
RETIRED_SURVIVORS = {
    "Product_Owner_Rules_Bootstrap.md": PO_SURVIVORS,
    "Product_Owner_Rules_Read_On_Demand.md": PO_SURVIVORS,
    "Story_Standard_PO.md": PO_SURVIVORS,
    "Developer_Rules_Bootstrap.md": survivors(("dev-core", "dev-implement", "dev-deliver", "raise-question", "clean-code", "pre-pr-gate",
                                               "credential-gate", "dev-verify", "git-workflow", "working-record"), DEV_INSTRUCTIONS),
    "Developer_Rules_Read_On_Demand.md": survivors(("raise-question", "project-docs", "pr-review", "dev-hotfix", "dev-refine", "comment",
                                                    "dev-verify"), DEV_INSTRUCTIONS),
    "Story_Standard_Dev.md": survivors(("dev-core", "dev-implement", "dev-hotfix", "comment", "pre-pr-gate", "pr-review"), DEV_INSTRUCTIONS),
    "Clean_Code_Rules.md": survivors(("clean-code",)),
    "Technical_Lead_Rules_Bootstrap.md": survivors(("tl-core", "tl-design", "tl-review", "tl-implement", "tl-anchor", "pr-review", "git-workflow", "pre-pr-gate",
                                                    "raise-question", "working-record", "project-docs", "comment", "handoff", "troubleshooting"), TL_INSTRUCTIONS),
    "Technical_Lead_Rules_Read_On_Demand.md": survivors(("tl-implement", "tl-anchor", "tl-review", "tl-answer", "pr-review", "git-workflow", "pre-pr-gate"), TL_INSTRUCTIONS),
    "Story_Standard_TL.md": survivors(("tl-core", "tl-implement", "tl-review", "tl-answer", "comment", "pr-review"), TL_INSTRUCTIONS),
    "QA_Rules_Bootstrap.md": survivors(("qa-core", "qa-validate", "qa-testing", "qa-regression", "project-docs", "comment", "pre-pr-gate",
                                        "raise-question", "working-record", "handoff", "troubleshooting"), QA_INSTRUCTIONS),
    "QA_Rules_Read_On_Demand.md": survivors(("qa-hotfix", "pre-pr-gate", "raise-question"), QA_INSTRUCTIONS),
    "Story_Standard_QA.md": survivors(("qa-core", "qa-validate", "qa-hotfix", "comment"), QA_INSTRUCTIONS),
}
RETIRED_RULES = tuple(RETIRED_SURVIVORS)
# Defaults written once into a target's project-owned settings file.
PROJECT_SETTINGS_DEFAULTS = {"po_execution": "subagent", "sprint_capacity": 60, "implementation_plan": False}
# The comment hook (check_gh_posts.py). Claude runs hooks from any directory, so
# its path is anchored; Antigravity runs them from `.agents/`. `|| exit 0` keeps a
# hook that cannot start from blocking every shell command.
def hook_command(root, provider):
    script = '"' + root + '/.mt-agent-devkit/scripts/check_gh_posts.py" ' + provider
    return "python3 " + script + " || python " + script + " || exit 0"


def pre_tool_use(matcher, command):
    return [{"matcher": matcher, "hooks": [{"type": "command", "command": command, "timeout": 10}]}]


CLAUDE_PRE_TOOL_USE = pre_tool_use("Bash|PowerShell", hook_command("$CLAUDE_PROJECT_DIR", "claude"))
ANTIGRAVITY_HOOKS = {"mt-agent-devkit-gh-posts": {"PreToolUse": pre_tool_use("run_command", hook_command("..", "antigravity"))}}
# The installer substitutes no repository name, so an agent would run it literally.
REPOSITORY_PLACEHOLDER = re.compile(r"\{(github-org|repo-name)\}")
INSTRUCTION_FOLDERS = ("/rules/", "/skills/", "/workflows/", "/instructions/")


def neutral(text):
    text = text.replace("{{AGENT_DIR_PREFIX}}/agents/templates/", ".claude/agents/templates/")
    for folder in ("memory", "working-record", "retros", "tmp", "internal", "docs"):
        text = text.replace("{{AGENT_DIR_PREFIX}}/agents/" + folder, "{RUNTIME_ROOT}/" + folder)
        text = text.replace(".claude/agents/" + folder, "{RUNTIME_ROOT}/" + folder)
    for folder in ("rules", "workflows", "context", "instructions", "scripts"):
        text = text.replace("{{AGENT_DIR_PREFIX}}/agents/" + folder, ".mt-agent-devkit/" + folder)
    text = re.sub(r"\{\{AGENT_DIR_PREFIX\}\}/agents/([a-z_]+_instructions\.md)", r".mt-agent-devkit/instructions/\1", text)
    text = text.replace("{{AGENT_DIR_PREFIX}}/agents/orchestrator_instructions.md", ".mt-agent-devkit/instructions/orchestrator_instructions.md")
    text = text.replace("{{AGENT_DIR_PREFIX}}/agents/", "{RUNTIME_ROOT}/")
    text = text.replace("{{AGENT_DIR_PREFIX}}", "{PROVIDER_ROOT}")
    text = text.replace("{PROVIDER_ROOT}/skills/read-section/", ".mt-agent-devkit/contracts/Read_Section.md").replace(".claude/skills/read-section/", ".mt-agent-devkit/contracts/Read_Section.md")
    # Generated-block markers name the Phase 2 skill template; a target's owner is the installed skill.
    text = re.sub(r"\.mt-agent-devkit/distribution/phase2/templates/skills/([a-z0-9-]+)/SKILL_template\.md", r".mt-agent-devkit/skills/\1/SKILL.md", text)
    text = text.replace("{{ROOT_FILE}}", "{ENTRYPOINT}").replace("{{AGENT_CLI_NAME}}", "selected provider")
    # Generation examples contain project inputs resolved by their own workflow,
    # rather than installation tokens. Keep them explicit as runtime inputs.
    text = re.sub(r"\{\{(PROJECT_NAME|PROJECT_DESCRIPTION|DEVKIT_SOURCE_URL|DEVKIT_VERSION)\}\}", r"{\1}", text)
    text = text.replace("`SendMessage`", "the selected adapter's resume operation").replace("SendMessage", "the selected adapter's resume operation").replace("agentId", "session_handle")
    text = text.replace("new `Agent` call", "the selected adapter's spawn operation")
    text = text.replace("Agent memory, rules, working records, and context live under `{RUNTIME_ROOT}/`.", "Shared rules, instructions and context live under `.mt-agent-devkit/`; memory and working records remain under `{RUNTIME_ROOT}/`.")
    text = text.replace("`{RUNTIME_ROOT}/*_instructions.md`", "`.mt-agent-devkit/instructions/`")
    text = re.sub(r"## 6\. Shell Command Rules.*?(?=\n## (?:[0-9]+[a-z]?\.|Version))", "## 6. Shell Command Rules — Permissions and Tool Choice\n\nBefore the first command, read the selected provider adapter from the worker packet in full with the native file-reading tool when available (Claude: `Read`), directly on its original path. Shell batches and persisted output do not substitute. Without a native file reader, the adapter read itself is the only preparatory shell exception; follow its sanctioned mechanism before other commands. Follow its actual shell/tool/permission/completion procedure; another provider's allow-list never applies. Use temporary body files for multiline GitHub text and remove them after completion. Missing adapter/bindings block state access.\n\n---\n", text, flags=re.S)
    text = re.sub(r"\*\*model: (sonnet|opus|haiku)\*\*", lambda m: "**policy: " + {"sonnet": "standard", "opus": "design-review", "haiku": "closure"}[m[1]] + "**", text)
    lines = []
    for line in text.splitlines():
        if "For a fresh Claude Code `Agent` result" in line:
            line = "- Collect sanitized stage telemetry through the selected provider adapter; unavailable usage remains null. Do not estimate usage or import another provider's transcripts."
        lines.append(line)
    return "\n".join(lines) + "\n"


def reject_repository_placeholders(destination, assets, files):
    paths = {item["id"]: destination / item["path"] for item in assets}
    leaked = sorted({item["destination"] for item in files
                     if any(folder in item["destination"] for folder in INSTRUCTION_FOLDERS)
                     and any(REPOSITORY_PLACEHOLDER.search(paths[source].read_text(encoding="utf-8"))
                             for source in item["sources"])})
    if leaked:
        raise ValueError("repository placeholder in installed files: " + ", ".join(leaked))


def build(root, destination):
    root, destination = Path(root), Path(destination)
    implementation = root / ".mt-agent-devkit/distribution/phase2"
    destination.mkdir(parents=True, exist_ok=True)
    assets, files = [], []

    def asset(identifier, content, kind="template"):
        # Distribution text bytes are canonical UTF-8/LF so checked-in blob
        # bytes and release hashes agree across Windows and Linux checkouts.
        content = ("\n".join(line.rstrip() for line in content.decode("utf-8-sig").replace("\r\n", "\n").splitlines()) + "\n").encode("utf-8")
        path = "assets/" + identifier.replace(":", "_").replace("/", "_")
        (destination / path).parent.mkdir(parents=True, exist_ok=True)
        (destination / path).write_bytes(content)
        assets.append({"id": identifier, "path": path, "sha256": hashlib.sha256(content).hexdigest(), "bytes": len(content), "kind": kind})
        return identifier

    def entry(identifier, source_ids, target, profiles=("repo",), owner="shared", ownership="managed", renderer="copy", modes=("github", "strict"), providers=("claude", "antigravity", "codex"), phase="content", required=True):
        files.append({"id": identifier, "sources": source_ids, "destination": target, "owner": owner, "ownership": ownership, "profiles": list(profiles), "modes": list(modes), "providers": list(providers), "renderer": renderer, "legacy_paths": [], "phase": phase, "required": required})

    templates = implementation / "templates"
    # Bridge stamps reflect the newest release, not the surviving legacy layout.
    # Exact rendered bridge identities are part of the hash-authenticated bundle.
    bridges = {}
    for provider, cli, entrypoint in (("claude", "Claude Code", "CLAUDE.md"), ("antigravity", "Antigravity", "AGENTS.md")):
        bridges[provider] = {}
        for name in ("Sync_Devkit_Workflow", "Sync_Devkit_Project_Workflow"):
            source = root / ".claude/agents/templates/workflows" / (name + "_template.md")
            content = source.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
            for token, value in (("AGENT_DIR_PREFIX", "." + provider), ("ROOT_FILE", entrypoint), ("AGENT_CLI_NAME", cli)):
                content = content.replace("{{" + token + "}}", value)
            bridges[provider]["workflows/" + name + ".md"] = [hashlib.sha256(content.encode()).hexdigest()]
    asset("bridge_provenance.json", (json.dumps({"bridges": bridges}, indent=2) + "\n").encode(), "contract")
    for folder in ("rules", "instructions"):
        for source in sorted((templates / folder).glob("*_template.md")):
            name = source.name.replace("_template", "")
            identifier = folder + "/" + name
            content = neutral(source.read_text(encoding="utf-8-sig"))
            if name == "Agent_Common_Bootstrap.md":
                content = content.replace("## 1. Pre-Work Sequence", "## 1. Pre-Work Sequence\n\nBefore state access require concrete selected PROVIDER_ROOT, RUNTIME_ROOT and COMMAND_ROOT plus adapter path. Missing or foreign bindings block; never search another provider's records.")
            if folder == "instructions":
                content += "\nBefore state access, require the selected adapter path and concrete PROVIDER_ROOT/RUNTIME_ROOT/COMMAND_ROOT from the orchestrator packet. Never discover another provider's state.\n"
            aid = asset(identifier, content.encode())
            entry(identifier, [aid], ".mt-agent-devkit/" + identifier, ownership="project_adapted" if folder == "instructions" else "managed")
    # Shared skills: one canonical shared-owner file plus a thin discovery wrapper
    # per selected provider (frontmatter and a single pointer to the canonical).
    for skill_name in SHARED_SKILLS:
        content = (templates / "skills" / skill_name / "SKILL_template.md").read_text(encoding="utf-8-sig")
        canonical = ".mt-agent-devkit/skills/" + skill_name + "/SKILL.md"
        aid = asset("skills/" + skill_name, content.encode())
        entry("skills/" + skill_name, [aid], canonical)
        frontmatter = re.match(r"---\n.*?\n---\n", content.replace("\r\n", "\n"), re.S).group(0)
        wrapper = frontmatter + "\nRead `" + canonical + "` in full before acting; it is the only owner of this skill's rules.\n"
        for provider in ("claude", "antigravity", "codex"):
            aid = asset(provider + "/skill/" + skill_name, wrapper.encode(), "adapter")
            entry(provider + "/skill/" + skill_name, [aid], "." + provider + "/skills/" + skill_name + "/SKILL.md", owner="selected_provider", providers=(provider,), phase="discovery")
    for source in sorted((templates / "shared/workflows").glob("*_Shared_template.md")):
        name = source.name.replace("_Shared_template", "")
        common = asset("workflow_shared/" + name, neutral(source.read_text(encoding="utf-8-sig")).encode())
        for mode in ("github", "strict"):
            variant = templates / mode / "workflows" / name.replace(".md", "_template.md")
            aid = asset("workflow_" + mode + "/" + name, neutral(variant.read_text(encoding="utf-8-sig")).encode())
            entry("workflow_" + mode + "/" + name, [common, aid], ".mt-agent-devkit/workflows/" + name, modes=(mode,), renderer="shared_mode")
    # Provider selection is mandatory even when the entrypoint is hand-adapted.
    selection = "Before workflow state writes or spawning, read `.mt-agent-devkit/contracts/Provider_Contract.md`. Run `python .mt-agent-devkit/scripts/provider_context.py --target . --tools <enabled-tools.json>` with actual enabled tool identities and an explicit provider declaration when needed. Load exactly the returned adapter (`<selected-provider>/harness/Provider_Adapter.md`) and pass provider, adapter, concrete PROVIDER_ROOT/RUNTIME_ROOT/COMMAND_ROOT, run/story identity and stage context to every worker. Missing/ambiguous capabilities block workflows; neutral priming remains available."
    common = asset("orchestrator_shared", (neutral((templates / "shared/orchestrator_instructions_shared_template.md").read_text(encoding="utf-8-sig")).replace("# Orchestrator Instructions", "# Orchestrator Instructions\n\n" + selection)).encode())
    for mode in ("github", "strict"):
        aid = asset("orchestrator_" + mode, neutral((templates / mode / "orchestrator_instructions_template.md").read_text(encoding="utf-8-sig")).encode())
        entry("orchestrator_" + mode, [common, aid], ".mt-agent-devkit/instructions/orchestrator_instructions.md", renderer="shared_mode", modes=(mode,))
    for source in sorted((templates / "scripts").iterdir()):
        if source.is_file():
            content = source.read_bytes()
            if source.name == "check_devkit_version.sh":
                content = b'#!/usr/bin/env bash\npython3 "$(dirname -- "$0")/version_notice.py"\n'
            elif source.name == "check_devkit_version.ps1":
                content = b"& python (Join-Path $PSScriptRoot 'version_notice.py')\n"
            elif source.name == "branch_preflight.py":
                text = content.decode("utf-8-sig").replace("RUNTIME_PREFIXES = (", "RUNTIME_PREFIXES = (\n" + "".join('    \".codex/agents/' + folder + '/\",\n' for folder in ("memory", "working-record", "retros", "tmp", "internal")))
                content = text.encode()
            aid = asset("scripts/" + source.name, content, "script")
            entry("scripts/" + source.name, [aid], ".mt-agent-devkit/scripts/" + source.name, profiles=("repo", "project_root"))
    # Repo/root adaptive inputs are exclusive; existing project content is preserved.
    for profile, source in (("repo", "context/Project_Priming_template.md"), ("project_root", "context/Project_Root_Priming_template.md")):
        aid = asset("priming_" + profile, neutral((templates / source).read_text(encoding="utf-8-sig")).encode())
        entry("priming_" + profile, [aid], ".mt-agent-devkit/context/Project_Priming.md", profiles=(profile,), ownership="project_owned", renderer="approved_adaptation")
    index = asset("document_index", neutral((templates / "context/Document_Index_template.md").read_text(encoding="utf-8-sig")).encode())
    entry("document_index", [index], ".mt-agent-devkit/context/Document_Index.md", ownership="project_owned", renderer="approved_adaptation")
    # Blank UX document templates (ST-000234). The project's own standard, copied
    # from the first one, is project-owned and never listed in the manifest.
    for name in ("UX_Quality_Standard", "Feature_Design"):
        identifier = "templates/ux/" + name + ".md"
        aid = asset(identifier, neutral((templates / "ux" / (name + "_template.md")).read_text(encoding="utf-8-sig")).encode())
        entry(identifier, [aid], ".mt-agent-devkit/" + identifier)
    # Story Implementation Plan template (ST-000404), installed like the UX templates.
    identifier = "templates/plan/Story_Implementation_Plan.md"
    aid = asset(identifier, neutral((templates / "plan" / "Story_Implementation_Plan_template.md").read_text(encoding="utf-8-sig")).encode())
    entry(identifier, [aid], ".mt-agent-devkit/" + identifier)
    # Project roadmap (ST-000238): stock file created only when absent; an existing roadmap is never overwritten.
    # create_if_absent writes bytes verbatim, so the template carries no {{TOKENS}}.
    roadmap = asset("project_roadmap", (templates / "context/Project_Roadmap_template.md").read_bytes())
    entry("project_roadmap", [roadmap], "docs/Project_Roadmap.md", ownership="project_owned", renderer="create_if_absent")
    for name in ("Build_Software_Project_Workflow", "Sync_Devkit_Project_Workflow"):
        source = implementation / "Sync_Devkit_Workflow_template.md" if name.startswith("Sync") else templates / "workflows" / (name + "_template.md")
        aid = asset(name, neutral(source.read_text(encoding="utf-8-sig")).encode())
        entry(name, [aid], ".mt-agent-devkit/workflows/" + name + ".md", profiles=("project_root",))
    for profile in ("repo", "project_root"):
        content = "## Shared Agent Harness\n\n**Mode:** {{MODE}}\n\nCanonical project context: `.mt-agent-devkit/context/Project_Priming.md`. Read it at session start.\n\n" + selection + "\n\nShared instructions, rules and workflows belong to `.mt-agent-devkit/`; provider-local memory and records remain at the selected RUNTIME_ROOT. Preserve project sections and role roster customizations outside this managed block.\n\n## Agent File Integrity\n\nShared instructions, rules, skills, workflows, context, adapters and discovery configuration are read-only during sprint work. Only explicitly requested sync/update deployment may change this infrastructure. Report needed upstream fixes rather than editing the installed harness during a story. Each role may access only its own memory and working record at the concrete selected runtime root. The one exception is the sprint-end Docs Sync step, which may edit this entrypoint outside the managed block to correct a stale overview status sentence and a stale `**Devkit version:**` field.\n\nIndependent implementation, TL review, QA and PO gates remain mandatory. In GitHub mode post verdicts with `gh pr comment`, never self-approve with `gh pr review --approve`. In strict mode use local story/review records and avoid GitHub mutations.\n"
        if profile == "repo":
            content += '\nWhen the user says "report current status", "report project status", "report working status", "status report", "daily status" or "quick check status", read `.mt-agent-devkit/skills/project-status/SKILL.md` and follow it. It is read-only and starts no workflow.\n'
            content += "\nBefore a requested workflow, the top-level orchestrator reads `.mt-agent-devkit/instructions/orchestrator_instructions.md`. Workers read their named `.mt-agent-devkit/instructions/<role>_instructions.md` and selected adapter.\n"
            content += "\nUse the project's explicit Agent Roster; when none is provided, the default roles are Technical Lead, Developer, QA, Product Owner, Business Analyst and UI/UX Designer, with corresponding lowercase underscore role instruction filenames under `.mt-agent-devkit/instructions/`. Project roster customizations take precedence over this default.\n"
        else:
            content += "\nProject-root workflows: `.mt-agent-devkit/workflows/Build_Software_Project_Workflow.md` and `.mt-agent-devkit/workflows/Sync_Devkit_Project_Workflow.md`. Sprint workflows run in each repository.\n"
        aid = asset("root_" + profile, content.encode())
        for entrypoint, providers in (("CLAUDE.md", ("claude",)), ("AGENTS.md", ("antigravity", "codex"))):
            # One AGENTS owner even when both consumers are selected; provider list is descriptive.
            entry("root_" + profile + "/" + entrypoint, [aid], entrypoint, profiles=(profile,), owner="project", ownership="project_adapted", renderer="managed_sections", providers=providers, phase="discovery")
    for provider in ("claude", "antigravity", "codex"):
        for skill_name, contract_name in (("ci-watch", "Wait_Work.md"), ("local-verify", "Local_Verify.md")):
            content = (root / ".mt-agent-devkit/contracts" / contract_name).read_text(encoding="utf-8-sig")
            content += "\nSelected provider invocation: `--provider " + provider + " --runtime-root ." + provider + "/agents`. Preserve receipt bindings when customized; load only `." + provider + "/harness/Provider_Adapter.md`.\n"
            aid = asset(provider + "/skill/" + skill_name, content.encode(), "adapter")
            entry(provider + "/skill/" + skill_name, [aid], "." + provider + "/skills/" + skill_name + "/SKILL.md", profiles=("repo", "project_root"), owner="selected_provider", providers=(provider,), phase="discovery")
        if provider == "claude":
            settings = {"permissions": {"allow": ["Bash(gh issue *)", "Bash(gh pr *)"]}, "hooks": {"SessionStart": [{"matcher": "startup|resume", "hooks": [{"type": "command", "command": "python3 .mt-agent-devkit/scripts/version_notice.py || python .mt-agent-devkit/scripts/version_notice.py", "timeout": 10}]}], "PreToolUse": CLAUDE_PRE_TOOL_USE}}
            aid = asset("claude/settings", (json.dumps(settings) + "\n").encode(), "adapter")
            entry("claude/settings", [aid], ".claude/settings.json", profiles=("repo", "project_root"), owner="selected_provider", ownership="provider_config", renderer="provider_settings", providers=(provider,), phase="discovery")
            skill = (root / ".mt-agent-devkit/contracts/Read_Section.md").read_bytes()
            aid = asset("claude/read-section", skill, "adapter")
            entry("claude/read-section", [aid], ".claude/skills/read-section/SKILL.md", profiles=("repo", "project_root"), owner="selected_provider", providers=(provider,), phase="discovery")
        if provider == "antigravity":
            aid = asset("antigravity/hooks.json", (json.dumps(ANTIGRAVITY_HOOKS, indent=2) + "\n").encode(), "adapter")
            entry("antigravity/hooks", [aid], ".agents/hooks.json", profiles=("repo", "project_root"), owner="selected_provider", ownership="provider_config", providers=(provider,), phase="discovery")
        for name in ("Provider_Adapter.md", "capabilities.json"):
            content = (root / ("." + provider) / "harness" / name).read_text(encoding="utf-8-sig")
            if name == "Provider_Adapter.md":
                content = content.replace("Internal Harness Adapter", "Target Harness Adapter").replace("internal harness", "target harness")
                content += "\nTarget selection command: `python .mt-agent-devkit/scripts/provider_context.py --target . --tools <enabled-tools.json> --provider " + provider + "` (add `--capabilities <verified-runtime-manifests.json>` only for observed mappings). Target defaults use `." + provider + "/agents`; preserve installed receipt bindings. Never use devkit `agents/working` paths for target state.\n"
            aid = asset(provider + "/" + name, content.encode(), "adapter")
            entry(provider + "/" + name, [aid], "." + provider + "/harness/" + name, profiles=("repo", "project_root"), owner="selected_provider", providers=(provider,))
        bound = {"PROVIDER_ROOT": "." + provider, "RUNTIME_ROOT": "." + provider + "/agents", "COMMAND_ROOT": "." + provider + "/agents"}
        aid = asset(provider + "/state-paths.json", (json.dumps(bound, indent=2) + "\n").encode(), "contract")
        entry(provider + "/state-paths.json", [aid], "." + provider + "/harness/state-paths.json", profiles=("repo", "project_root"), owner="selected_provider", providers=(provider,))
        for role in ("Developer", "Technical_Lead", "QA", "Product_Owner", "Business_Analyst", "UI_UX_Designer"):
            for folder, suffix in (("memory", "Memory"), ("working-record", "Working_Record")):
                content = "# " + role + " " + suffix + "\n\nNo entries yet.\n"
                if suffix == "Memory" and role in ("Developer", "Technical_Lead", "QA"):
                    content = "# " + role + " Memory\n\n## Standing Checks\n\nNone yet.\n\n## Keyword Index\n\nNone yet.\n\n## Troubleshooting Facts\n\nNone yet.\n"
                aid = asset(provider + "/" + role + suffix, content.encode())
                entry(provider + "/" + role + suffix, [aid], "." + provider + "/agents/" + folder + "/" + role + "_" + suffix + ".md", owner="selected_provider", ownership="runtime_seed", renderer="create_if_absent", providers=(provider,))
            if role in ("Developer", "Technical_Lead", "QA"):
                aid = asset(provider + "/" + role + "Archive", ("# " + role + " Memory Archive\n\n## Stored Facts\n\nNone yet.\n").encode())
                entry(provider + "/" + role + "Archive", [aid], "." + provider + "/agents/memory/" + role + "_Memory_Archive.md", owner="selected_provider", ownership="runtime_seed", renderer="create_if_absent", providers=(provider,))
            if provider == "claude":
                slug = role.lower()
                content = "---\nname: " + slug + "\ndescription: Shared " + role + " role\ndisallowedTools: " + ROLE_DISALLOWED_TOOLS[slug] + "\n---\n\nRead .mt-agent-devkit/instructions/" + slug + "_instructions.md before work. Read the selected adapter supplied by the orchestrator and preserve concrete .claude/agents runtime bindings.\n"
                aid = asset(provider + "/wrapper/" + slug, content.encode(), "adapter")
                entry(provider + "/wrapper/" + slug, [aid], ".claude/agents/" + slug + ".md", owner="selected_provider", providers=(provider,), phase="discovery")
        if provider == "claude":
            aid = asset(provider + "/agent/sync-auditor", SYNC_AUDITOR.encode(), "adapter")
            entry(provider + "/agent/sync-auditor", [aid], ".claude/agents/sync-auditor.md", profiles=("repo", "project_root"), owner="selected_provider", providers=(provider,), phase="discovery")
        aid = asset(provider + "/story_counter", b"0\n")
        entry(provider + "/story_counter", [aid], "." + provider + "/agents/docs/story_counter.txt", owner="selected_provider", ownership="runtime_seed", renderer="create_if_absent", providers=(provider,), modes=("strict",))
    for name in ("deployment.py", "provider_context.py", "version_notice.py", "migration.py", "sync.py", "lifecycle.py", "lifecycle.sh", "lifecycle.ps1", "build_bundle.py"):
        aid = asset(name, (implementation / name).read_bytes(), "script")
        entry(name, [aid], ".mt-agent-devkit/scripts/" + name, profiles=("repo", "project_root"))
    aid = asset("Sync_Devkit_Workflow", (implementation / "Sync_Devkit_Workflow_template.md").read_bytes())
    entry("Sync_Devkit_Workflow", [aid], ".mt-agent-devkit/workflows/Sync_Devkit_Workflow.md")
    aid = asset("Workflow_Guide", neutral((templates / "workflows/Workflow_Guide_template.md").read_text(encoding="utf-8-sig")).encode())
    entry("Workflow_Guide", [aid], ".mt-agent-devkit/workflows/Workflow_Guide.md")
    # Project settings (ST-000291): init creates the defaults, sync never overwrites
    # the project's choice, and no entrypoint mirror exists to drift from it.
    aid = asset("project_settings.json", (json.dumps(PROJECT_SETTINGS_DEFAULTS, indent=2) + "\n").encode(), "contract")
    entry("project_settings", [aid], ".mt-agent-devkit/project_settings.json", ownership="project_owned", renderer="create_if_absent")
    aid = asset("Gitignore", b"# Managed runtime ignores\n")
    entry("Gitignore", [aid], ".gitignore", profiles=("repo", "project_root"), owner="project", ownership="project_adapted", renderer="approved_adaptation")
    aid = asset("Shell_Attributes", b"*.sh text eol=lf\n", "contract")
    entry("Shell_Attributes", [aid], ".mt-agent-devkit/.gitattributes", profiles=("repo", "project_root"))
    for name in ("read_section.py", "read_manifest.py", "wait_work.py", "wait_work.sh", "wait_work.ps1", "check_gh_posts.py"):
        aid = asset(name, (root / ".mt-agent-devkit/scripts" / name).read_bytes(), "script")
        # Story manifests depend on role rules/records, which belong to each
        # repository harness. Project roots intentionally install no Scrum rules.
        profiles = ("repo",) if name == "read_manifest.py" else ("repo", "project_root")
        entry(name, [aid], ".mt-agent-devkit/scripts/" + name, profiles=profiles)
    aid = asset("Read_Section.md", (root / ".mt-agent-devkit/contracts/Read_Section.md").read_bytes(), "contract")
    entry("Read_Section", [aid], ".mt-agent-devkit/contracts/Read_Section.md", profiles=("repo", "project_root"))
    for name in ("Wait_Work.md", "Local_Verify.md", "Read_Manifest.md", "read-routing.json"):
        aid = asset(name, (root / ".mt-agent-devkit/contracts" / name).read_bytes(), "contract")
        profiles = ("repo",) if name in ("Read_Manifest.md", "read-routing.json") else ("repo", "project_root")
        entry(name, [aid], ".mt-agent-devkit/contracts/" + name, profiles=profiles)
    contract = b"# Target Provider Contract\n\nRead project priming for neutral tasks. Before workflows inspect actual enabled tools and call provider_context.select_provider with target root and explicit tool identities. Load exactly its selected adapter; missing/ambiguous mappings block before state writes or spawning. Pass concrete preserved state bindings to every role. Independent implementer, TL review, QA and PO gates remain mandatory. Provider directories never prove native discovery. Runtime remains provider-local, never merged. One certified shared mode/version; supported mixed legacy versions require explicit content review, while mixed modes/nonterminal legacy workflows block migration. Follow selected adapter for lifecycle, permissions, CI completion and unavailable telemetry.\n"
    aid = asset("Provider_Contract.md", contract, "contract")
    entry("Provider_Contract", [aid], ".mt-agent-devkit/contracts/Provider_Contract.md", profiles=("repo", "project_root"))
    aid = asset("Compatibility_Version", b"{{DEVKIT_VERSION}}\n")
    entry("Compatibility_Version", [aid], "{{RUNTIME_ROOT}}/devkit_version.txt", profiles=("repo", "project_root"), owner="selected_provider", ownership="provider_config", renderer="tokens", phase="compatibility")
    retirements = []
    for existing in list(files):
        target = existing["destination"]
        if not target.startswith(tuple(".mt-agent-devkit/" + folder + "/" for folder in ("rules", "workflows", "instructions", "context", "scripts"))):
            continue
        for provider in ("claude", "antigravity"):
            # Antigravity native settings are preserved until their integration
            # is verified. Keep both legacy hook targets with those settings;
            # the shared successor alone does not transfer a native hook.
            if provider == "antigravity" and target in (
                ".mt-agent-devkit/scripts/check_devkit_version.sh",
                ".mt-agent-devkit/scripts/check_devkit_version.ps1",
            ):
                continue
            for profile in existing["profiles"]:
                if profile not in ("repo", "project_root"): continue
                for mode in existing["modes"]:
                    relative = target.removeprefix(".mt-agent-devkit/")
                    variants = [relative]
                    if relative.startswith("instructions/"): variants.append(relative.removeprefix("instructions/"))
                    if relative == "instructions/orchestrator_instructions.md": variants.append("Orchestrator_Guide.md")
                    for variant in variants:
                        legacy = "." + provider + "/agents/" + variant
                        identifier = "retire/" + provider + "/" + profile + "/" + mode + "/" + existing["id"] + "/" + variant
                        root_id = "root_" + profile + "/" + ("CLAUDE.md" if provider == "claude" else "AGENTS.md")
                        entry(identifier, [], legacy, profiles=(profile,), owner="selected_provider", providers=(provider,), modes=(mode,), phase="retirement", required=False)
                        retirements.append({"logical_id": identifier, "path": legacy, "after_verified_ids": [existing["id"], root_id]})
    # Retired rules have no surviving shared entry to derive legacy retirements
    # from, so every installed variant is listed explicitly: the shared layout
    # copy (receipt-based targets) and each legacy provider/mode layout (0.1.48-0.1.50).
    for name, kept in RETIRED_SURVIVORS.items():
        identifier = "retire/shared/rules/" + name
        entry(identifier, [], ".mt-agent-devkit/rules/" + name, phase="retirement", required=False)
        retirements.append({"logical_id": identifier, "path": ".mt-agent-devkit/rules/" + name, "after_verified_ids": list(kept)})
        for provider in ("claude", "antigravity"):
            for mode in ("github", "strict"):
                identifier = "retire/" + provider + "/repo/" + mode + "/retired/rules/" + name
                legacy = "." + provider + "/agents/rules/" + name
                entry(identifier, [], legacy, owner="selected_provider", providers=(provider,), modes=(mode,), phase="retirement", required=False)
                retirements.append({"logical_id": identifier, "path": legacy, "after_verified_ids": list(kept)})
    reject_repository_placeholders(destination, assets, files)
    manifest = {"schema_version": 1, "layout_version": 2, "minimum_python": "3.10", "profiles": ["repo", "project_root"], "assets": assets, "files": files, "legacy_support": {"versions": ["0.1.48", "0.1.49", "0.1.50"], "providers": ["claude", "antigravity"], "modes": ["github", "strict"], "retirements": retirements}}
    (destination / "deployment.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--check", action="store_true", help="Rebuild in isolation and reject committed artifact drift")
    args = parser.parse_args()
    if args.check:
        with tempfile.TemporaryDirectory() as folder:
            value = build(args.root, folder)
            expected = {p.relative_to(folder).as_posix(): p.read_bytes() for p in Path(folder).rglob("*") if p.is_file()}
            actual = {p.relative_to(args.output).as_posix(): p.read_bytes() for p in Path(args.output).rglob("*") if p.is_file()}
            if actual != expected: parser.exit(2, "distribution artifact drift; regenerate before packaging\n")
    else:
        value = build(args.root, args.output)
    print(json.dumps({"assets": len(value["assets"]), "files": len(value["files"]), "status": "mechanical artifact; native support remains evidence gated"}))
