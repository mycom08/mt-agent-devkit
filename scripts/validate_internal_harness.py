"""Live internal harness validation with an optional frozen migration audit."""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SHARED = ROOT / ".mt-agent-devkit"

FILE_REF = re.compile(r"(?:\.(?:mt-agent-devkit|claude|antigravity|codex)|\{[A-Z_]+\})/[A-Za-z0-9_./*{}<>-]+\.(?:md|py|sh|ps1|json)")
RUNTIME_BINDINGS = {"RUNTIME_ROOT", "STORY_RUNTIME_ROOT", "COMMAND_ROOT", "RUN_ROOT"}
RUNTIME_DIRECTORIES = {"tmp", "internal", "memory", "retros", "working-record", "token-trace_sprint"}
# Agent memory is gitignored runtime state: untracked, so absent from a clean checkout.
LOCAL_MEMORY_PREFIXES = (".claude/agents/working/memory/", ".antigravity/agents/working/memory/")


def local_only(entry) -> bool:
    """A preserved-history memory entry may be missing locally; when present it is still checked."""
    return entry["ownership"] == "preserved-history" and entry["source"].startswith(LOCAL_MEMORY_PREFIXES)


def reference_errors(text: str, source: str, root=ROOT, target_lifecycle: bool = False) -> list[str]:
    """Check shared/legacy reads and registered runtime/lifecycle bindings.

Only explicit target-output statements are exempt for legacy paths; a shared
instruction read cannot escape resolution through a broad provider allow-list.
"""
    errors = []
    for line in text.splitlines():
        for match in FILE_REF.finditer(line):
            ref = match.group()
            if ref.startswith("{"):
                binding, suffix = ref.split("}/", 1)
                binding = binding[1:]
                if target_lifecycle and binding in ("TARGET_PROJECT", "DEVKIT_RAW_BASE"):
                    continue  # Explicit target-output and release-pinned remote-fetch contracts (Phase 2).
                if binding in RUNTIME_BINDINGS:
                    if suffix.split("/", 1)[0] not in RUNTIME_DIRECTORIES or ".." in suffix.split("/"):
                        errors.append(f"invalid runtime-bound reference: {source} -> {ref}")
                elif binding in ("LIFECYCLE_ROOT", "PROVIDER_ROOT"):
                    # The selected adapter is an exact registered provider-bound read.
                    if binding == "PROVIDER_ROOT" and suffix == "harness/Provider_Adapter.md":
                        if any(not (root / f".{p}" / suffix).is_file() for p in ("claude", "antigravity", "codex")):
                            errors.append(f"dangling provider adapter reference: {source} -> {ref}")
                    # Legacy lifecycle operations exist for both Phase 1 target surfaces.
                    elif "agents/workflows/" in suffix or "agents/working/workflows/" in suffix:
                        if any(not (root / f".{p}" / suffix).is_file() for p in ("claude", "antigravity")):
                            errors.append(f"dangling lifecycle reference: {source} -> {ref}")
                    else:
                        # Emitted skeleton target paths are data, not internal reads.
                        if "/skeletons/" not in source:
                            errors.append(f"unregistered lifecycle reference: {source} -> {ref}")
                else:
                    errors.append(f"unregistered path binding: {source} -> {ref}")
                continue
            if any(token in ref for token in ("<", ">", "*", "{", "ST-XXXXXX")):
                continue  # Clearly marked examples/globs, never a concrete file read.
            if ref.startswith(".mt-agent-devkit/"):
                if target_lifecycle:
                    manifest_path = root / ".mt-agent-devkit/distribution/phase2/bundle/deployment.json"
                    if manifest_path.is_file():
                        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                        destinations = {item["destination"] for item in manifest["files"] if item["phase"] != "retirement"}
                        if ref in destinations:
                            continue  # Exact declared target destination, not a prose exemption.
                if not (root / ref).is_file():
                    errors.append(f"dangling shared reference: {source} -> {ref}")
            elif not (root / ref).is_file():
                # Retained lifecycle bodies describe files emitted into target
                # projects. Their template/shared/working/skill reads are repo
                # inputs, while agents/{context,docs,...} are explicit outputs.
                target_output = target_lifecycle and re.match(
                    r"\.(?:claude|antigravity)/(?:settings\.json$|agents/(?:orchestrator_instructions\.md$|(?:context|docs|instructions|memory|rules|scripts|retros|tmp|workflows|working-record|internal)/))", ref)
                if not target_output:
                    errors.append(f"dangling executable legacy reference: {source} -> {ref}")
    return errors


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


PROVIDERS = ("claude", "antigravity", "codex")
SECURITY_SKILL = ".mt-agent-devkit/skills/agent-security/SKILL.md"
SHELL_SAFETY = "Agent_Common_Shell_Safety.md"
ORCHESTRATOR_SOURCES = (
    ".mt-agent-devkit/instructions/orchestrator_instructions.md",
    ".mt-agent-devkit/distribution/phase2/templates/shared/orchestrator_instructions_shared_template.md",
)
SKILL_TEMPLATES = ".mt-agent-devkit/distribution/phase2/templates/skills"
PO_SKILLS = ("po-core", "po-comment", "po-plan-docs", "po-write-story", "po-roadmap-drain",
             "po-plan-sprint", "po-answer-questions", "po-promote-ready", "po-verify-close", "po-validate-ac")
COMMON_SKILLS = ("pre-work", "token-efficiency", "shell-rules", "working-record", "agent-memory", "troubleshooting",
                 "credential-gate", "retro", "retro-contribution", "handoff", "raise-question", "project-docs",
                 "git-workflow", "change-metadata", "pre-pr-gate", "pr-review", "clean-code", "gate-verdict")
# Checks shared by workflows and role skills (ST-000335).
WORKFLOW_SKILLS = ("sprint-status", "project-status", "story-implementation-plan")
DEV_SKILLS = ("dev-core", "dev-implement", "dev-deliver", "dev-verify", "dev-refine", "dev-hotfix")
TL_SKILLS = ("tl-core", "tl-design", "tl-review", "tl-answer", "tl-implement", "tl-anchor")
QA_SKILLS = ("qa-core", "qa-validate", "qa-testing", "qa-regression", "qa-hotfix", "qa-test-docs")
# Internal skills with no Phase 2 template or bundle entry. change-metadata is devkit-internal
# only (design B5); ST-000310 ships every other common and Developer skill and ST-000329 ships
# the Technical Lead skills and ST-000332 ships the QA skills.
UNDISTRIBUTED_SKILLS = frozenset({"change-metadata"})
SKILL_SIZE_LIMITS = {"po-core": 1500, "dev-core": 1500, "tl-core": 1600, "qa-core": 1600}
DEFAULT_SKILL_LIMIT = 4000  # po-*, common, Developer, Technical Lead, QA and workflow skills
# Ends at the next numbered section: the unnumbered headings inside the ADR example stay in.
ADR_SECTION = re.compile(r"^## \d+\. ADR Format$(.*?)(?=^## \d+\. |\Z)", re.M | re.S)
ADR_NFR_HEADINGS = ("Performance impact", "Scalability", "Security", "Reliability", "Observability")
REQUIRES = re.compile(r"^\*\*Requires:\*\*(.*)$", re.M)
SKILL_MENTION = re.compile(r"`((?:po|agent|dev|tl|qa)-[a-z0-9-]+|comment|" + "|".join(re.escape(n) for n in COMMON_SKILLS + WORKFLOW_SKILLS) + r")`")


def skill_size_limit(name: str):
    if name in SKILL_SIZE_LIMITS:
        return SKILL_SIZE_LIMITS[name]
    return DEFAULT_SKILL_LIMIT if name.startswith("po-") or name in COMMON_SKILLS or name in DEV_SKILLS or name in TL_SKILLS or name in QA_SKILLS or name in WORKFLOW_SKILLS else None


def skill_errors(root, entries, wrappers) -> list[str]:
    """Every canonical skill has valid frontmatter and a wrapper per provider, internal and bundle."""
    errors = []
    by_source = {e["source"]: e for e in entries}
    manifest_path = root / ".mt-agent-devkit/distribution/phase2/bundle/deployment.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.is_file() else {"files": [], "assets": []}
    bundle = {item["destination"]: item for item in manifest["files"] if item["phase"] != "retirement"}
    assets = {item["id"]: item for item in manifest["assets"]}
    for canonical in sorted((root / ".mt-agent-devkit/skills").glob("*/SKILL.md")):
        destination = canonical.relative_to(root).as_posix()
        name = canonical.parent.name
        try:
            fields = wrappers.skill_frontmatter(canonical.read_text(encoding="utf-8"))
            if fields["name"] != name:
                raise ValueError("name does not match its directory")
        except ValueError as error:
            errors.append(f"invalid canonical skill frontmatter: {destination}: {error}")
            continue
        shared = bundle.get(destination)
        if name in UNDISTRIBUTED_SKILLS:
            # Not shipped yet: the bundle must not carry it either.
            if any(f"/skills/{name}/" in item for item in bundle):
                errors.append(f"undistributed skill is in the bundle: {name}")
        elif not shared or shared["owner"] != "shared" or shared["ownership"] != "managed" or shared["providers"] != list(PROVIDERS):
            errors.append(f"bundle lacks shared managed canonical skill: {destination}")
        else:
            asset = assets.get(shared["sources"][0]) if len(shared["sources"]) == 1 else None
            try:
                if not asset:
                    raise ValueError("missing canonical asset")
                if wrappers.skill_frontmatter((manifest_path.parent / asset["path"]).read_text(encoding="utf-8")) != fields:
                    raise ValueError("frontmatter differs from the internal canonical skill")
            except ValueError as error:
                errors.append(f"invalid bundle canonical skill: {destination}: {error}")
        for provider in PROVIDERS:
            source = f".{provider}/skills/{name}/SKILL.md"
            entry = by_source.get(source)
            if not entry or entry.get("renderer") != "skill" or entry["destination"] != destination:
                errors.append(f"missing generated skill wrapper inventory entry: {source}")
                continue
            if not (root / source).is_file():
                continue  # Reported by the inventory existence check.
            try:
                wrappers.skill_frontmatter((root / source).read_text(encoding="utf-8"))
            except ValueError as error:
                errors.append(f"invalid skill wrapper frontmatter: {source}: {error}")
            if name in UNDISTRIBUTED_SKILLS:
                continue
            item = bundle.get(source)
            asset = assets.get(item["sources"][0]) if item and len(item["sources"]) == 1 else None
            if not item or item["providers"] != [provider] or not asset:
                errors.append(f"bundle lacks provider skill wrapper: {source}")
                continue
            text = (manifest_path.parent / asset["path"]).read_text(encoding="utf-8")
            try:
                if wrappers.skill_frontmatter(text)["name"] != name or destination not in text:
                    raise ValueError("wrapper does not name and point at its canonical skill")
            except ValueError as error:
                errors.append(f"invalid bundle skill wrapper: {source}: {error}")
    if not (root / SECURITY_SKILL).is_file():
        errors.append(f"missing canonical security skill: {SECURITY_SKILL}")
    return errors


def skill_reference_errors(root) -> list[str]:
    """PO skills exist within their size budgets; every skill-to-skill reference resolves."""
    errors = []
    skills = root / ".mt-agent-devkit/skills"
    for name in PO_SKILLS:
        if not (skills / name / "SKILL.md").is_file():
            errors.append(f"missing canonical PO skill: .mt-agent-devkit/skills/{name}/SKILL.md")
    for name in COMMON_SKILLS:
        if not (skills / name / "SKILL.md").is_file():
            errors.append(f"missing canonical common skill: .mt-agent-devkit/skills/{name}/SKILL.md")
    for name in DEV_SKILLS:
        if not (skills / name / "SKILL.md").is_file():
            errors.append(f"missing canonical Developer skill: .mt-agent-devkit/skills/{name}/SKILL.md")
    for name in TL_SKILLS:
        if not (skills / name / "SKILL.md").is_file():
            errors.append(f"missing canonical Technical Lead skill: .mt-agent-devkit/skills/{name}/SKILL.md")
    for name in QA_SKILLS:
        if not (skills / name / "SKILL.md").is_file():
            errors.append(f"missing canonical QA skill: .mt-agent-devkit/skills/{name}/SKILL.md")
    for name in WORKFLOW_SKILLS:
        if not (skills / name / "SKILL.md").is_file():
            errors.append(f"missing canonical workflow skill: .mt-agent-devkit/skills/{name}/SKILL.md")
    for canonical in sorted(skills.glob("*/SKILL.md")):
        name, text = canonical.parent.name, canonical.read_text(encoding="utf-8")
        relative = canonical.relative_to(root).as_posix()
        limit = skill_size_limit(name)
        if limit is not None and len(text.encode("utf-8")) > limit:
            errors.append(f"skill exceeds its {limit}-byte budget: {relative}")
        requires = REQUIRES.findall(text)
        if name.startswith("po-") and len(requires) != 1:
            errors.append(f"PO skill must name its required skills on one **Requires:** line: {relative}")
        if name in COMMON_SKILLS and len(requires) != 1:
            errors.append(f"common skill must name its required skills on one **Requires:** line: {relative}")
        if name in DEV_SKILLS and len(requires) != 1:
            errors.append(f"Developer skill must name its required skills on one **Requires:** line: {relative}")
        if name in TL_SKILLS and len(requires) != 1:
            errors.append(f"Technical Lead skill must name its required skills on one **Requires:** line: {relative}")
        if name in WORKFLOW_SKILLS and len(requires) != 1:
            errors.append(f"workflow skill must name its required skills on one **Requires:** line: {relative}")
        if name in QA_SKILLS and len(requires) != 1:
            errors.append(f"QA skill must name its required skills on one **Requires:** line: {relative}")
        required = SKILL_MENTION.findall("\n".join(requires))
        if name in required:
            errors.append(f"skill requires itself: {relative}")
        for reference in sorted(set(required) | set(SKILL_MENTION.findall(text))):
            if not (skills / reference / "SKILL.md").is_file():
                errors.append(f"unresolved skill reference {reference}: {relative}")
    return errors


def skill_template_errors(root, wrappers) -> list[str]:
    """Target skill templates mirror the internal skill set: same frontmatter, budgets and resolvable requires."""
    errors = []
    templates = root / SKILL_TEMPLATES
    internal = {p.parent.name for p in (root / ".mt-agent-devkit/skills").glob("*/SKILL.md")}
    shipped = {p.parent.name for p in templates.glob("*/SKILL_template.md")}
    for name in sorted(internal - shipped - UNDISTRIBUTED_SKILLS):
        errors.append(f"missing target skill template: {SKILL_TEMPLATES}/{name}/SKILL_template.md")
    # Provider-local templates (read-section) are not canonical shared skills.
    for name in sorted(internal & shipped):
        path = templates / name / "SKILL_template.md"
        relative, text = path.relative_to(root).as_posix(), path.read_text(encoding="utf-8")
        canonical = root / ".mt-agent-devkit/skills" / name / "SKILL.md"
        try:
            fields = wrappers.skill_frontmatter(text)
            if fields["name"] != name:
                raise ValueError("name does not match its directory")
            if canonical.is_file() and fields != wrappers.skill_frontmatter(canonical.read_text(encoding="utf-8")):
                raise ValueError("frontmatter differs from the internal canonical skill")
        except ValueError as error:
            errors.append(f"invalid target skill template: {relative}: {error}")
        limit = skill_size_limit(name)
        if limit is not None and len(text.encode("utf-8")) > limit:
            errors.append(f"skill exceeds its {limit}-byte budget: {relative}")
        requires = REQUIRES.findall(text)
        if name.startswith("po-") and len(requires) != 1:
            errors.append(f"PO skill must name its required skills on one **Requires:** line: {relative}")
        for reference in sorted(set(SKILL_MENTION.findall(text))):
            if reference not in shipped:
                errors.append(f"unresolved skill reference {reference}: {relative}")
    return errors


def adr_format_errors(root) -> list[str]:
    """The shipped tl-design ADR format section carries every mandatory NFR heading."""
    relative = f"{SKILL_TEMPLATES}/tl-design/SKILL_template.md"
    path = root / relative
    section = ADR_SECTION.search(path.read_text(encoding="utf-8")) if path.is_file() else None
    if not section:
        return [f"missing ADR format section: {relative}"]
    headings = set(re.findall(r"^### (.+?)\s*$", section.group(1), re.M))
    return [f"ADR format lacks NFR heading '{name}': {relative}" for name in ADR_NFR_HEADINGS if name not in headings]


def orchestrator_security_errors(root) -> list[str]:
    """The orchestrator loads agent-security (and Shell Safety) before any issue/PR read or workflow route."""
    errors = []
    for relative in ORCHESTRATOR_SOURCES:
        text = (root / relative).read_text(encoding="utf-8")
        load = text.find(SECURITY_SKILL)
        # The first issue/PR read, GitHub mutation or workflow routing table.
        first = min([m.start() for m in re.finditer(r"\bgh (?:issue|pr)\b|^\| Trigger \|", text, re.M)] or [len(text)])
        if load < 0 or load > first:
            errors.append(f"orchestrator does not load agent-security before the first issue/PR read: {relative}")
        elif SHELL_SAFETY not in text[load:first] or "pipeline state" not in text[load:first]:
            errors.append(f"orchestrator security load lacks Shell Safety read or pipeline-state record: {relative}")
    return errors


def retired_errors(root, inventory) -> list[str]:
    """Retired baseline sources are recorded once, are no live entry and are really deleted."""
    errors = []
    live = {e["source"] for e in inventory["files"]}
    for item in inventory.get("retired", []):
        if not item.get("retired_by") or not item.get("reason"):
            errors.append(f"retired inventory entry lacks story/reason: {item['source']}")
        if (root / item["source"]).exists():
            errors.append(f"retired inventory source still exists: {item['source']}")
        if item["source"] in live:
            errors.append(f"retired inventory source is still a live entry: {item['source']}")
    return errors


def validate(root=ROOT, migration_preservation=False) -> list[str]:
    """Validate live structure; frozen byte checks are an opt-in migration audit."""
    errors = []
    shared = root / ".mt-agent-devkit"
    inventory = json.loads((shared / "contracts/migration-inventory.json").read_text(encoding="utf-8"))
    entries = inventory["files"]
    paths = [e["source"] for e in entries]
    if len(paths) != len(set(paths)):
        errors.append("duplicate inventory source")
    baseline = inventory["source_revision"]
    listed = subprocess.check_output(["git", "ls-tree", "-r", "--name-only", baseline], cwd=root, text=True).splitlines()
    expected = {p for p in listed if p.startswith((".claude/agents/working/", ".antigravity/agents/working/", ".claude/agents/workflows/", ".antigravity/agents/workflows/", ".claude/skills/", ".antigravity/skills/")) or p in ("AGENTS.md", "CLAUDE.md")}
    # Entries without a source revision were added after the migration baseline;
    # only generated skill discovery wrappers may be added that way.
    # Retired baseline files (deleted by a later story) stay accounted for in the
    # inventory's `retired` ledger and must really be gone.
    retired = inventory.get("retired", [])
    errors.extend(retired_errors(root, inventory))
    if {e["source"] for e in entries if e["source_revision"]} | {r["source"] for r in retired} != expected:
        errors.append("inventory does not account for every baseline internal file")
    for entry in entries:
        if not entry["source_revision"] and (entry["ownership"] != "generated-wrapper" or entry.get("renderer") != "skill"):
            errors.append(f"post-baseline inventory entry is not a generated skill wrapper: {entry['source']}")
    wrappers = module("wrappers", shared / "scripts/generate_wrappers.py")
    errors.extend(skill_errors(root, entries, wrappers))
    blocks = module("common_blocks", shared / "scripts/generate_common_blocks.py")
    errors.extend(blocks.findings(root))
    errors.extend(orchestrator_security_errors(root))
    errors.extend(skill_reference_errors(root))
    errors.extend(skill_template_errors(root, wrappers))
    errors.extend(adr_format_errors(root))
    citations = module("retired_citations", root / "scripts/validate_retired_citations.py")
    errors.extend(citations.findings(root))
    for entry in entries:
        source, destination = root / entry["source"], root / entry["destination"]
        if not source.exists() or not destination.exists():
            if local_only(entry):
                continue
            errors.append(f"missing inventory source/destination: {entry['source']}")
            continue
        if entry["ownership"] == "generated-wrapper":
            if source.read_text(encoding="utf-8") != wrappers.render(entry):
                errors.append(f"generated wrapper drift: {entry['source']}")
            if not entry["destination"].startswith(".mt-agent-devkit/"):
                errors.append(f"wrapper outside canonical owner: {entry['source']}")
        if migration_preservation and (entry["ownership"] == "preserved-history" or "scaffold_mechanical" in entry["source"]):
            # Normalize checkout newlines to Git bytes; no other content changes allowed.
            actual = source.read_bytes().replace(b"\r\n", b"\n")
            if hashlib.sha256(actual).hexdigest() != entry["baseline_sha256"]:
                errors.append(f"preserved history/helper changed: {entry['source']}")
    protected = [p for p in listed if p.startswith(".claude/agents/templates/") or p in ("VERSION", "version.txt", "changes.json")]
    for path in protected if migration_preservation else []:
        before = subprocess.check_output(["git", "show", f"{baseline}:{path}"], cwd=root)
        if (root / path).read_bytes().replace(b"\r\n", b"\n") != before:
            errors.append(f"Phase 2/release boundary violated: {path}")
    for path in shared.rglob("*.md"):
        if "distribution" in path.relative_to(shared).parts:
            continue  # Target distribution is verified against rendered target trees by test_phase2_bundle.
        text = path.read_text(encoding="utf-8")
        errors.extend(reference_errors(text, path.relative_to(root).as_posix(), root, target_lifecycle=path.name == "Target_Project_Deployment_Workflow.md"))
        if path.parent.name in ("rules", "instructions") or path.parent.name == "commands":
            if re.search(r"Bash\(gh|\bSendMessage\b|\bagentId\b|^model(?: policy)?:", text, re.M):
                errors.append(f"provider mechanics left in shared source: {path.relative_to(root)}")
            if re.search(r"\.(?:claude|antigravity|codex)/harness/Provider_Adapter", text):
                errors.append(f"shared procedure imports a fixed provider adapter: {path.relative_to(root)}")
    # Target-layout descriptions are explicitly excluded; executable repository
    # reads and runtime bindings in retained lifecycle sources are still checked.
    for entry in entries:
        if entry["ownership"] == "phase2-exclusion" and entry["source"].endswith(".md"):
            path = root / entry["source"]
            errors.extend(reference_errors(path.read_text(encoding="utf-8"), entry["source"], root, target_lifecycle=True))
    for entrypoint in ("AGENTS.md", "CLAUDE.md"):
        text = (root / entrypoint).read_text(encoding="utf-8")
        for required in ("Provider_Contract.md", "only the selected adapter", ".mt-agent-devkit/context/Project_Priming_Bootstrap.md"):
            if required not in text:
                errors.append(f"entrypoint routing missing {required}: {entrypoint}")
    for provider in ("claude", "antigravity", "codex"):
        for name in ("Provider_Adapter.md", "capabilities.json"):
            if not (root / f".{provider}/harness/{name}").is_file():
                errors.append(f"missing provider adapter/discovery: {provider}/{name}")
    return errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--migration-preservation", action="store_true",
                        help="One-shot migration audit: compare histories/templates/release files to the pinned source revision; do not use for ongoing CI.")
    args = parser.parse_args()
    findings = validate(migration_preservation=args.migration_preservation)
    for finding in findings:
        print(f"[ERROR] {finding}")
    if not findings:
        print("Internal harness inventory, wrappers and references passed (including preservation audit when requested).")
    raise SystemExit(bool(findings))
