"""Adversarial routing/preservation tests, not native provider behavioral evidence."""
import hashlib
import importlib.util
import json
import re
from pathlib import Path
import tempfile
import unittest
import os
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]


def load(name):
    path = ROOT / f".mt-agent-devkit/scripts/{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


context = load("provider_context")
sections = load("read_section")
wrappers = load("generate_wrappers")
skeletons = load("render_skeleton")
validator_spec = importlib.util.spec_from_file_location("validate_internal", ROOT / "scripts/validate_internal_harness.py")
validator = importlib.util.module_from_spec(validator_spec)
validator_spec.loader.exec_module(validator)


class ProviderSelectionTests(unittest.TestCase):
    def setUp(self):
        self.manifests = {p: {"operations": {op: f"{p}.{op}" for op in context.REQUIRED}}
                          for p in ("claude", "codex", "antigravity")}

    def tools(self, *providers):
        return {tool for p in providers for tool in self.manifests[p]["operations"].values()}

    def test_each_provider_selects_only_its_adapter(self):
        for provider in self.manifests:
            selected = context.select_provider(self.tools(provider), manifests=self.manifests)
            self.assertEqual(provider, selected["provider"])
            self.assertEqual(f".{provider}/harness/Provider_Adapter.md", selected["adapter"])

    def test_none_ambiguous_and_conflicting_declarations_block(self):
        for tools, declared in ((set(), None), (self.tools("claude", "codex"), None),
                                (self.tools("codex"), "claude"), (self.tools("codex"), "unknown")):
            with self.assertRaises(ValueError):
                context.select_provider(tools, declared, self.manifests)

    def test_declared_available_provider_resolves_multiple(self):
        result = context.select_provider(self.tools("claude", "codex"), "codex", self.manifests)
        self.assertEqual("codex", result["provider"])

    def test_each_missing_required_operation_blocks(self):
        for operation in context.REQUIRED:
            tools = self.tools("codex") - {f"codex.{operation}"}
            with self.assertRaises(ValueError):
                context.select_provider(tools, "codex", self.manifests)

    def test_default_antigravity_candidates_are_not_verified_operations(self):
        names = {"define_subagent", "invoke_subagent", "send_message", "conversationId"}
        with self.assertRaises(ValueError):
            context.select_provider(names, "antigravity")

    def test_codex_maps_exposed_collaboration_tools(self):
        tools = {"collaboration.spawn_agent", "collaboration.followup_task", "collaboration.send_message", "collaboration.wait_agent"}
        self.assertEqual("codex", context.select_provider(tools)["provider"])

    def test_runtime_roots_are_provider_local_and_reject_unsafe_identities(self):
        paths = {context.runtime_root(p, r, s) for p in self.manifests for r in ("run1", "run2") for s in ("ST-1", "ST-2")}
        self.assertEqual(3, len(paths))
        for provider in self.manifests:
            self.assertEqual(context.runtime_root(provider, "run1", "ST-1"),
                             context.runtime_root(provider, "run2", "ST-2"))
        for provider in self.manifests:
            self.assertEqual(f".{provider}/agents/working", context.runtime_root(provider, "run1", "ST-1"))
        for parts in (("codex", "../bad", "ST-1"), ("codex", "run1", "../../bad"), ("unknown", "run1", "ST-1")):
            with self.assertRaises(ValueError):
                context.runtime_root(*parts)


class RuntimeAndSkeletonTests(unittest.TestCase):
    def test_command_roots_preserve_provider_singletons_across_runs(self):
        roots = {context.command_root(p, r, c) for p in ("claude", "codex") for r in ("run1", "run2") for c in ("analyst", "audit-agent-files", "build-software")}
        self.assertEqual(2, len(roots))
        for provider in ("claude", "codex"):
            self.assertEqual(context.command_root(provider, "run1", "analyst"),
                             context.command_root(provider, "run2", "analyst"))
        self.assertEqual(".claude/agents", context.command_root("claude", "run1", "analyst"))
        for command in ("../audit", "/absolute", "audit/other"):
            with self.assertRaises(ValueError):
                context.command_root("codex", "run1", command)

    def test_missing_or_foreign_provider_configuration_blocks(self):
        from unittest.mock import patch
        for configuration in ({}, {"PROVIDER_ROOT": ".codex", "RUNTIME_ROOT": ".claude/agents/working", "COMMAND_ROOT": ".codex/agents"}):
            with patch.object(context.json, "loads", return_value=configuration):
                with self.assertRaises(ValueError):
                    context.state_bindings("codex")
        with patch.object(context.Path, "read_text", side_effect=FileNotFoundError):
            with self.assertRaises(FileNotFoundError):
                context.state_bindings("codex")

    def test_worker_packet_blocks_missing_unresolved_and_foreign_paths(self):
        expected = context.state_bindings("antigravity")
        for bindings in (None, {}, dict(expected, RUNTIME_ROOT="{RUNTIME_ROOT}"),
                         context.state_bindings("codex")):
            with self.assertRaises(ValueError):
                context.validate_state_bindings("antigravity", bindings)
        self.assertEqual(expected, context.validate_state_bindings("antigravity", expected))

    def test_selection_supplies_concrete_provider_bindings(self):
        tools = {"collaboration.spawn_agent", "collaboration.followup_task", "collaboration.send_message", "collaboration.wait_agent"}
        self.assertEqual(context.state_bindings("codex"), context.select_provider(tools)["bindings"])
        sprint = (ROOT / ".mt-agent-devkit/workflows/Sprint_Workflow.md").read_text(encoding="utf-8")
        self.assertIn("{RUNTIME_ROOT}/tmp/sprint_pipeline_state.md", sprint)
        self.assertNotIn("sprint_story_index", sprint)

    def test_rendered_skeleton_ci_matches_each_pinned_legacy_target(self):
        base = "62349287bc9835093a02586d8658993ba8ac685b"
        files = ("shared/CI_Bootstrap_Conventions.md", "java/Java_Skeleton_REST_Service.md", "java/Java_Skeleton_Library.md", "java/Java_Skeleton_Conventions.md")
        import re
        def generation_fragments(text):
            # Compare every fenced emitted artifact and inline CI trigger, not scaffold helpers.
            fences = re.findall(r"```[^\n]*\n(.*?)```", text, re.S)
            inline = [line for line in text.splitlines() if "paths-ignore:" in line]
            return fences, inline
        for provider in ("claude", "antigravity"):
            for relative in files:
                before = subprocess.run(("git", "show", f"{base}:.{provider}/agents/working/skeletons/{relative}"), cwd=ROOT, capture_output=True, check=True).stdout.decode("utf-8")
                source = (ROOT / ".mt-agent-devkit/skeletons" / relative).read_text(encoding="utf-8")
                rendered = skeletons.render(source, f".{provider}")
                with self.subTest(provider=provider, source=relative):
                    self.assertEqual(generation_fragments(before), generation_fragments(rendered))
                    self.assertNotIn("{LIFECYCLE_ROOT}", rendered)
        self.assertEqual(skeletons.render("paths-ignore: ['{LIFECYCLE_ROOT}/**']", ".codex"), "paths-ignore: ['.codex/**']")
        with self.assertRaises(ValueError):
            skeletons.render("{LIFECYCLE_ROOT}", ".unknown")

    def test_missing_legacy_instruction_and_invalid_runtime_binding_fail(self):
        fixture = ROOT / "scripts/test/fixtures/bad/internal_missing_instruction.md"
        errors = validator.reference_errors(fixture.read_text(encoding="utf-8"), fixture.name)
        self.assertTrue(any("dangling executable legacy reference" in e for e in errors))
        for text in ("Read `{UNKNOWN_ROOT}/tmp/state.md`", "Read `{COMMAND_ROOT}/instructions/missing.md`", "Read `{RUN_ROOT}/tmp/../../other.md`"):
            self.assertTrue(validator.reference_errors(text, "fixture.md"))
        self.assertFalse(validator.reference_errors("Write `{COMMAND_ROOT}/tmp/analyst_workflow_state.md`", "fixture.md"))
        adapter = "Read `{PROVIDER_ROOT}/harness/Provider_Adapter.md`"
        self.assertFalse(validator.reference_errors(adapter, "fixture.md"))
        with tempfile.TemporaryDirectory() as tmp:
            fake_root = Path(tmp)
            for provider in ("claude", "antigravity", "codex"):
                path = fake_root / f".{provider}/harness/Provider_Adapter.md"
                path.parent.mkdir(parents=True)
                path.write_text("adapter", encoding="utf-8")
            self.assertFalse(validator.reference_errors(adapter, "fixture.md", root=fake_root))
            path.unlink()
            self.assertTrue(validator.reference_errors(adapter, "fixture.md", root=fake_root))
        for reference in ("{PROVIDER_ROOT}/harness/Missing.md", "{LIFECYCLE_ROOT}/harness/Provider_Adapter.md"):
            self.assertTrue(validator.reference_errors(reference, "fixture.md"))
        self.assertTrue(validator.reference_errors("Read `.claude/agents/working/instructions/missing.md`", "lifecycle.md", target_lifecycle=True))
        self.assertFalse(validator.reference_errors("Write `{TARGET_PROJECT}/.claude/settings.json`", "lifecycle.md", target_lifecycle=True))
        for marker in ("target paths", "Released target"):
            self.assertTrue(validator.reference_errors(marker + " `.mt-agent-devkit/scripts/nonexistent.py`", "lifecycle.md", target_lifecycle=True))
        self.assertFalse(validator.reference_errors("Released target `.mt-agent-devkit/scripts/sync.py`", "lifecycle.md", target_lifecycle=True))

    def test_internal_bindings_are_rejected_in_distributed_templates(self):
        spec = importlib.util.spec_from_file_location("template_validator", ROOT / "scripts/validate_templates.py")
        template_validator = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(template_validator)
        for source, expected in ((".claude/agents/workflows/Build_Software_Workflow.md", 0),
                                 (".claude/agents/templates/workflows/Fixture_template.md", 1)):
            findings = []
            template_validator.check_placeholders(ROOT / source, ["Write `{COMMAND_ROOT}/tmp/state.md`"], [False], findings)
            self.assertEqual(expected, len(findings))

    def test_real_active_command_sources_use_registered_roots_and_canonical_role(self):
        analyst = (ROOT / ".mt-agent-devkit/workflows/commands/Analyst_Workflow.md").read_text(encoding="utf-8")
        audit = (ROOT / ".mt-agent-devkit/workflows/commands/Audit_Agent_Files_Workflow.md").read_text(encoding="utf-8")
        self.assertIn("{COMMAND_ROOT}/tmp/analyst_workflow_state.md", analyst)
        self.assertIn(".mt-agent-devkit/instructions/business_analyst_instructions.md", analyst)
        self.assertNotIn(".claude/agents/tmp/", analyst)
        self.assertIn("{COMMAND_ROOT}/internal/audit_report_", audit)
        self.assertNotIn(".claude/agents/internal/", audit)


class SectionAndWrapperTests(unittest.TestCase):
    def test_cli_emits_unicode_through_ascii_windows_pipe(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "scripts/test") as tmp:
            path = Path(tmp) / "unicode.md"
            path.write_text("## 1. Unicode\n≤ — résumé\n## 2. Next\n", encoding="utf-8")
            env = dict(os.environ, PYTHONIOENCODING="ascii")
            result = subprocess.run((sys.executable, str(ROOT / ".mt-agent-devkit/scripts/read_section.py"), str(path), r"^## [0-9]+\.", r"^## 1\."), capture_output=True, env=env)
            self.assertEqual(0, result.returncode, result.stderr)
            self.assertIn("≤ — résumé", result.stdout.decode("utf-8"))
            self.assertNotIn("## 2.", result.stdout.decode("utf-8"))

    def test_real_canonical_and_legacy_wrapper_extract_only_triggered_section(self):
        canonical = ROOT / ".mt-agent-devkit/rules/Agent_Common_Read_On_Demand.md"
        legacy = ROOT / ".antigravity/agents/working/rules/Agent_Common_Read_On_Demand.md"
        marker = r"^## ([0-9]+[a-z]?\.|Version)"
        a = sections.extract(canonical, marker, r"^## 5\.")
        b = sections.extract(legacy, marker, r"^## 5\.")
        self.assertEqual(a, b)
        self.assertIn("## 5.", a)
        self.assertNotIn("## 6.", a)
        self.assertNotIn("## 1.", a)

    def test_missing_or_ambiguous_section_fails(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "scripts/test") as tmp:
            path = Path(tmp) / "rules.md"
            path.write_text("## 1. First\nA\n## 2. Next\nB\n")
            for target in (r"^## 9\.", r"^## [12]\."):
                with self.assertRaises(ValueError):
                    sections.extract(path, r"^## [0-9]+\.", target)

    def test_bootstrap_wrapper_requires_full_canonical_read(self):
        entry = {"source": ".claude/agents/working/rules/Agent_Common_Bootstrap.md", "destination": ".mt-agent-devkit/rules/Agent_Common_Bootstrap.md"}
        text = wrappers.render(entry)
        self.assertIn("Reading this\nwrapper alone does not satisfy", text)
        self.assertIn("Read the canonical bootstrap in full", text)
        pipeline = (ROOT / ".mt-agent-devkit/workflows/Shared_Pipeline_Stages.md").read_text(encoding="utf-8")
        self.assertIn("## Worker Entry Read Contract", pipeline)
        self.assertIn("include this contract verbatim", pipeline)
        self.assertIn("only preparatory shell exception", pipeline)
        self.assertIn("persisted", pipeline)
        for role in ("developer", "technical_lead", "qa"):
            instruction = (ROOT / f".mt-agent-devkit/instructions/{role}_instructions.md").read_text(encoding="utf-8")
            self.assertIn("before any shell command", instruction)
            self.assertIn("Claude: `Read`", instruction)
            if role == "developer":
                self.assertNotIn("| Story Standard (Dev)", instruction)
                self.assertIn("`dev-core`", instruction)
                self.assertIn("## Load Map", instruction)
                self.assertIn("Standing Checks", instruction)
            elif role == "technical_lead":
                self.assertNotIn("Story_Standard_TL", instruction)
                self.assertIn("`tl-core`", instruction)
                self.assertIn("## Load Map", instruction)
                self.assertIn("Standing Checks", instruction)
            else:
                self.assertNotIn("Story_Standard_QA", instruction)
                self.assertNotIn("QA_Rules_", instruction)
                self.assertIn("`qa-core`", instruction)
                self.assertIn("## Load Map", instruction)
                self.assertIn("Standing Checks", instruction)
        bootstrap = (ROOT / ".mt-agent-devkit/rules/Agent_Common_Bootstrap.md").read_text(encoding="utf-8")
        self.assertIn("On-demand section extraction remains bounded", bootstrap)
        self.assertIn("preloaded summaries do not satisfy", bootstrap)


    def test_on_demand_wrapper_never_full_loads(self):
        entry = {"source": ".claude/agents/working/rules/Agent_Common_Read_On_Demand.md", "destination": ".mt-agent-devkit/rules/Agent_Common_Read_On_Demand.md"}
        text = wrappers.render(entry)
        self.assertIn("Read only the triggered numbered section", text)
        self.assertIn("Do not load the complete on-demand file", text)
        self.assertNotIn("in full", text)

    def test_all_wrappers_match_generated_owner(self):
        inventory = json.loads((ROOT / ".mt-agent-devkit/contracts/migration-inventory.json").read_text())
        for entry in inventory["files"]:
            if entry["ownership"] == "generated-wrapper":
                with self.subTest(source=entry["source"]):
                    self.assertEqual(wrappers.render(entry), (ROOT / entry["source"]).read_text(encoding="utf-8"))


class CodexReceiptPersistenceTests(unittest.TestCase):
    def setUp(self):
        # Reuse the bounded routing fixture, not an operational worker's state.
        from scripts.test import test_read_manifest as fixtures
        fixture = fixtures.RoutingTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.root = fixture.root
        helper_spec = importlib.util.spec_from_file_location(
            "codex_receipts", ROOT / ".codex/harness/persist_read_receipts.py")
        self.helper = importlib.util.module_from_spec(helper_spec)
        helper_spec.loader.exec_module(self.helper)
        self.routing = self.helper.routing
        self.manifest = fixture.build(session_state="same", delta=fixture.delta())
        self.manifest_source = ".codex/agents/working/tmp/manifest.json"
        self.receipts_source = ".codex/agents/working/tmp/attestations.json"
        self.path = self.root / self.manifest_source
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.write(self.manifest_source, self.manifest)
        self.receipt = self.routing.attest(
            self.root, self.manifest, "bootstrap",
            returned_complete=True, truncation_recovered=True)
        self.write(self.receipts_source, [self.receipt])

    def write(self, source, value):
        path = self.root / source
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value), encoding="utf-8")

    def persist(self):
        return self.helper.persist(self.root, self.manifest_source, self.receipts_source)

    def test_same_session_receipt_rebuilds_omissions_and_keeps_context_reads(self):
        self.assertEqual("PASS", self.persist()["status"])
        result = self.routing.validate(self.root, self.routing.load(self.path))
        self.assertIn("bootstrap", {entry["id"] for entry in result["omitted"]})
        self.assertNotIn("bootstrap", {entry["id"] for entry in result["reads"]})
        self.assertTrue({"context_story", "context_decisions", "context_delta"}
                        <= {entry["id"] for entry in result["reads"]})

    def test_fresh_and_expired_sessions_keep_mandatory_reads(self):
        for state in ("fresh", "expired"):
            with self.subTest(state=state):
                self.manifest["request"]["session_state"] = state
                fresh = self.routing.build(self.root, self.manifest["request"])
                self.write(self.manifest_source, fresh)
                self.persist()
                result = self.routing.validate(self.root, self.routing.load(self.path))
                self.assertEqual([], result["omitted"])
                self.assertIn("bootstrap", {entry["id"] for entry in result["reads"]})

    def test_retry_is_idempotent_without_replacing_manifest_again(self):
        from unittest.mock import patch
        self.persist()
        before = self.path.read_bytes()
        with patch.object(self.helper.os, "replace") as replace:
            self.persist()
        replace.assert_not_called()
        self.assertEqual(before, self.path.read_bytes())
        self.assertEqual(1, len(self.routing.load(self.path)["receipts"]))

    def test_invalid_attestations_preserve_original_manifest(self):
        before = self.path.read_bytes()
        for field, value in (("session", "another-worker"), ("provider", "claude"),
                             ("content_sha256", "0" * 64),
                             ("coverage", {"kind": "section", "section": "1"}),
                             ("returned_coverage", "partial"),
                             ("truncation_recovered", False)):
            with self.subTest(field=field):
                self.write(self.receipts_source, [{**self.receipt, field: value}])
                with self.assertRaises(self.routing.Blocked):
                    self.persist()
                self.assertEqual(before, self.path.read_bytes())
        self.write(self.receipts_source, [self.receipt, {**self.receipt, "session": "other"}])
        with self.assertRaises(self.routing.Blocked):
            self.persist()
        self.assertEqual(before, self.path.read_bytes())

    def test_outside_runtime_or_other_layout_is_rejected(self):
        before = self.path.read_bytes()
        self.write("docs/receipts.json", [self.receipt])
        for source in ("docs/receipts.json", "../outside.json"):
            with self.subTest(source=source), self.assertRaises(self.routing.Blocked):
                self.helper.persist(self.root, self.manifest_source, source)
        with self.assertRaises(self.routing.Blocked):
            self.helper.persist(self.root, self.manifest_source, self.manifest_source)
        self.assertEqual(before, self.path.read_bytes())
        for field, value in (("layout", "target"), ("provider", "claude")):
            candidate = json.loads(json.dumps(self.manifest))
            candidate["request"][field] = value
            self.write(self.manifest_source, candidate)
            original = self.path.read_bytes()
            with self.assertRaises(self.routing.Blocked):
                self.persist()
            self.assertEqual(original, self.path.read_bytes())

    def test_replace_failure_preserves_manifest_and_cleans_temporary_file(self):
        from unittest.mock import patch
        before = self.path.read_bytes()
        with patch.object(self.helper.os, "replace", side_effect=OSError("simulated failure")):
            with self.assertRaises(OSError):
                self.persist()
        self.assertEqual(before, self.path.read_bytes())
        self.assertEqual([], list(self.path.parent.glob(".receipts-*.tmp")))

    def test_manual_stale_lists_and_changed_sources_block_before_persistence(self):
        stale = {**self.manifest, "receipts": [self.receipt]}
        self.write(self.manifest_source, stale)
        before = self.path.read_bytes()
        with self.assertRaisesRegex(self.routing.Blocked, "canonical requirement"):
            self.persist()
        self.assertEqual(before, self.path.read_bytes())
        self.write(self.manifest_source, self.manifest)
        source = self.root / self.receipt["source"]
        source.write_bytes(source.read_bytes() + b"\nChanged guidance.\n")
        before = self.path.read_bytes()
        with self.assertRaises(self.routing.Blocked):
            self.persist()
        self.assertEqual(before, self.path.read_bytes())


class MigrationPreservationTests(unittest.TestCase):
    def test_untracked_agent_memory_may_be_absent_but_other_sources_may_not(self):
        from unittest.mock import patch
        inventory = json.loads((ROOT / ".mt-agent-devkit/contracts/migration-inventory.json").read_text())
        memory = [e["source"] for e in inventory["files"] if validator.local_only(e)]
        other = next(e["source"] for e in inventory["files"] if e["ownership"] == "preserved-history" and not validator.local_only(e))
        self.assertTrue(memory)
        absent = {*memory, other}
        original = Path.exists
        def exists(path):
            return False if path.is_relative_to(ROOT) and path.relative_to(ROOT).as_posix() in absent else original(path)
        with patch.object(Path, "exists", exists):
            findings = validator.validate()
        self.assertEqual([f"missing inventory source/destination: {other}"], [f for f in findings if f.startswith("missing inventory")])

    def test_future_release_template_and_history_edits_are_not_frozen_by_ci(self):
        from unittest.mock import patch
        inventory = json.loads((ROOT / ".mt-agent-devkit/contracts/migration-inventory.json").read_text())
        history = next(e["source"] for e in inventory["files"] if e["ownership"] == "preserved-history" and not validator.local_only(e))
        template = next(p.relative_to(ROOT).as_posix() for p in (ROOT / ".claude/agents/templates").rglob("*.md"))
        changed = {"VERSION", template, history}
        original = Path.read_bytes
        def changed_bytes(path):
            data = original(path)
            return data + b"\nfuture legitimate update\n" if path.relative_to(ROOT).as_posix() in changed else data
        with patch.object(Path, "read_bytes", changed_bytes):
            self.assertEqual([], validator.validate())
            findings = validator.validate(migration_preservation=True)
        self.assertIn("Phase 2/release boundary violated: VERSION", findings)
        self.assertIn(f"Phase 2/release boundary violated: {template}", findings)
        self.assertIn(f"preserved history/helper changed: {history}", findings)

    def test_live_reference_checks_remain_enabled_without_frozen_audit(self):
        from unittest.mock import patch
        original = Path.read_text
        def broken_reference(path, *args, **kwargs):
            text = original(path, *args, **kwargs)
            if path == ROOT / ".mt-agent-devkit/contracts/Provider_Contract.md":
                text += "\nRead `.mt-agent-devkit/rules/missing_review_fixture.md`\n"
            return text
        with patch.object(Path, "read_text", broken_reference):
            self.assertTrue(any("missing_review_fixture" in e for e in validator.validate()))


class AgentSecuritySkillTests(unittest.TestCase):
    """ST-000287: shared agent-security skill, generated Common copies, orchestrator load."""
    blocks = load("generate_common_blocks")
    SKILL = ".mt-agent-devkit/skills/agent-security/SKILL.md"

    def skill(self):
        return (ROOT / self.SKILL).read_text(encoding="utf-8")

    def test_skill_has_frontmatter_three_parts_and_size_budget(self):
        text = self.skill()
        self.assertEqual(wrappers.skill_frontmatter(text)["name"], "agent-security")
        for heading in ("## A. Secret Handling", "## B. External Content Handling", "## C. Orchestrator Shell Authority"):
            self.assertIn(heading, text)
        self.assertEqual(["A", "B"], sorted(self.blocks.parts(text)))
        self.assertIn(".mt-agent-devkit/rules/Agent_Common_Shell_Safety.md", text)
        self.assertLessEqual(len(text.encode("utf-8")), 2500)

    def test_common_copies_match_parts_a_and_b_and_never_inline_part_c(self):
        parts = self.blocks.parts(self.skill())
        rows = [b for b in self.blocks.BLOCKS if b.skill == "agent-security"]
        self.assertEqual(8, len(rows))  # Core and Bootstrap, internal and Phase 2, parts A and B.
        self.assertEqual({"internal", "phase2"}, {b.layer for b in rows})
        self.assertEqual([], self.blocks.findings(ROOT))
        for row in rows:
            target = (ROOT / row.target).read_text(encoding="utf-8")
            with self.subTest(target=row.target, part=row.part):
                self.assertIn(self.blocks.begin(row) + parts[row.part] + self.blocks.end(row), target)
                self.assertIn("edit " + self.SKILL, self.blocks.begin(row))
            self.assertNotIn("Orchestrator Shell Authority", target)
            self.assertNotIn("part C", target)

    def test_skill_renderer_emits_frontmatter_and_single_pointer(self):
        entry = {"source": ".codex/skills/agent-security/SKILL.md", "destination": self.SKILL, "renderer": "skill"}
        text = wrappers.render(entry)
        self.assertEqual(wrappers.skill_frontmatter(text), wrappers.skill_frontmatter(self.skill()))
        self.assertEqual(1, text.count(self.SKILL))
        self.assertNotIn("Secret Handling", text)
        with self.assertRaises(ValueError):
            wrappers.render({**entry, "source": ".codex/skills/other/SKILL.md"})
        with self.assertRaises(ValueError):
            wrappers.skill_frontmatter("---\nname: x\n---\n")

    def test_every_provider_has_internal_and_bundle_wrapper(self):
        inventory = json.loads((ROOT / ".mt-agent-devkit/contracts/migration-inventory.json").read_text())
        self.assertEqual([], validator.skill_errors(ROOT, inventory["files"], wrappers))
        manifest = json.loads((ROOT / ".mt-agent-devkit/distribution/phase2/bundle/deployment.json").read_text())
        files = {f["destination"]: f for f in manifest["files"]}
        self.assertEqual((files[self.SKILL]["owner"], files[self.SKILL]["ownership"]), ("shared", "managed"))
        for provider in ("claude", "antigravity", "codex"):
            wrapper = f".{provider}/skills/agent-security/SKILL.md"
            self.assertTrue((ROOT / wrapper).is_file())
            self.assertEqual(files[wrapper]["providers"], [provider])
        broken = [e for e in inventory["files"] if e["source"] != ".codex/skills/agent-security/SKILL.md"]
        self.assertIn("missing generated skill wrapper inventory entry: .codex/skills/agent-security/SKILL.md",
                      validator.skill_errors(ROOT, broken, wrappers))

    def test_orchestrator_loads_skill_before_first_issue_or_pr_read(self):
        self.assertEqual([], validator.orchestrator_security_errors(ROOT))
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        for relative in validator.ORCHESTRATOR_SOURCES:
            text = (ROOT / relative).read_text(encoding="utf-8")
            (root / relative).parent.mkdir(parents=True, exist_ok=True)
            (root / relative).write_text("Run `gh issue view 1` first.\n" + text, encoding="utf-8")
        errors = validator.orchestrator_security_errors(root)
        self.assertEqual(len(validator.ORCHESTRATOR_SOURCES), len(errors))
        self.assertTrue(all("before the first issue/PR read" in e for e in errors))


class CommonSkillsTests(unittest.TestCase):
    """ST-000307: common skills own the absorbed Common text; generate_common_blocks.py keeps the copies."""
    blocks = load("generate_common_blocks")
    RULES = ".mt-agent-devkit/rules/"

    def fixture(self):
        """Both skill layers and every mapped target, copied into a temporary root."""
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        files = {b.target for b in self.blocks.BLOCKS}
        for layer in (self.blocks.INTERNAL_SKILLS, self.blocks.PHASE2_SKILLS):
            files |= {p.relative_to(ROOT).as_posix() for p in (ROOT / layer).glob("*/SKILL*.md")}
        for relative in files:
            (root / relative).parent.mkdir(parents=True, exist_ok=True)
            (root / relative).write_bytes((ROOT / relative).read_bytes())
        return root

    def edit(self, root, relative, old, new):
        path = root / relative
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text)
        path.write_text(text.replace(old, new, 1), encoding="utf-8")

    def test_eighteen_skills_frontmatter_budget_requires_and_wrappers(self):
        self.assertEqual(18, len(validator.COMMON_SKILLS))
        inventory = {e["source"]: e for e in json.loads((ROOT / ".mt-agent-devkit/contracts/migration-inventory.json").read_text())["files"]}
        for name in validator.COMMON_SKILLS:
            with self.subTest(skill=name):
                text = (ROOT / f".mt-agent-devkit/skills/{name}/SKILL.md").read_text(encoding="utf-8")
                self.assertEqual(name, wrappers.skill_frontmatter(text)["name"])
                self.assertLessEqual(len(text.encode("utf-8")), 4000)
                self.assertEqual(1, len(validator.REQUIRES.findall(text)))
                for provider in validator.PROVIDERS:
                    entry = inventory[f".{provider}/skills/{name}/SKILL.md"]
                    self.assertEqual(("skill", f".mt-agent-devkit/skills/{name}/SKILL.md"), (entry["renderer"], entry["destination"]))
        self.assertEqual([], validator.skill_reference_errors(ROOT))

    def test_every_design_7b_target_holds_its_generated_blocks(self):
        self.assertEqual([], self.blocks.findings(ROOT))
        internal = {(b.target.removeprefix(self.RULES), b.block) for b in self.blocks.BLOCKS if b.layer == "internal"}
        expected = {
            "Agent_Common_Bootstrap.md": {"pre-work part read-order", "working-record part format", "pre-work part resume", "agent-security part A",
                                          "token-efficiency part conventions", "agent-security part B", "shell-rules part rules",
                                          "retro part detection", "retro-contribution part orchestration"},
            "Agent_Common_Read_On_Demand.md": {"agent-memory part facts", "troubleshooting part format", "troubleshooting part protocol",
                                               "retro-contribution part writing", "handoff part state", "credential-gate part gate", "agent-memory part two-tier"},
            "Agent_Common_Core.md": {"agent-security part A", "agent-security part B", "token-efficiency part conventions",
                                     "retro part detection", "retro-contribution part orchestration"},
            "Agent_Common_Shell_Safety.md": {"shell-rules part safety"},
            "Agent_Common_Working_Record.md": {"working-record part format"},
            "Agent_Common_Memory.md": {"agent-memory part facts", "troubleshooting part format", "agent-memory part two-tier"},
            "Agent_Common_Retro.md": {"retro-contribution part writing"},
            "Agent_Common_Troubleshooting.md": {"troubleshooting part protocol"},
            "Agent_Common_Credential_Gate.md": {"credential-gate part gate"},
            "Agent_Common_Stage_Transition.md": {"handoff part state"},
        }
        self.assertEqual({(f, b) for f, names in expected.items() for b in names}, internal)
        for row in self.blocks.BLOCKS:
            if row.layer == "internal":
                self.assertTrue(self.blocks.source(row.skill, "internal").startswith(".mt-agent-devkit/skills/"))

    def test_generated_sections_hold_no_leftover_text_and_balanced_fences(self):
        """Text outside the blocks of a generated section is a second owner (fix round 1)."""
        allowed = {"Interruption, blocking, multi-session continuation or clearing a recorded blocker, watch-out or in-progress entry activates this capability."}
        for target in sorted({b.target for b in self.blocks.BLOCKS}):
            text = (ROOT / target).read_text(encoding="utf-8")
            self.assertEqual(0, len(re.findall(r"^```", text, re.M)) % 2, target)
            # A `## Version` footer (Phase 2 templates) is its own section, not part of the last one.
            for section in re.split(r"(?m)^(?=## (?:[0-9]+[a-z]?\.|Version))", text)[1:]:
                if "BEGIN GENERATED" not in section:
                    continue
                rest = re.sub(r"(?s)<!-- BEGIN GENERATED (.+?):.*?<!-- END GENERATED \1 -->\n", "", section)
                leftover = [line for line in rest.splitlines()[1:] if line.strip() not in ("", "---")
                            and not any(line.startswith(a) for a in allowed)]
                self.assertEqual([], leftover, f"{target}: {section.splitlines()[0]}")

    def test_check_fails_on_differing_block_and_write_repairs_it(self):
        root = self.fixture()
        target = self.RULES + "Agent_Common_Read_On_Demand.md"
        self.edit(root, target, "Do not resume the blocked task", "Resume the blocked task")
        self.assertEqual([f"{target}: generated block differs from its part: troubleshooting part protocol"], self.blocks.findings(root))
        self.assertEqual([], self.blocks.findings(root, write=True))
        self.assertEqual((ROOT / target).read_bytes(), (root / target).read_bytes())

    def test_check_fails_on_missing_block(self):
        root = self.fixture()
        target = self.RULES + "Agent_Common_Stage_Transition.md"
        row = next(b for b in self.blocks.BLOCKS if b.target == target)
        text = (root / target).read_text(encoding="utf-8")
        start, end = text.index(self.blocks.begin(row)), text.index(self.blocks.end(row)) + len(self.blocks.end(row))
        (root / target).write_text(text[:start] + text[end:], encoding="utf-8")
        self.assertEqual([f"{target}: generated block missing: handoff part state"], self.blocks.findings(root))
        self.assertEqual([f"{target}: generated block missing: handoff part state"], self.blocks.findings(root, write=True))

    def test_check_fails_on_duplicated_block(self):
        root = self.fixture()
        target = self.RULES + "Agent_Common_Credential_Gate.md"
        row = next(b for b in self.blocks.BLOCKS if b.target == target)
        text = (root / target).read_text(encoding="utf-8")
        block = text[text.index(self.blocks.begin(row)):text.index(self.blocks.end(row)) + len(self.blocks.end(row))]
        (root / target).write_text(text + "\n" + block, encoding="utf-8")
        self.assertEqual([f"{target}: generated block duplicated: credential-gate part gate"], self.blocks.findings(root))

    def test_check_fails_on_part_with_no_target(self):
        root = self.fixture()
        skill = ".mt-agent-devkit/skills/clean-code/SKILL.md"
        self.edit(root, skill, "## 1. Meaningful Names\n", "## 1. Meaningful Names\n\n<!-- part: names -->\nUnmapped.\n<!-- /part: names -->\n")
        self.assertEqual([f"{skill}: part names has no target"], self.blocks.findings(root))

    def test_check_fails_on_unmapped_block_doubly_marked_part_and_template_copy_drift(self):
        root = self.fixture()
        target = self.RULES + "Agent_Common_Retro.md"
        stray = self.blocks.row("clean-code", "names", "internal", target)
        self.edit(root, target, "---\n", "---\n" + self.blocks.begin(stray) + "x\n" + self.blocks.end(stray))
        skill = ".mt-agent-devkit/skills/handoff/SKILL.md"
        self.edit(root, skill, "<!-- /part: state -->\n", "<!-- /part: state -->\n<!-- part: state -->\nx\n<!-- /part: state -->\n")
        template = self.blocks.source("agent-security", "phase2")
        (root / template).write_text((root / template).read_text(encoding="utf-8") + "drift\n", encoding="utf-8")
        errors = self.blocks.findings(root)
        self.assertIn(f"{target}: generated block clean-code part names is not in the mapping table", errors)
        self.assertIn(f"{skill}: part marked more than once: state", errors)
        self.assertIn(f"{template}: differs from {self.blocks.source('agent-security', 'internal')}", errors)

    def test_old_generator_is_gone_and_callers_use_the_new_one(self):
        self.assertFalse((ROOT / ".mt-agent-devkit/scripts/generate_security_blocks.py").exists())
        for relative in ("scripts/validate_internal_harness.py", ".github/workflows/validate-templates.yml"):
            text = (ROOT / relative).read_text(encoding="utf-8")
            self.assertIn("generate_common_blocks.py", text)
            self.assertNotIn("generate_security_blocks", text)

    def test_undistributed_skills_are_exempt_only_from_distribution_checks(self):
        # ST-000310 ships every common and Developer skill except change-metadata (internal only, B5);
        # ST-000329 ships the Technical Lead skills and ST-000332 the QA skills too.
        self.assertEqual(frozenset({"change-metadata"}), validator.UNDISTRIBUTED_SKILLS)
        self.assertFalse((ROOT / validator.SKILL_TEMPLATES / "change-metadata").exists())
        self.assertEqual([], validator.skill_template_errors(ROOT, wrappers))
        inventory = json.loads((ROOT / ".mt-agent-devkit/contracts/migration-inventory.json").read_text())["files"]
        broken = [e for e in inventory if e["source"] != ".claude/skills/retro/SKILL.md"]
        self.assertIn("missing generated skill wrapper inventory entry: .claude/skills/retro/SKILL.md",
                      validator.skill_errors(ROOT, broken, wrappers))


class PoSkillsTests(unittest.TestCase):
    """ST-000288: ten po-* skills replace the internal PO rules files."""
    citations_spec = importlib.util.spec_from_file_location("retired_citations", ROOT / "scripts/validate_retired_citations.py")
    citations = importlib.util.module_from_spec(citations_spec)
    citations_spec.loader.exec_module(citations)
    RETIRED = (".mt-agent-devkit/rules/Product_Owner_Rules_Bootstrap.md",
               ".mt-agent-devkit/rules/Product_Owner_Rules_Read_On_Demand.md",
               ".mt-agent-devkit/rules/Story_Standard_PO.md")

    def inventory(self):
        return json.loads((ROOT / ".mt-agent-devkit/contracts/migration-inventory.json").read_text(encoding="utf-8"))

    def fixture(self, *relatives):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        for relative in relatives:
            for source in ([ROOT / relative] if (ROOT / relative).is_file() else (ROOT / relative).rglob("*")):
                if source.is_file():
                    target = root / source.relative_to(ROOT)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(source.read_bytes())
        return root

    def test_ten_canonical_skills_with_internal_wrappers_and_budgets(self):
        self.assertEqual(10, len(validator.PO_SKILLS))
        self.assertEqual([], validator.skill_errors(ROOT, self.inventory()["files"], wrappers))
        self.assertEqual([], validator.skill_reference_errors(ROOT))
        for name in validator.PO_SKILLS:
            canonical = ROOT / f".mt-agent-devkit/skills/{name}/SKILL.md"
            text = canonical.read_text(encoding="utf-8")
            self.assertEqual(wrappers.skill_frontmatter(text)["name"], name)
            self.assertLessEqual(len(text.encode("utf-8")), 1500 if name == "po-core" else 4000)
            for provider in validator.PROVIDERS:
                wrapper = (ROOT / f".{provider}/skills/{name}/SKILL.md").read_text(encoding="utf-8")
                self.assertEqual(wrappers.skill_frontmatter(wrapper), wrappers.skill_frontmatter(text))
                self.assertIn(f".mt-agent-devkit/skills/{name}/SKILL.md", wrapper)
        self.assertIn("`agent-security`", (ROOT / ".mt-agent-devkit/skills/po-core/SKILL.md").read_text(encoding="utf-8"))
        story = (ROOT / ".mt-agent-devkit/skills/po-write-story/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("zero-padded to six digits", story)
        self.assertIn("Create the issue first", story)

    def test_requires_and_budget_failures_are_reported(self):
        root = self.fixture(".mt-agent-devkit/skills")
        skill = root / ".mt-agent-devkit/skills/po-comment/SKILL.md"
        skill.write_text(skill.read_text(encoding="utf-8").replace("**Requires:** `po-core`", "**Requires:** `po-missing`, `po-comment`"), encoding="utf-8")
        core = root / ".mt-agent-devkit/skills/po-core/SKILL.md"
        core.write_text(core.read_text(encoding="utf-8") + "x" * 400, encoding="utf-8")
        errors = validator.skill_reference_errors(root)
        self.assertIn("unresolved skill reference po-missing: .mt-agent-devkit/skills/po-comment/SKILL.md", errors)
        self.assertIn("skill requires itself: .mt-agent-devkit/skills/po-comment/SKILL.md", errors)
        self.assertIn("skill exceeds its 1500-byte budget: .mt-agent-devkit/skills/po-core/SKILL.md", errors)
        (root / ".mt-agent-devkit/skills/po-validate-ac/SKILL.md").unlink()
        self.assertIn("missing canonical PO skill: .mt-agent-devkit/skills/po-validate-ac/SKILL.md", validator.skill_reference_errors(root))

    def bundle(self):
        return json.loads((ROOT / ".mt-agent-devkit/distribution/phase2/bundle/deployment.json").read_text(encoding="utf-8"))

    def test_bundle_ships_po_skills_and_retires_old_po_templates(self):
        # ST-000289: shared canonical skill plus one wrapper per provider. ST-000290: old PO rules retire.
        manifest = self.bundle()
        live = {f["destination"]: f for f in manifest["files"] if f["phase"] != "retirement"}
        assets = {a["id"]: a for a in manifest["assets"]}
        for name in validator.PO_SKILLS:
            canonical = live[f".mt-agent-devkit/skills/{name}/SKILL.md"]
            self.assertEqual((canonical["owner"], canonical["ownership"], canonical["providers"]), ("shared", "managed", list(validator.PROVIDERS)))
            asset = assets[canonical["sources"][0]]
            template = ROOT / validator.SKILL_TEMPLATES / name / "SKILL_template.md"
            self.assertEqual(asset["sha256"], hashlib.sha256(template.read_bytes()).hexdigest())
            for provider in validator.PROVIDERS:
                wrapper = live[f".{provider}/skills/{name}/SKILL.md"]
                self.assertEqual((wrapper["owner"], wrapper["providers"], wrapper["phase"]), ("selected_provider", [provider], "discovery"))
        survivors = [f"skills/{name}" for name in validator.PO_SKILLS] + ["instructions/product_owner_instructions.md"]
        for survivor in survivors:  # Shared IDs carry no provider suffix, so they exist in every plan.
            self.assertEqual(live[".mt-agent-devkit/" + survivor + ("/SKILL.md" if survivor.startswith("skills/") else "")]["id"], survivor)
        records = {r["path"]: r for r in manifest["legacy_support"]["retirements"]}
        retiring = {f["destination"]: f for f in manifest["files"] if f["phase"] == "retirement"}
        for retired in self.RETIRED:
            name = Path(retired).name
            self.assertNotIn(retired, live)
            self.assertFalse((ROOT / ".mt-agent-devkit/distribution/phase2/templates/rules" / name.replace(".md", "_template.md")).exists())
            self.assertFalse(any(name.removesuffix(".md") in a["id"] for a in manifest["assets"]), name)
            shared = retiring[retired]
            self.assertEqual((shared["owner"], shared["ownership"], shared["providers"], shared["modes"], shared["required"]),
                             ("shared", "managed", list(validator.PROVIDERS), ["github", "strict"], False))
            self.assertEqual(records[retired]["after_verified_ids"], survivors)
            for provider in ("claude", "antigravity"):
                legacy = f".{provider}/agents/rules/{name}"
                self.assertEqual(sorted(f["modes"][0] for f in manifest["files"] if f["destination"] == legacy and f["phase"] == "retirement"), ["github", "strict"])
                self.assertEqual(records[legacy]["after_verified_ids"], survivors)
        for item in manifest["files"]:  # Every retirement entry sets `required` explicitly to False.
            if item["phase"] == "retirement":
                self.assertIs(item["required"], False, item["id"])
        self.assertEqual([], validator.skill_template_errors(ROOT, wrappers))

    def test_target_skill_templates_are_generic_and_mode_aware(self):
        for name in validator.PO_SKILLS:
            text = (ROOT / validator.SKILL_TEMPLATES / name / "SKILL_template.md").read_text(encoding="utf-8")
            self.assertNotIn("mycom08/mt-agent-devkit", text, name)
            self.assertNotIn("[DEVKIT]", text, name)
            self.assertNotIn("Project_Priming_Read_On_Demand", text, name)
            self.assertLessEqual(len(text.encode("utf-8")), 1500 if name == "po-core" else 4000)
        for name in ("po-comment", "po-plan-docs", "po-write-story", "po-roadmap-drain", "po-answer-questions", "po-promote-ready", "po-verify-close", "po-validate-ac"):
            self.assertIn("trict mode", (ROOT / validator.SKILL_TEMPLATES / name / "SKILL_template.md").read_text(encoding="utf-8"), name)
        instructions = (ROOT / ".mt-agent-devkit/distribution/phase2/templates/instructions/product_owner_instructions_template.md").read_text(encoding="utf-8")
        self.assertIn("Load `po-core`", instructions)
        self.assertIn("then the skill named in your assignment", instructions)
        for retired in ("Product_Owner_Rules_Bootstrap", "Product_Owner_Rules_Read_On_Demand", "Story_Standard_PO"):
            self.assertNotIn(retired, instructions)

    def test_bundle_and_template_skill_failures_are_reported(self):
        manifest = self.bundle()
        broken = json.loads(json.dumps(manifest))
        broken["files"] = [f for f in broken["files"] if f["destination"] not in (".codex/skills/po-core/SKILL.md", ".mt-agent-devkit/skills/po-comment/SKILL.md")]
        root = self.fixture(".mt-agent-devkit/skills", ".claude/skills", ".antigravity/skills", ".codex/skills",
                            ".mt-agent-devkit/distribution/phase2/bundle", validator.SKILL_TEMPLATES)
        (root / ".mt-agent-devkit/distribution/phase2/bundle/deployment.json").write_text(json.dumps(broken), encoding="utf-8")
        errors = validator.skill_errors(root, self.inventory()["files"], wrappers)
        self.assertIn("bundle lacks provider skill wrapper: .codex/skills/po-core/SKILL.md", errors)
        self.assertIn("bundle lacks shared managed canonical skill: .mt-agent-devkit/skills/po-comment/SKILL.md", errors)
        templates = root / validator.SKILL_TEMPLATES
        (templates / "po-validate-ac/SKILL_template.md").unlink()
        story = templates / "po-write-story/SKILL_template.md"
        story.write_text(story.read_text(encoding="utf-8").replace("name: po-write-story", "name: po-story") + "x" * 1000, encoding="utf-8")
        errors = validator.skill_template_errors(root, wrappers)
        self.assertIn(f"missing target skill template: {validator.SKILL_TEMPLATES}/po-validate-ac/SKILL_template.md", errors)
        self.assertIn(f"skill exceeds its 4000-byte budget: {validator.SKILL_TEMPLATES}/po-write-story/SKILL_template.md", errors)
        self.assertTrue(any(e.startswith(f"invalid target skill template: {validator.SKILL_TEMPLATES}/po-write-story") for e in errors), errors)
        self.assertTrue(any("unresolved skill reference po-validate-ac" in e for e in errors), errors)

    def test_fresh_install_per_provider_receives_po_skills(self):
        builder = validator.module("bundle_builder_289", ROOT / ".mt-agent-devkit/distribution/phase2/build_bundle.py")
        deployment = validator.module("bundle_deployment_289", ROOT / ".mt-agent-devkit/distribution/phase2/deployment.py")
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder); bundle = base / "bundle"; builder.build(ROOT, bundle)
            manifest = bundle / "deployment.json"
            source = dict(kind="local", tag=None, commit="a" * 40, snapshot_version="0.1.53-SNAPSHOT", manifest_sha256=deployment.digest(manifest.read_bytes()))
            for provider in validator.PROVIDERS:
                with self.subTest(provider=provider):
                    target = base / provider; target.mkdir()
                    bound = {"PROVIDER_ROOT": "." + provider, "RUNTIME_ROOT": "." + provider + "/agents", "COMMAND_ROOT": "." + provider + "/agents"}
                    entrypoint = "CLAUDE.md" if provider == "claude" else "AGENTS.md"
                    adaptations = {entrypoint: "# Fixture\n", ".mt-agent-devkit/context/Project_Priming.md": "# Fixture\n", ".mt-agent-devkit/context/Document_Index.md": "# Docs\n", ".gitignore": "# Ignore\n"}
                    plan = deployment.plan(target, manifest, source, "github", "repo", {provider: bound}, adaptations)
                    deployment.apply(target, plan); deployment.verify(target)
                    for name in validator.PO_SKILLS:
                        canonical = f".mt-agent-devkit/skills/{name}/SKILL.md"
                        self.assertEqual((target / canonical).read_bytes(), (ROOT / validator.SKILL_TEMPLATES / name / "SKILL_template.md").read_bytes())
                        wrapper = (target / f".{provider}/skills/{name}/SKILL.md").read_text(encoding="utf-8")
                        self.assertEqual(wrappers.skill_frontmatter(wrapper)["name"], name)
                        self.assertIn(canonical, wrapper)
                        for other in set(validator.PROVIDERS) - {provider}:
                            self.assertFalse((target / f".{other}/skills/{name}/SKILL.md").exists())

    def test_retired_files_and_wrappers_are_deleted_and_ledgered(self):
        inventory = self.inventory()
        retired = {item["source"] for item in inventory["retired"] if item["retired_by"] == "ST-000288"}
        self.assertEqual(6, len(retired))
        for source in retired | set(self.RETIRED):
            self.assertFalse((ROOT / source).exists(), source)
        self.assertFalse(retired & {e["source"] for e in inventory["files"]})
        for entry in inventory["files"]:
            self.assertFalse(set(entry["consumers"]) & set(self.RETIRED), entry["source"])
        instructions = (ROOT / ".mt-agent-devkit/instructions/product_owner_instructions.md").read_text(encoding="utf-8")
        self.assertIn("Load `po-core`", instructions)
        self.assertIn("then the skill named in your assignment", instructions)
        self.assertIn("## Selected Common Routing", instructions)

    def test_retired_citation_validator_scope(self):
        self.assertEqual([], self.citations.findings(ROOT))
        root = self.fixture(".mt-agent-devkit/rules/Agent_Common_Core.md", ".mt-agent-devkit/contracts/read-routing.json",
                            ".mt-agent-devkit/contracts/migration-inventory.json", ".claude/skills/po-core/SKILL.md", "CLAUDE.md")
        self.assertEqual([], self.citations.findings(root))  # The retirement ledger is out of scope.
        core = root / ".mt-agent-devkit/rules/Agent_Common_Core.md"
        core.write_text(core.read_text(encoding="utf-8") + "\nSee `Story_Standard_PO.md` §14 and PO Bootstrap §11a.\n"
                        "Legacy `Story_Standard_PO_template.md` stays frozen.\n", encoding="utf-8")
        wrapper = root / ".claude/skills/po-core/SKILL.md"
        wrapper.write_text(wrapper.read_text(encoding="utf-8") + "Product_Owner_Rules_Read_On_Demand §5\n", encoding="utf-8")
        registry = root / ".mt-agent-devkit/contracts/read-routing.json"
        data = json.loads(registry.read_text(encoding="utf-8"))
        data["tasks"]["closure"]["reads"][0]["source"] = ".mt-agent-devkit/rules/Product_Owner_Rules_Bootstrap.md"
        # ST-000289: target-layout alternatives are in scope too now both layouts route to the skills.
        data["tasks"]["closure"]["reads"][1]["layouts"] = {"target": {"source": ".mt-agent-devkit/rules/Story_Standard_PO.md"}}
        registry.write_text(json.dumps(data, indent=2), encoding="utf-8")
        found = self.citations.findings(root)
        self.assertEqual(5, len(found), found)
        self.assertTrue(any("Agent_Common_Core.md" in f and "Story_Standard_PO.md" in f for f in found))
        self.assertTrue(any("PO Bootstrap" in f for f in found))
        self.assertTrue(any(".claude/skills/po-core/SKILL.md" in f for f in found))
        self.assertTrue(any("read-routing.json" in f for f in found))
        self.assertFalse(any("_template" in f for f in found))

    def test_retired_citation_validator_covers_phase2_templates_and_bundle(self):
        # ST-000290: Phase 2 templates and every bundle asset are in scope; retirement ledgers are not.
        phase2 = ".mt-agent-devkit/distribution/phase2"
        root = self.fixture(phase2 + "/templates/rules/Story_Standard_template.md", phase2 + "/Sync_Devkit_Workflow_template.md",
                            phase2 + "/build_bundle.py", phase2 + "/bundle/deployment.json",
                            phase2 + "/bundle/assets/orchestrator_shared", phase2 + "/bundle/assets/build_bundle.py")
        self.assertEqual([], self.citations.findings(root))
        for relative in ("/templates/rules/Story_Standard_template.md", "/Sync_Devkit_Workflow_template.md", "/bundle/assets/orchestrator_shared"):
            path = root / (phase2 + relative)
            path.write_text(path.read_text(encoding="utf-8") + "\nSee `Story_Standard_PO.md` §14.\n", encoding="utf-8")
        found = self.citations.findings(root)
        self.assertEqual(3, len(found), found)
        self.assertTrue(any("bundle/assets/orchestrator_shared" in f for f in found))
        self.assertFalse(any("build_bundle.py" in f or "deployment.json" in f for f in found))

    def test_retired_inventory_source_must_be_gone(self):
        root = self.fixture(".mt-agent-devkit/contracts/migration-inventory.json")
        source = self.inventory()["retired"][0]["source"]
        (root / source).parent.mkdir(parents=True, exist_ok=True)
        (root / source).write_text("stale\n", encoding="utf-8")
        inventory = self.inventory()
        self.assertEqual([], validator.retired_errors(ROOT, inventory))
        inventory["files"].append({**inventory["files"][0], "source": inventory["retired"][1]["source"]})
        inventory["retired"][2].pop("reason")
        errors = validator.retired_errors(root, inventory)
        self.assertIn(f"retired inventory source still exists: {source}", errors)
        self.assertIn(f"retired inventory source is still a live entry: {inventory['retired'][1]['source']}", errors)
        self.assertIn(f"retired inventory entry lacks story/reason: {inventory['retired'][2]['source']}", errors)


class DevSkillsTests(unittest.TestCase):
    """ST-000309: six internal Developer skills replace the internal Developer rules files."""
    RETIRED = tuple(f".mt-agent-devkit/rules/{n}.md" for n in ("Developer_Rules_Bootstrap", "Developer_Rules_Read_On_Demand", "Story_Standard_Dev", "Clean_Code_Rules"))
    fixture = PoSkillsTests.fixture
    citations = PoSkillsTests.citations

    def inventory(self):
        return json.loads((ROOT / ".mt-agent-devkit/contracts/migration-inventory.json").read_text(encoding="utf-8"))

    def test_six_skills_frontmatter_budgets_requires_and_wrappers(self):
        self.assertEqual(("dev-core", "dev-implement", "dev-deliver", "dev-verify", "dev-refine", "dev-hotfix"), validator.DEV_SKILLS)
        inventory = {e["source"]: e for e in self.inventory()["files"]}
        for name in validator.DEV_SKILLS:
            with self.subTest(skill=name):
                text = (ROOT / f".mt-agent-devkit/skills/{name}/SKILL.md").read_text(encoding="utf-8")
                self.assertEqual(name, wrappers.skill_frontmatter(text)["name"])
                self.assertLessEqual(len(text.encode("utf-8")), 1500 if name == "dev-core" else 4000)
                self.assertEqual(1, len(validator.REQUIRES.findall(text)))
                for provider in validator.PROVIDERS:
                    entry = inventory[f".{provider}/skills/{name}/SKILL.md"]
                    self.assertEqual(("skill", f".mt-agent-devkit/skills/{name}/SKILL.md"), (entry["renderer"], entry["destination"]))
                    self.assertEqual(wrappers.render(entry), (ROOT / entry["source"]).read_text(encoding="utf-8"))
        self.assertEqual([], validator.skill_reference_errors(ROOT))
        # ST-000310 ships them: each has a Phase 2 template with the same frontmatter.
        self.assertFalse(frozenset(validator.DEV_SKILLS) & validator.UNDISTRIBUTED_SKILLS)
        self.assertEqual(set(validator.DEV_SKILLS), {p.parent.name for p in (ROOT / validator.SKILL_TEMPLATES).glob("dev-*/SKILL_template.md")})

    def test_dev_core_repeats_the_point_of_use_load_map(self):
        core = (ROOT / ".mt-agent-devkit/skills/dev-core/SKILL.md").read_text(encoding="utf-8")
        instructions = (ROOT / ".mt-agent-devkit/instructions/developer_instructions.md").read_text(encoding="utf-8")
        load_map = instructions.split("## Load Map", 1)[1].split("**Resumed sessions:**", 1)[0]
        point_of_use = [line for line in load_map.splitlines() if line.startswith("| ") and "At spawn" not in line and "| When |" not in line]
        self.assertEqual(14, len(point_of_use))
        for row in point_of_use:
            for skill in re.findall(r"`([a-z-]+)`", row.split("|")[2]):
                self.assertIn(f"`{skill}`", core, row)
        self.assertIn("report that to the orchestrator", core)
        for gone in ("## Selected Common Routing", "Agent_Common_Bootstrap.md` in full", "Developer_Rules_"):
            self.assertNotIn(gone, instructions)
        self.assertIn("report that to the orchestrator", instructions)
        self.assertIn("**Resumed sessions:**", instructions)

    def test_retired_files_and_wrappers_are_deleted_and_ledgered(self):
        inventory = self.inventory()
        retired = [item for item in inventory["retired"] if item["retired_by"] == "ST-000309"]
        self.assertEqual(8, len(retired))
        names = {Path(r).name for r in self.RETIRED}
        self.assertEqual({(p, n) for p in ("claude", "antigravity") for n in names},
                         {(item["source"].split("/")[0][1:], Path(item["source"]).name) for item in retired})
        for source in [item["source"] for item in retired] + list(self.RETIRED):
            self.assertFalse((ROOT / source).exists(), source)
        for entry in inventory["files"]:
            self.assertNotIn(entry["destination"], self.RETIRED)
            self.assertFalse(set(entry["consumers"]) & set(self.RETIRED), entry["source"])
        rows = json.loads((ROOT / "docs/reviews/ST-000264_Common_Ownership.json").read_text(encoding="utf-8"))["rows"]
        self.assertFalse([row for row in rows if row["source"] in self.RETIRED])

    def test_retired_citation_validator_rejects_developer_files_in_templates_and_bundle(self):
        # ST-000311: the Developer files are retired in targets too, so the Phase 2 templates,
        # every bundle asset and both registry layouts are in scope; history lines are not citations.
        self.assertEqual([], self.citations.findings(ROOT))
        phase2 = ".mt-agent-devkit/distribution/phase2"
        root = self.fixture(".mt-agent-devkit/rules/Agent_Common_Core.md", ".mt-agent-devkit/contracts/read-routing.json", ".claude/skills/dev-core/SKILL.md",
                            phase2 + "/templates/rules/Story_Standard_template.md", phase2 + "/templates/skills/pre-pr-gate/SKILL_template.md",
                            phase2 + "/bundle/assets/orchestrator_shared", phase2 + "/bundle/assets/read-routing.json",
                            phase2 + "/build_bundle.py", phase2 + "/bundle/deployment.json")
        self.assertEqual([], self.citations.findings(root))
        history = "**Previous:** 1.0 — split out of `Developer_Rules_Bootstrap.md`.\n**Version:** 2.0 — `Clean_Code_Rules.md` retired.\nLegacy `Story_Standard_Dev_template.md` stays frozen.\n"
        for relative, line in ((".mt-agent-devkit/rules/Agent_Common_Core.md", "See `Clean_Code_Rules.md` and Dev Bootstrap §5."),
                               (".claude/skills/dev-core/SKILL.md", "Developer_Rules_Read_On_Demand §15"),
                               (phase2 + "/templates/rules/Story_Standard_template.md", "See `Developer_Rules_Read_On_Demand.md` §10."),
                               (phase2 + "/templates/skills/pre-pr-gate/SKILL_template.md", "Read `.mt-agent-devkit/rules/Story_Standard_Dev.md`."),
                               (phase2 + "/bundle/assets/orchestrator_shared", "Developer On-Demand §9 applies.")):
            path = root / relative
            path.write_text(path.read_text(encoding="utf-8") + "\n" + line + "\n" + history, encoding="utf-8")
        for relative in (".mt-agent-devkit/contracts/read-routing.json", phase2 + "/bundle/assets/read-routing.json"):
            registry = root / relative
            data = json.loads(registry.read_text(encoding="utf-8"))
            data["tasks"]["peer_review"]["reads"][0]["layouts"] = {"target": {"source": ".mt-agent-devkit/rules/Developer_Rules_Read_On_Demand.md"}}
            registry.write_text(json.dumps(data, indent=2), encoding="utf-8")
        found = self.citations.findings(root)
        self.assertEqual(8, len(found), found)
        for relative in (".mt-agent-devkit/rules/Agent_Common_Core.md", ".claude/skills/dev-core/SKILL.md", phase2 + "/templates/rules/Story_Standard_template.md",
                         phase2 + "/templates/skills/pre-pr-gate/SKILL_template.md", phase2 + "/bundle/assets/orchestrator_shared",
                         ".mt-agent-devkit/contracts/read-routing.json", phase2 + "/bundle/assets/read-routing.json"):
            self.assertTrue(any(relative + ":" in f for f in found), relative)
        self.assertTrue(any("Dev Bootstrap" in f for f in found))
        # The retirement ledgers name the files on purpose; history lines and legacy `_template` names never count.
        self.assertFalse(any("build_bundle.py" in f or "deployment.json" in f or "_template" in f.split(": ")[-1] for f in found))

    def test_bundle_retires_developer_templates_behind_their_own_survivors(self):
        # ST-000311: the ST-000290 mechanism, with per-file survivors present in every plan.
        manifest = json.loads((ROOT / ".mt-agent-devkit/distribution/phase2/bundle/deployment.json").read_text(encoding="utf-8"))
        live = {f["id"] for f in manifest["files"] if f["phase"] != "retirement"}
        records = {r["path"]: r for r in manifest["legacy_support"]["retirements"]}
        retiring = {f["destination"]: f for f in manifest["files"] if f["phase"] == "retirement"}
        instructions = "instructions/developer_instructions.md"
        for retired in self.RETIRED:
            name = Path(retired).name
            with self.subTest(file=name):
                self.assertFalse((ROOT / ".mt-agent-devkit/distribution/phase2/templates/rules" / name.replace(".md", "_template.md")).exists())
                self.assertFalse(any(name.removesuffix(".md") in a["id"] or name.removesuffix(".md") in a["path"] for a in manifest["assets"]), name)
                shared = retiring[retired]
                self.assertEqual((shared["owner"], shared["ownership"], shared["providers"], shared["modes"], shared["required"]),
                                 ("shared", "managed", list(validator.PROVIDERS), ["github", "strict"], False))
                survivors = records[retired]["after_verified_ids"]
                self.assertTrue(survivors)
                self.assertLessEqual(set(survivors), live)  # Shared IDs, no provider suffix: present in every plan.
                self.assertTrue(all(s.startswith("skills/") for s in survivors if s != instructions))
                self.assertEqual(instructions in survivors, name != "Clean_Code_Rules.md")
                for provider in ("claude", "antigravity"):
                    legacy = f".{provider}/agents/rules/{name}"
                    self.assertEqual(sorted(f["modes"][0] for f in manifest["files"] if f["destination"] == legacy and f["phase"] == "retirement"), ["github", "strict"])
                    self.assertEqual(records[legacy]["after_verified_ids"], survivors)
        self.assertEqual(records[".mt-agent-devkit/rules/Clean_Code_Rules.md"]["after_verified_ids"], ["skills/clean-code"])
        # Each file's survivors are the skills that own its rules (ownership map section 11).
        self.assertIn("skills/dev-hotfix", records[".mt-agent-devkit/rules/Developer_Rules_Read_On_Demand.md"]["after_verified_ids"])
        self.assertIn("skills/pre-pr-gate", records[".mt-agent-devkit/rules/Developer_Rules_Bootstrap.md"]["after_verified_ids"])
        self.assertIn("skills/pr-review", records[".mt-agent-devkit/rules/Story_Standard_Dev.md"]["after_verified_ids"])
        # No migration-inventory change: its only Developer retirements are the internal ST-000309 ones.
        self.assertEqual({"ST-000309"}, {item["retired_by"] for item in self.inventory()["retired"] if Path(item["source"]).name in {Path(r).name for r in self.RETIRED}})


class TlSkillsTests(unittest.TestCase):
    """ST-000328: six internal Technical Lead skills replace the internal TL rules files."""
    RETIRED = tuple(f".mt-agent-devkit/rules/{n}.md" for n in ("Technical_Lead_Rules_Bootstrap", "Technical_Lead_Rules_Read_On_Demand", "Story_Standard_TL"))
    fixture = PoSkillsTests.fixture
    citations = PoSkillsTests.citations

    def inventory(self):
        return json.loads((ROOT / ".mt-agent-devkit/contracts/migration-inventory.json").read_text(encoding="utf-8"))

    def test_six_skills_frontmatter_budgets_requires_and_wrappers(self):
        self.assertEqual(("tl-core", "tl-design", "tl-review", "tl-answer", "tl-implement", "tl-anchor"), validator.TL_SKILLS)
        inventory = {e["source"]: e for e in self.inventory()["files"]}
        for name in validator.TL_SKILLS:
            with self.subTest(skill=name):
                text = (ROOT / f".mt-agent-devkit/skills/{name}/SKILL.md").read_text(encoding="utf-8")
                self.assertEqual(name, wrappers.skill_frontmatter(text)["name"])
                self.assertLessEqual(len(text.encode("utf-8")), 1600 if name == "tl-core" else 4000)
                self.assertEqual(1, len(validator.REQUIRES.findall(text)))
                for provider in validator.PROVIDERS:
                    entry = inventory[f".{provider}/skills/{name}/SKILL.md"]
                    self.assertEqual(("skill", f".mt-agent-devkit/skills/{name}/SKILL.md"), (entry["renderer"], entry["destination"]))
                    self.assertEqual(wrappers.render(entry), (ROOT / entry["source"]).read_text(encoding="utf-8"))
        self.assertEqual([], validator.skill_reference_errors(ROOT))
        # ST-000329: every TL skill ships as a Phase 2 template with the internal frontmatter and budget.
        self.assertFalse(frozenset(validator.TL_SKILLS) & validator.UNDISTRIBUTED_SKILLS)
        self.assertEqual(set(validator.TL_SKILLS), {p.parent.name for p in (ROOT / validator.SKILL_TEMPLATES).glob("tl-*/SKILL_template.md")})
        self.assertEqual([], validator.skill_template_errors(ROOT, wrappers))
        for name in validator.TL_SKILLS:
            text = (ROOT / validator.SKILL_TEMPLATES / name / "SKILL_template.md").read_text(encoding="utf-8")
            self.assertLessEqual(len(text.encode("utf-8")), 1600 if name == "tl-core" else 4000, name)
            self.assertNotIn("change-metadata", text, name)

    def test_tl_review_requires_pr_review_and_pr_review_points_back(self):
        review = (ROOT / ".mt-agent-devkit/skills/tl-review/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("`pr-review`", validator.REQUIRES.findall(review)[0])
        for authority in ("the merge gate", "Reviewer Gate", "Zero checks reported is not passing evidence", "cannot approve your own work"):
            self.assertIn(authority.lower(), review.lower())
        pr_review = (ROOT / ".mt-agent-devkit/skills/pr-review/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("`tl-review` skill", pr_review.splitlines()[9])

    def test_tl_core_repeats_the_point_of_use_load_map(self):
        core = (ROOT / ".mt-agent-devkit/skills/tl-core/SKILL.md").read_text(encoding="utf-8")
        instructions = (ROOT / ".mt-agent-devkit/instructions/technical_lead_instructions.md").read_text(encoding="utf-8")
        load_map = instructions.split("## Load Map", 1)[1].split("**Resumed sessions:**", 1)[0]
        point_of_use = [line for line in load_map.splitlines() if line.startswith("| ") and "At spawn" not in line and "| When |" not in line]
        self.assertEqual(13, len(point_of_use))
        for row in point_of_use:
            for skill in re.findall(r"`([a-z-]+)`", row.split("|")[2]):
                self.assertIn(f"`{skill}`", core, row)
        self.assertIn("report it", core)
        self.assertIn("report that to the orchestrator", instructions)
        for gone in ("## Selected Common Routing", "Agent_Common_Bootstrap.md` in full", "Technical_Lead_Rules_", "Story_Standard_TL"):
            self.assertNotIn(gone, instructions)

    def test_retired_files_and_wrappers_are_deleted_and_ledgered(self):
        inventory = self.inventory()
        retired = [item for item in inventory["retired"] if item["retired_by"] == "ST-000328"]
        names = {Path(r).name for r in self.RETIRED}
        self.assertEqual({(p, n) for p in ("claude", "antigravity") for n in names},
                         {(item["source"].split("/")[0][1:], Path(item["source"]).name) for item in retired})
        self.assertTrue(all(item["baseline_sha256"] and item["reason"] for item in retired))
        for source in [item["source"] for item in retired] + list(self.RETIRED):
            self.assertFalse((ROOT / source).exists(), source)
        for entry in inventory["files"]:
            self.assertNotIn(entry["destination"], self.RETIRED)
            self.assertFalse(set(entry["consumers"]) & set(self.RETIRED), entry["source"])
        rows = json.loads((ROOT / "docs/reviews/ST-000264_Common_Ownership.json").read_text(encoding="utf-8"))["rows"]
        self.assertFalse([row for row in rows if row["source"] in self.RETIRED])

    def test_retired_citation_validator_rejects_tl_files_in_templates_and_bundle(self):
        # ST-000330: the TL files are retired in targets too, so the Phase 2 templates, every bundle asset and
        # both registry layouts are in scope; history lines and the retirement ledgers are not citations.
        self.assertEqual([], self.citations.findings(ROOT))
        phase2 = ".mt-agent-devkit/distribution/phase2"
        root = self.fixture(".mt-agent-devkit/rules/Agent_Common_Core.md", ".mt-agent-devkit/contracts/read-routing.json", ".claude/skills/tl-core/SKILL.md",
                            phase2 + "/templates/rules/Story_Standard_template.md", phase2 + "/templates/skills/tl-review/SKILL_template.md",
                            phase2 + "/bundle/assets/orchestrator_shared", phase2 + "/bundle/assets/read-routing.json",
                            phase2 + "/build_bundle.py", phase2 + "/bundle/deployment.json")
        self.assertEqual([], self.citations.findings(root))
        history = "**Previous:** 1.0 — split out of `Technical_Lead_Rules_Bootstrap.md`.\n**Version:** 2.0 — `Story_Standard_TL.md` retired.\nLegacy `Story_Standard_TL_template.md` stays frozen.\n"
        for relative, line in ((".mt-agent-devkit/rules/Agent_Common_Core.md", "See `Technical_Lead_Rules_Read_On_Demand.md` and TL Bootstrap §5."),
                               (".claude/skills/tl-core/SKILL.md", "Story_Standard_TL §12"),
                               (phase2 + "/templates/rules/Story_Standard_template.md", "See `Technical_Lead_Rules_Bootstrap.md` §4."),
                               (phase2 + "/templates/skills/tl-review/SKILL_template.md", "Read `.mt-agent-devkit/rules/Story_Standard_TL.md`."),
                               (phase2 + "/bundle/assets/orchestrator_shared", "TL On-Demand §5 applies.")):
            path = root / relative
            path.write_text(path.read_text(encoding="utf-8") + "\n" + line + "\n" + history, encoding="utf-8")
        for relative in (".mt-agent-devkit/contracts/read-routing.json", phase2 + "/bundle/assets/read-routing.json"):
            registry = root / relative
            data = json.loads(registry.read_text(encoding="utf-8"))
            data["tasks"]["review"]["reads"][1]["layouts"] = {"target": {"source": ".mt-agent-devkit/rules/Technical_Lead_Rules_Bootstrap.md"}}
            registry.write_text(json.dumps(data, indent=2), encoding="utf-8")
        found = self.citations.findings(root)
        self.assertEqual(8, len(found), found)
        for relative in (".mt-agent-devkit/rules/Agent_Common_Core.md", ".claude/skills/tl-core/SKILL.md", phase2 + "/templates/rules/Story_Standard_template.md",
                         phase2 + "/templates/skills/tl-review/SKILL_template.md", phase2 + "/bundle/assets/orchestrator_shared",
                         ".mt-agent-devkit/contracts/read-routing.json", phase2 + "/bundle/assets/read-routing.json"):
            self.assertTrue(any(relative + ":" in f for f in found), relative)
        self.assertTrue(any("TL Bootstrap" in f for f in found))
        self.assertTrue(any("TL On-Demand" in f for f in found))
        self.assertFalse(any("build_bundle.py" in f or "deployment.json" in f or "_template" in f.split(": ")[-1] for f in found))

    def test_bundle_retires_tl_templates_behind_their_own_survivors(self):
        # ST-000330: the ST-000290 mechanism, with per-file survivors present in every plan.
        manifest = json.loads((ROOT / ".mt-agent-devkit/distribution/phase2/bundle/deployment.json").read_text(encoding="utf-8"))
        live = {f["id"] for f in manifest["files"] if f["phase"] != "retirement"}
        records = {r["path"]: r for r in manifest["legacy_support"]["retirements"]}
        retiring = {f["destination"]: f for f in manifest["files"] if f["phase"] == "retirement"}
        instructions = "instructions/technical_lead_instructions.md"
        for retired in self.RETIRED:
            name = Path(retired).name
            with self.subTest(file=name):
                self.assertFalse((ROOT / ".mt-agent-devkit/distribution/phase2/templates/rules" / name.replace(".md", "_template.md")).exists())
                self.assertFalse(any(name.removesuffix(".md") in a["id"] or name.removesuffix(".md") in a["path"] for a in manifest["assets"]), name)
                shared = retiring[retired]
                self.assertEqual((shared["owner"], shared["ownership"], shared["providers"], shared["modes"], shared["required"]),
                                 ("shared", "managed", list(validator.PROVIDERS), ["github", "strict"], False))
                survivors = records[retired]["after_verified_ids"]
                self.assertIn(instructions, survivors)
                self.assertLessEqual(set(survivors), live)  # Shared IDs, no provider suffix: present in every plan.
                self.assertTrue(all(s.startswith("skills/") for s in survivors if s != instructions))
                for provider in ("claude", "antigravity"):
                    legacy = f".{provider}/agents/rules/{name}"
                    self.assertEqual(sorted(f["modes"][0] for f in manifest["files"] if f["destination"] == legacy and f["phase"] == "retirement"), ["github", "strict"])
                    self.assertEqual(records[legacy]["after_verified_ids"], survivors)
        # Each file's survivors are the skills that own its rules (ownership map section 14).
        self.assertIn("skills/tl-anchor", records[".mt-agent-devkit/rules/Technical_Lead_Rules_Read_On_Demand.md"]["after_verified_ids"])
        self.assertIn("skills/tl-design", records[".mt-agent-devkit/rules/Technical_Lead_Rules_Bootstrap.md"]["after_verified_ids"])
        self.assertIn("skills/tl-core", records[".mt-agent-devkit/rules/Story_Standard_TL.md"]["after_verified_ids"])

    def test_carried_over_legacy_target_rules_are_in_the_target_skills_only(self):
        # ST-000330: the three rules the ST-000329 review found missing are carried into the target templates, within budget.
        templates = ROOT / ".mt-agent-devkit/distribution/phase2/templates/skills"
        review = (templates / "tl-review/SKILL_template.md").read_text(encoding="utf-8")
        self.assertIn("non-zero test count", review)
        self.assertIn("domain-specific NFR design questions", review)
        self.assertIn("`BREAKING CHANGE:` footer", (templates / "tl-implement/SKILL_template.md").read_text(encoding="utf-8"))
        self.assertLessEqual(len(review.encode("utf-8")), validator.DEFAULT_SKILL_LIMIT)
        # Retired internally on purpose (ownership map section 14): the internal skills do not carry them.
        for name in ("tl-review", "tl-implement"):
            internal = (ROOT / f".mt-agent-devkit/skills/{name}/SKILL.md").read_text(encoding="utf-8")
            for phrase in ("non-zero test count", "NFR design questions", "BREAKING CHANGE"):
                self.assertNotIn(phrase, internal)


class QaSkillsTests(unittest.TestCase):
    """ST-000331/ST-000332/ST-000333: five QA skills replace the QA rules files internally, in the registry and, since ST-000333, in the shipped templates and bundle."""
    RETIRED = tuple(f".mt-agent-devkit/rules/{n}.md" for n in ("QA_Rules_Bootstrap", "QA_Rules_Read_On_Demand", "Story_Standard_QA"))
    fixture = PoSkillsTests.fixture
    citations = PoSkillsTests.citations

    def inventory(self):
        return json.loads((ROOT / ".mt-agent-devkit/contracts/migration-inventory.json").read_text(encoding="utf-8"))

    def test_six_skills_frontmatter_budgets_requires_and_wrappers(self):
        self.assertEqual(("qa-core", "qa-validate", "qa-testing", "qa-regression", "qa-hotfix", "qa-test-docs"), validator.QA_SKILLS)
        inventory = {e["source"]: e for e in self.inventory()["files"]}
        for name in validator.QA_SKILLS:
            with self.subTest(skill=name):
                text = (ROOT / f".mt-agent-devkit/skills/{name}/SKILL.md").read_text(encoding="utf-8")
                self.assertEqual(name, wrappers.skill_frontmatter(text)["name"])
                self.assertLessEqual(len(text.encode("utf-8")), 1600 if name == "qa-core" else 4000)
                self.assertEqual(1, len(validator.REQUIRES.findall(text)))
                for provider in validator.PROVIDERS:
                    entry = inventory[f".{provider}/skills/{name}/SKILL.md"]
                    self.assertEqual(("skill", f".mt-agent-devkit/skills/{name}/SKILL.md"), (entry["renderer"], entry["destination"]))
                    self.assertEqual(wrappers.render(entry), (ROOT / entry["source"]).read_text(encoding="utf-8"))
        self.assertEqual([], validator.skill_reference_errors(ROOT))
        # ST-000332: every QA skill ships as a Phase 2 template with the internal frontmatter and budget.
        self.assertFalse(frozenset(validator.QA_SKILLS) & validator.UNDISTRIBUTED_SKILLS)
        self.assertEqual(set(validator.QA_SKILLS), {p.parent.name for p in (ROOT / validator.SKILL_TEMPLATES).glob("qa-*/SKILL_template.md")})
        self.assertEqual([], validator.skill_template_errors(ROOT, wrappers))
        for name in validator.QA_SKILLS:
            text = (ROOT / validator.SKILL_TEMPLATES / name / "SKILL_template.md").read_text(encoding="utf-8")
            self.assertLessEqual(len(text.encode("utf-8")), 1600 if name == "qa-core" else 4000, name)
            self.assertNotIn("change-metadata", text, name)

    def test_ownership_map_section_15_maps_every_qa_rule(self):
        text = (ROOT / "docs/feature/role-skills/Dev_Skills_Ownership_Map.md").read_text(encoding="utf-8")
        self.assertEqual(1, len(re.findall(r"^## 15\. ", text, re.M)))
        section = text.split("## 15. ", 1)[1]
        for part in ("Bootstrap", "On-Demand", "Story Standard QA"):
            self.assertIn(part, section)
        for number in range(1, 15):
            self.assertRegex(section, rf"\| §{number}[ \u00a0,]", number)
        for skill in validator.QA_SKILLS:
            self.assertIn(f"`{skill}`", section)
        self.assertEqual(6, section.count("**dropped**"))  # intro + five rows
        for drop in ("QA setting `status:done`", "confirm dev branch merged before testing", "mirror stays in sync"):
            self.assertIn(drop, section)

    def test_qa_hotfix_is_qa_only_and_names_dev_hotfix(self):
        hotfix = (ROOT / ".mt-agent-devkit/skills/qa-hotfix/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("QA-only", hotfix)
        self.assertIn("The Developer's fix follows `dev-hotfix`", hotfix)
        self.assertTrue((ROOT / ".mt-agent-devkit/skills/dev-hotfix/SKILL.md").is_file())
        for step in ("tag Dev and TL", "**re-validate** every affected AC", "notify PO"):
            self.assertIn(step, hotfix)

    def test_every_qa_only_rule_has_one_owner_skill(self):
        owners = {
            "locating work: linked PR, dev branch, no PR": ("qa-validate", "Do not wait for the PR to merge"),
            "status:testing filter": ("qa-validate", "by the `status:testing` label"),
            "acceptance contract and NOT VERIFIED": ("qa-validate", "NOT VERIFIED"),
            "one comment per story, cap exemption": ("qa-validate", "exempts the cap only"),
            "never tick": ("qa-validate", "Never tick a checkbox"),
            "failure blocks sign-off": ("qa-validate", "No sign-off until every AC passes"),
            "post-pass commit": ("qa-validate", "Add test scenario for ST-XXXXXX"),
            "scenario document first": ("qa-testing", "do not begin testing without it"),
            "scenario exceptions": ("qa-testing", "verification-only story"),
            "template checks": ("qa-testing", "`_template` suffix convention"),
            "shell scripts": ("qa-testing", "bash -n <script>"),
            "changes.json": ("qa-testing", "`[ST-NNNNNN] <short delta>`"),
            "ui prototype": ("qa-testing", "UI_Prototype_Rules.md"),
            "failure policy": ("qa-testing", "Any failure blocks sign-off"),
            "local verify": ("qa-regression", "Local_Verify.md"),
            "blast radius": ("qa-regression", "blast radius"),
            "layer 1 gate": ("qa-regression", "Layer-1 gate"),
            "harness gate": ("qa-regression", "`pre-pr-gate` skill section 1 table"),
            "regression gate": ("qa-regression", "no merge sign-off until the regression check is complete"),
            "ci equivalent": ("qa-regression", "CI-equivalent exception"),
            "role and red flags": ("qa-core", "Red flags"),
            "merge gate": ("qa-core", "QA sign-off is a merge gate"),
        }
        for rule, (skill, phrase) in owners.items():
            with self.subTest(rule=rule):
                text = (ROOT / f".mt-agent-devkit/skills/{skill}/SKILL.md").read_text(encoding="utf-8")
                self.assertIn(phrase.lower(), text.lower())
                owners_of = [n for n in validator.QA_SKILLS if phrase.lower() in (ROOT / f".mt-agent-devkit/skills/{n}/SKILL.md").read_text(encoding="utf-8").lower()]
                self.assertEqual([skill], owners_of)

    def test_qa_core_repeats_the_point_of_use_load_map(self):
        core = (ROOT / ".mt-agent-devkit/skills/qa-core/SKILL.md").read_text(encoding="utf-8")
        instructions = (ROOT / ".mt-agent-devkit/instructions/qa_instructions.md").read_text(encoding="utf-8")
        load_map = instructions.split("## Load Map", 1)[1].split("**Resumed sessions:**", 1)[0]
        point_of_use = [line for line in load_map.splitlines() if line.startswith("| ") and "At spawn" not in line and "| When |" not in line]
        self.assertEqual(12, len(point_of_use))
        for row in point_of_use:
            for skill in re.findall(r"`([a-z-]+)`", row.split("|")[2]):
                self.assertIn(f"`{skill}`", core, row)
        self.assertIn("report it", core)
        self.assertIn("report that to the orchestrator", instructions)
        for gone in ("## Selected Common Routing", "Agent_Common_Bootstrap.md` in full", "QA_Rules_", "Story_Standard_QA"):
            self.assertNotIn(gone, instructions)

    def test_retired_files_and_wrappers_are_deleted_and_ledgered(self):
        inventory = self.inventory()
        retired = [item for item in inventory["retired"] if item["retired_by"] == "ST-000331"]
        names = {Path(r).name for r in self.RETIRED}
        self.assertEqual({(p, n) for p in ("claude", "antigravity") for n in names},
                         {(item["source"].split("/")[0][1:], Path(item["source"]).name) for item in retired})
        self.assertTrue(all(item["baseline_sha256"] and item["reason"] for item in retired))
        for source in [item["source"] for item in retired] + list(self.RETIRED):
            self.assertFalse((ROOT / source).exists(), source)
        for entry in inventory["files"]:
            self.assertNotIn(entry["destination"], self.RETIRED)
            self.assertFalse(set(entry["consumers"]) & set(self.RETIRED), entry["source"])
        rows = json.loads((ROOT / "docs/reviews/ST-000264_Common_Ownership.json").read_text(encoding="utf-8"))["rows"]
        self.assertFalse([row for row in rows if row["source"] in self.RETIRED])

    def test_retired_citation_validator_rejects_qa_files_in_templates_and_bundle(self):
        # ST-000333: the QA files are retired in targets too, so the Phase 2 templates, every bundle asset and
        # both registry layouts are in scope; history lines and the retirement ledgers are not citations.
        self.assertEqual([], self.citations.findings(ROOT))
        phase2 = ".mt-agent-devkit/distribution/phase2"
        root = self.fixture(".mt-agent-devkit/rules/Agent_Common_Core.md", ".mt-agent-devkit/contracts/read-routing.json", ".claude/skills/qa-core/SKILL.md",
                            phase2 + "/templates/rules/Story_Standard_template.md", phase2 + "/templates/skills/qa-validate/SKILL_template.md",
                            phase2 + "/bundle/assets/orchestrator_shared", phase2 + "/bundle/assets/read-routing.json",
                            phase2 + "/build_bundle.py", phase2 + "/bundle/deployment.json")
        self.assertEqual([], self.citations.findings(root))
        history = "**Previous:** 1.0 — split out of `QA_Rules_Bootstrap.md`.\n**Version:** 2.0 — `Story_Standard_QA.md` retired.\nLegacy `Story_Standard_QA_template.md` stays frozen.\n"
        for relative, line in ((".mt-agent-devkit/rules/Agent_Common_Core.md", "See `QA_Rules_Read_On_Demand.md` and QA Rules §8."),
                               (".claude/skills/qa-core/SKILL.md", "Story_Standard_QA §6"),
                               (phase2 + "/templates/rules/Story_Standard_template.md", "See `QA_Rules_Bootstrap.md` §4."),
                               (phase2 + "/templates/skills/qa-validate/SKILL_template.md", "Read `.mt-agent-devkit/rules/Story_Standard_QA.md`."),
                               (phase2 + "/bundle/assets/orchestrator_shared", "QA Bootstrap §4 applies.")):
            path = root / relative
            path.write_text(path.read_text(encoding="utf-8") + "\n" + line + "\n" + history, encoding="utf-8")
        for relative in (".mt-agent-devkit/contracts/read-routing.json", phase2 + "/bundle/assets/read-routing.json"):
            registry = root / relative
            data = json.loads(registry.read_text(encoding="utf-8"))
            data["tasks"]["qa"]["reads"][0]["layouts"] = {"target": {"source": ".mt-agent-devkit/rules/QA_Rules_Bootstrap.md"}}
            registry.write_text(json.dumps(data, indent=2), encoding="utf-8")
        found = self.citations.findings(root)
        self.assertEqual(8, len(found), found)
        for relative in (".mt-agent-devkit/rules/Agent_Common_Core.md", ".claude/skills/qa-core/SKILL.md", phase2 + "/templates/rules/Story_Standard_template.md",
                         phase2 + "/templates/skills/qa-validate/SKILL_template.md", phase2 + "/bundle/assets/orchestrator_shared",
                         ".mt-agent-devkit/contracts/read-routing.json", phase2 + "/bundle/assets/read-routing.json"):
            self.assertTrue(any(relative + ":" in f for f in found), relative)
        self.assertTrue(any("QA Bootstrap" in f for f in found))
        self.assertTrue(any("QA Rules" in f for f in found))
        self.assertFalse(any("build_bundle.py" in f or "deployment.json" in f or "_template" in f.split(": ")[-1] for f in found))

    def test_bundle_retires_qa_templates_behind_their_own_survivors(self):
        # ST-000333: the ST-000290 mechanism, with per-file survivors present in every plan.
        manifest = json.loads((ROOT / ".mt-agent-devkit/distribution/phase2/bundle/deployment.json").read_text(encoding="utf-8"))
        live = {f["id"] for f in manifest["files"] if f["phase"] != "retirement"}
        records = {r["path"]: r for r in manifest["legacy_support"]["retirements"]}
        retiring = {f["destination"]: f for f in manifest["files"] if f["phase"] == "retirement"}
        instructions = "instructions/qa_instructions.md"
        for retired in self.RETIRED:
            name = Path(retired).name
            with self.subTest(file=name):
                self.assertFalse((ROOT / ".mt-agent-devkit/distribution/phase2/templates/rules" / name.replace(".md", "_template.md")).exists())
                self.assertFalse(any(name.removesuffix(".md") in a["id"] or name.removesuffix(".md") in a["path"] for a in manifest["assets"]), name)
                shared = retiring[retired]
                self.assertEqual((shared["owner"], shared["ownership"], shared["providers"], shared["modes"], shared["required"]),
                                 ("shared", "managed", list(validator.PROVIDERS), ["github", "strict"], False))
                survivors = records[retired]["after_verified_ids"]
                self.assertIn(instructions, survivors)
                self.assertLessEqual(set(survivors), live)  # Shared IDs, no provider suffix: present in every plan.
                self.assertTrue(all(s.startswith("skills/") for s in survivors if s != instructions))
                for provider in ("claude", "antigravity"):
                    legacy = f".{provider}/agents/rules/{name}"
                    self.assertEqual(sorted(f["modes"][0] for f in manifest["files"] if f["destination"] == legacy and f["phase"] == "retirement"), ["github", "strict"])
                    self.assertEqual(records[legacy]["after_verified_ids"], survivors)
        # Each file's survivors are the skills that own its rules (ownership map section 17).
        self.assertIn("skills/qa-regression", records[".mt-agent-devkit/rules/QA_Rules_Bootstrap.md"]["after_verified_ids"])
        self.assertIn("skills/qa-hotfix", records[".mt-agent-devkit/rules/QA_Rules_Read_On_Demand.md"]["after_verified_ids"])
        self.assertIn("skills/qa-core", records[".mt-agent-devkit/rules/Story_Standard_QA.md"]["after_verified_ids"])


class QaDistributionTests(unittest.TestCase):
    """ST-000332: the qa-* skills ship to targets; the target QA rules text lives in the skill templates."""
    TEMPLATES = ROOT / ".mt-agent-devkit/distribution/phase2/templates"

    def template(self, name):
        return (self.TEMPLATES / "skills" / name / "SKILL_template.md").read_text(encoding="utf-8")

    def test_bundle_ships_each_qa_skill_with_a_wrapper_per_provider(self):
        manifest = json.loads((ROOT / ".mt-agent-devkit/distribution/phase2/bundle/deployment.json").read_text(encoding="utf-8"))
        shipped = {item["destination"]: item for item in manifest["files"] if item["phase"] != "retirement"}
        for name in validator.QA_SKILLS:
            with self.subTest(skill=name):
                item = shipped[f".mt-agent-devkit/skills/{name}/SKILL.md"]
                self.assertEqual(("shared", "managed", list(validator.PROVIDERS)), (item["owner"], item["ownership"], item["providers"]))
                for provider in validator.PROVIDERS:
                    self.assertEqual([provider], shipped[f".{provider}/skills/{name}/SKILL.md"]["providers"])

    def test_target_qa_rules_have_their_text_in_the_named_skill_template(self):
        rows = {  # old target QA section -> (skill, distinctive phrase)
            "Story Standard QA 1, 7; Bootstrap 3": ("qa-core", "Never tick AC (PO does at closure)"),
            "Story Standard QA 5 API spec first": ("qa-validate", "Verify the API spec (`docs/api/`)"),
            "Bootstrap 2 locating work": ("qa-validate", "Do not wait for the PR to merge"),
            "Bootstrap 7 post-pass commit": ("qa-validate", "Add test scenario and script for ST-XXXXXX"),
            "Bootstrap 4 scenario first": ("qa-testing", "do not begin testing without it"),
            "Bootstrap 4 coverage audit": ("qa-testing", "named test whose primary purpose"),
            "Bootstrap 4 real fixture": ("qa-testing", "captured real-world fixture"),
            "Bootstrap 4 run twice": ("qa-testing", "re-run the scenario in isolation"),
            "Bootstrap 4 integration tests": ("qa-testing", "API-contract-only story"),
            "Bootstrap 4 script failures": ("qa-testing", "Never work around it"),
            "Bootstrap 4 spec first": ("qa-testing", "never from implementation code"),
            "Bootstrap 4 API testing": ("qa-testing", "ST-XXXXXX_API_Test.sh"),
            "Bootstrap 4 credentials and auth": ("qa-testing", "base64-encoded, never hardcoded"),
            "Bootstrap 4 failure policy": ("qa-testing", "Any failure blocks sign-off"),
            "Bootstrap 4 no disabled tests": ("qa-testing", "create a backlog story"),
            "Bootstrap 4 logging and UI prototype": ("qa-testing", "UI_Prototype_Rules.md"),
            "Bootstrap 4 field removal": ("qa-testing", "omit the field (succeeds)"),
            "Bootstrap 8 automation run": ("qa-regression", "{automation-suite-command}"),
            "Bootstrap 8 no-skip": ("qa-regression", "No-skip rule"),
            "Bootstrap 8 CI-equivalent": ("qa-regression", "CI-equivalent exception"),
            "On-Demand 3 hotfix": ("qa-hotfix", "re-test** every affected AC against the API spec"),
        }
        for row, (skill, phrase) in rows.items():
            with self.subTest(row=row):
                self.assertIn(phrase, self.template(skill))

    def test_dropped_contradictions_stay_dropped_in_targets(self):
        for name in validator.QA_SKILLS:
            text = self.template(name)
            self.assertNotIn("add `status:done`", text, name)
            self.assertNotIn("dev branch is merged", text, name)

    def test_qa_instructions_template_carries_the_load_map_not_the_rules_routing(self):
        instructions = (self.TEMPLATES / "instructions/qa_instructions_template.md").read_text(encoding="utf-8")
        self.assertIn("## Load Map", instructions)
        for skill in ("qa-core", "qa-validate", "qa-testing", "qa-regression", "qa-hotfix", "pre-pr-gate"):
            self.assertIn(f"`{skill}`", instructions)
        for gone in ("## Selected Common Routing", "Agent_Common_Bootstrap.md` in full", "QA_Rules_", "Story_Standard_QA", "change-metadata"):
            self.assertNotIn(gone, instructions)
        core = self.template("qa-core")
        load_map = instructions.split("## Load Map", 1)[1].split("**Resumed sessions:**", 1)[0]
        for row in [l for l in load_map.splitlines() if l.startswith("| ") and "At spawn" not in l and "| When |" not in l]:
            for skill in re.findall(r"`([a-z-]+)`", row.split("|")[2]):
                self.assertIn(f"`{skill}`", core, row)


class TlDistributionTests(unittest.TestCase):
    """ST-000329: the tl-* skills ship to targets; the target TL rules text lives in the skill templates."""
    TEMPLATES = ROOT / ".mt-agent-devkit/distribution/phase2/templates"

    def template(self, name):
        return (self.TEMPLATES / "skills" / name / "SKILL_template.md").read_text(encoding="utf-8")

    def test_bundle_ships_each_tl_skill_with_a_wrapper_per_provider(self):
        manifest = json.loads((ROOT / ".mt-agent-devkit/distribution/phase2/bundle/deployment.json").read_text(encoding="utf-8"))
        shipped = {item["destination"]: item for item in manifest["files"] if item["phase"] != "retirement"}
        for name in validator.TL_SKILLS:
            with self.subTest(skill=name):
                item = shipped[f".mt-agent-devkit/skills/{name}/SKILL.md"]
                self.assertEqual(("shared", "managed", list(validator.PROVIDERS)), (item["owner"], item["ownership"], item["providers"]))
                for provider in validator.PROVIDERS:
                    self.assertEqual([provider], shipped[f".{provider}/skills/{name}/SKILL.md"]["providers"])

    def test_target_tl_rules_have_their_text_in_the_named_skill_template(self):
        rows = {  # old target TL section -> (skill, distinctive phrase)
            "Story Standard TL 1 status, Bootstrap 3": ("tl-core", "on approval you set `status:testing`"),
            "Story Standard TL 2 structure, 7 boundaries": ("tl-core", "Never tick AC (PO does at closure)"),
            "Bootstrap 4 evaluating": ("tl-design", "team capability"),
            "Bootstrap 4 recommendations": ("tl-design", "implementation timeline and critical path"),
            "Bootstrap 4 API design": ("tl-design", "data isolation"),
            "Bootstrap 4 key questions": ("tl-design", "Gradual rollout strategy"),
            "Bootstrap 4 constraints": ("tl-design", "Maintain API stability"),
            "Bootstrap 4 deliverables": ("tl-design", "Implementation roadmap with risk assessment"),
            "Story Standard TL 12 reviewer gate": ("tl-review", "Zero checks reported is not passing evidence"),
            "Bootstrap 2 dependency pin": ("tl-review", "Dependency pin"),
            "Bootstrap 2 resume completeness": ("tl-review", "Resume-rule completeness"),
            "Bootstrap 2 citation accuracy": ("tl-review", "Citation accuracy"),
            "Bootstrap 2 standards and checks": ("tl-review", "data isolation, error format, test coverage and migration correctness"),
            "Bootstrap 2 CI workflow stories": ("tl-review", "Gate-logic correctness"),
            "Bootstrap 2 refactor stories": ("tl-review", "old symbol fully removed"),
            "Bootstrap 2 documentation stories": ("tl-review", "Audience fit"),
            "Bootstrap 2 UI prototype": ("tl-review", "UI_Prototype_Rules.md"),
            "Bootstrap 2 not the merge gate": ("tl-review", "never instruct anyone to merge"),
            "On-Demand 6 answer steps": ("tl-answer", "Report the answer to the orchestrator in one sentence"),
            "Bootstrap 2 AC clarifications": ("tl-answer", "update the story body AC text"),
            "Story Standard TL 8 doc divergence": ("tl-answer", "## Technical Doc Divergence"),
            "On-Demand 1 master gate": ("tl-implement", "Do not open a PR targeting master"),
            "On-Demand 4 status transitions": ("tl-implement", "## PR ready for peer review"),
            "On-Demand 2 anchoring": ("tl-anchor", "Rejected Alternative"),
        }
        for row, (skill, phrase) in rows.items():
            with self.subTest(row=row):
                self.assertIn(phrase, self.template(skill))

    def test_tl_instructions_template_carries_the_load_map_not_the_rules_routing(self):
        instructions = (self.TEMPLATES / "instructions/technical_lead_instructions_template.md").read_text(encoding="utf-8")
        self.assertIn("## Load Map", instructions)
        for skill in ("tl-core", "tl-review", "tl-answer", "tl-implement", "tl-design", "tl-anchor", "pr-review"):
            self.assertIn(f"`{skill}`", instructions)
        for gone in ("## Selected Common Routing", "Agent_Common_Bootstrap.md` in full", "Technical_Lead_Rules_", "Story_Standard_TL", "change-metadata", "Answer-a-Question Task"):
            self.assertNotIn(gone, instructions)
        core = self.template("tl-core")
        load_map = instructions.split("## Load Map", 1)[1].split("**Resumed sessions:**", 1)[0]
        for row in [l for l in load_map.splitlines() if l.startswith("| ") and "At spawn" not in l and "| When |" not in l]:
            for skill in re.findall(r"`([a-z-]+)`", row.split("|")[2]):
                self.assertIn(f"`{skill}`", core, row)

    def test_pr_review_template_names_tl_review(self):
        self.assertIn("in the `tl-review` skill", self.template("pr-review"))
        self.assertNotIn("Technical_Lead_Rules_Bootstrap.md §3", (self.TEMPLATES / "rules/Story_Standard_template.md").read_text(encoding="utf-8"))


class Phase2SkillTemplatesTests(unittest.TestCase):
    """ST-000310: Phase 2 skill templates, Phase 2 generated blocks and the design section 9 target mapping."""
    blocks = load("generate_common_blocks")
    TEMPLATES = ".mt-agent-devkit/distribution/phase2/templates/"
    fixture = CommonSkillsTests.fixture
    edit = CommonSkillsTests.edit

    def template(self, name):
        return (ROOT / self.TEMPLATES / "skills" / name / "SKILL_template.md").read_text(encoding="utf-8")

    def test_every_shipped_skill_has_a_template_except_change_metadata(self):
        shipped = {p.parent.name for p in (ROOT / validator.SKILL_TEMPLATES).glob("*/SKILL_template.md")}
        self.assertEqual(set(validator.COMMON_SKILLS + validator.DEV_SKILLS) - {"change-metadata"},
                         shipped & set(validator.COMMON_SKILLS + validator.DEV_SKILLS))
        self.assertEqual([], validator.skill_template_errors(ROOT, wrappers))
        # The project-docs template omits the internal-only `_template` naming rule (design B5).
        self.assertNotIn("_template", self.template("project-docs"))
        for name in shipped:
            self.assertNotIn("change-metadata", self.template(name), name)

    def test_phase2_blocks_are_sourced_only_from_phase2_templates(self):
        phase2 = [b for b in self.blocks.BLOCKS if b.layer == "phase2"]
        internal = {(b.skill, b.part, b.target.removeprefix(".mt-agent-devkit/rules/")) for b in self.blocks.BLOCKS if b.layer == "internal"}
        mirrored = {(b.skill, b.part, b.target.removeprefix(self.TEMPLATES + "rules/").replace("_template.md", ".md")) for b in phase2}
        self.assertEqual(internal, mirrored)
        for item in phase2:
            self.assertTrue(item.target.startswith(self.TEMPLATES + "rules/"), item)
        self.assertEqual([], self.blocks.findings())
        # A Phase 2 part edit drifts only the Phase 2 targets; the internal copies never take it.
        root = self.fixture()
        skill = self.blocks.source("troubleshooting", "phase2")
        self.edit(root, skill, "Do not resume the blocked task", "Resume the blocked task")
        errors = self.blocks.findings(root)
        self.assertEqual({e.split(":")[0] for e in errors},
                         {self.TEMPLATES + "rules/Agent_Common_Read_On_Demand_template.md", self.TEMPLATES + "rules/Agent_Common_Troubleshooting_template.md"})
        # A layer-neutral copy that drifts from its internal skill fails.
        copy = self.blocks.source("retro", "phase2")
        (root / copy).write_text((root / copy).read_text(encoding="utf-8") + "drift\n", encoding="utf-8")
        self.assertIn(f"{copy}: differs from {self.blocks.source('retro', 'internal')}", self.blocks.findings(root))

    def test_design_section_9_rows_have_their_text_in_the_named_skill(self):
        rows = {  # design section 9 target section -> (skill, distinctive phrase)
            "Bootstrap 1 read contract": ("dev-core", "This map is the read contract"),
            "2 before starting": ("dev-implement", "Read every existing file the story modifies"),
            "2 design first": ("dev-implement", "Design approved"),
            "2 questions": ("raise-question", "do not begin implementation until every blocking question"),
            "2 start": ("git-workflow", "branch_preflight.py create"),
            "3 status": ("dev-core", "the reviewer sets Testing"),
            "4 development standard": ("clean-code", "docs/wiki/Development_Standards.md"),
            "4 source naming": ("clean-code", "`utils`, `helpers`, `types`, `errors`, `interface`"),
            "4 shared helper": ("clean-code", "Shared helper scope"),
            "4 caller trace": ("clean-code", "Caller trace"),
            "4 story files": ("dev-core", "{RUNTIME_ROOT}/docs/stories/ST-XXXXXX.md"),
            "5 local-verify": ("pre-pr-gate", "Local_Verify.md"),
            "5 check table": ("pre-pr-gate", "`{integration-test-command}`"),
            "5 aggregate": ("pre-pr-gate", "Aggregate first"),
            "5 short-circuit": ("pre-pr-gate", "Short-circuiting gates"),
            "5 production build": ("pre-pr-gate", "Production build"),
            "5 test note": ("pre-pr-gate", "`{test-command}` — PASS"),
            "5 rename sweep": ("pre-pr-gate", 'grep -rn "<old-name>" docs/'),
            "5 credential": ("credential-gate", "Never self-approve a skip"),
            "5 spec first": ("dev-implement", "Spec first"),
            "6 git workflow": ("git-workflow", "[ST-XXXXXX][FEATURE] Story title"),
            "13 always-on": ("working-record", "Working record cap:"),
            "On-Demand 7 blockers": ("raise-question", "## 4. Blockers"),
            "10 consultation": ("raise-question", "Mid-implementation consultation needed"),
            "11 live conflicts": ("raise-question", "the live instruction takes precedence"),
            "8 document placement": ("project-docs", "Document_Index.md"),
            "9 peer review": ("pr-review", "Stub/TODO re-check"),
            "12 developer as reviewer": ("pr-review", "gh pr diff <number>`"),
            "13 hotfix": ("dev-hotfix", "fix/ST-XXXXXX/short-description"),
            "14 refine": ("dev-refine", "Step-positioning check"),
            "15 comment CI paste": ("pr-review", "gh pr checks <PR-number>"),
            "16 doc divergence": ("dev-verify", "## 1. Technical Doc Divergence"),
            "17 endpoint": ("dev-verify", "## 2. Touched-Endpoint Verification"),
            "18 sandbox": ("dev-verify", "docker compose"),
        }
        for row, (skill, phrase) in rows.items():
            with self.subTest(row=row):
                self.assertIn(phrase, self.template(skill))
        # Pre-merge item 7 (Developer sets status:done) is dropped (N4).
        self.assertNotIn("status:done", self.template("pre-pr-gate"))
        # The Phase 2 Developer instructions carry the load map, not the old rules routing.
        instructions = (ROOT / self.TEMPLATES / "instructions/developer_instructions_template.md").read_text(encoding="utf-8")
        self.assertIn("## Load Map", instructions)
        for gone in ("## Selected Common Routing", "Agent_Common_Bootstrap.md` in full", "Developer_Rules_", "change-metadata"):
            self.assertNotIn(gone, instructions)


class SprintStatusSkillTests(unittest.TestCase):
    """ST-000335: the sprint-state checks have one owner, the sprint-status skill."""
    PHASE2 = ".mt-agent-devkit/distribution/phase2/templates/"
    CONSUMERS = {"po-plan-sprint": "(`sprint-status` sections 1 to 4)", "dev-refine": "(`sprint-status` section 5)"}
    # Fragments of the moved rules; each may appear only in the owner skill.
    # Shipped only: this repo has no Analyze Requirements workflow.
    ANALYZE = PHASE2 + "shared/workflows/Analyze_Requirements_Workflow_Shared_template.md"
    IN_FLIGHT = ("status:in-progress", "status:review", "status:testing", "`in-progress`, `review`")
    RULES = ("status:in-progress", "sprint-{N+1}", "ltrimstr(\"sprint-\")", "In Progress`", "Planned` in", "gh label list",
             "Sprint_{N+1}_Overview.md` already", "highest `sprint-N`", "highest sprint number")

    def read(self, relative):
        return (ROOT / relative).read_text(encoding="utf-8")

    def layers(self):
        return ((".mt-agent-devkit/skills/{}/SKILL.md", ".mt-agent-devkit/workflows/"),
                (self.PHASE2 + "skills/{}/SKILL_template.md", self.PHASE2 + "shared/workflows/"))

    def workflow(self, folder, name):
        return self.read(folder + name + ("_Shared_template.md" if "shared" in folder else ".md"))

    def test_frontmatter_budgets_sections_and_wrappers(self):
        inventory = {e["source"]: e for e in json.loads(self.read(".mt-agent-devkit/contracts/migration-inventory.json"))["files"]}
        for skill, _ in self.layers():
            text = self.read(skill.format("sprint-status"))
            self.assertEqual("sprint-status", wrappers.skill_frontmatter(text)["name"])
            self.assertLessEqual(len(text.encode("utf-8")), 4000)
            self.assertEqual(["1", "2", "3", "4", "5", "6"], re.findall(r"^## (\d)\. ", text, re.M))
        self.assertLessEqual(len(self.read(self.PHASE2 + "skills/po-plan-sprint/SKILL_template.md").encode("utf-8")), 3200)
        for provider in validator.PROVIDERS:
            entry = inventory[f".{provider}/skills/sprint-status/SKILL.md"]
            self.assertEqual(wrappers.render(entry), self.read(entry["source"]))
        self.assertEqual([], validator.skill_reference_errors(ROOT))
        self.assertEqual([], validator.skill_template_errors(ROOT, wrappers))

    def test_shipped_skill_covers_both_modes_and_internal_is_github_only(self):
        internal = self.read(".mt-agent-devkit/skills/sprint-status/SKILL.md")
        shipped = self.read(self.PHASE2 + "skills/sprint-status/SKILL_template.md")
        self.assertNotIn("trict", internal)
        self.assertIn("--repo mycom08/mt-agent-devkit", internal)
        self.assertNotIn("mycom08", shipped)
        for phrase in ("Strict mode, feature sprint", "Strict mode, non-feature sprint", "**GitHub mode**",
                       "Product_Backlog.md", "Analysis Open Topic"):
            self.assertIn(phrase, shipped)

    def test_consumers_use_the_skill_and_do_not_repeat_the_rules(self):
        for skill, folder in self.layers():
            texts = {}
            for name, use in self.CONSUMERS.items():
                texts[name] = self.read(skill.format(name))
                self.assertIn("`sprint-status`", validator.REQUIRES.search(texts[name]).group(1), name)
                self.assertIn(use, texts[name], name)
            for name in ("Plan_Sprint_Workflow", "Refine_Sprint_Workflow"):
                texts[name] = self.workflow(folder, name)
                self.assertIn(".mt-agent-devkit/skills/sprint-status/SKILL.md", texts[name], name)
            for name, text in texts.items():
                for rule in self.RULES:
                    self.assertNotIn(rule, text, f"{folder}{name}: {rule}")

    def test_plan_sprint_checks_sprint_labels_first_and_never_fixes_silently(self):
        for skill, folder in self.layers():
            rules = self.read(skill.format("sprint-status")).split("## 6. ")[1]
            self.assertIn("analysis-open-topic", rules)
            self.assertIn("change", rules.splitlines()[-1])
            self.assertIn("(`sprint-status` section 6)", self.read(skill.format("po-plan-sprint")))
            text = self.workflow(folder, "Plan_Sprint_Workflow")
            self.assertLess(text.index("`sprint-status` section 6"), text.index("3. PO checks the active sprint"))
            for phrase in ("asks whether to continue planning", "Never fix a violation silently",
                           "unless the user confirms"):
                self.assertIn(phrase, text)

    def test_analyze_requirements_points_to_the_in_flight_check(self):
        text = self.read(self.ANALYZE)
        condition = next(line for line in text.splitlines() if "No story is mid-pipeline" in line)
        self.assertIn("section 1 of the `sprint-status` skill", condition)
        self.assertIn(".mt-agent-devkit/skills/sprint-status/SKILL.md", condition)
        for rule in self.IN_FLIGHT:
            self.assertNotIn(rule, text, rule)

    def test_bundle_ships_the_skill_with_a_wrapper_per_provider(self):
        manifest = json.loads(self.read(".mt-agent-devkit/distribution/phase2/bundle/deployment.json"))
        live = {f["destination"] for f in manifest["files"] if f["phase"] != "retirement"}
        self.assertIn(".mt-agent-devkit/skills/sprint-status/SKILL.md", live)
        for provider in validator.PROVIDERS:
            self.assertIn(f".{provider}/skills/sprint-status/SKILL.md", live)


class ProjectStatusSkillTests(unittest.TestCase):
    """ST-000392: a read-only status report skill, routed from the entrypoints."""
    PHASE2 = ".mt-agent-devkit/distribution/phase2/"
    SKILLS = (".mt-agent-devkit/skills/project-status/SKILL.md",
              PHASE2 + "templates/skills/project-status/SKILL_template.md")
    PHRASES = ("report current status", "report project status", "report working status",
               "status report", "daily status", "quick check status")

    def read(self, relative):
        return (ROOT / relative).read_text(encoding="utf-8")

    def test_every_trigger_is_in_the_descriptions_and_routes(self):
        texts = {path: wrappers.skill_frontmatter(self.read(path))["description"] for path in self.SKILLS}
        for path in ("AGENTS.md", ".mt-agent-devkit/instructions/orchestrator_instructions.md",
                     self.PHASE2 + "templates/shared/Repo_Root_Shared_template.md",
                     self.PHASE2 + "bundle/assets/root_repo"):
            texts[path] = self.read(path)
        for path, text in texts.items():
            for phrase in self.PHRASES:
                self.assertIn(f'"{phrase}"', text, path)
            self.assertNotIn('"sprint status"', text, path)

    def test_report_order_and_sprint_rules_stay_with_their_owner(self):
        for path in self.SKILLS:
            text = self.read(path)
            self.assertIn("`sprint-status`", validator.REQUIRES.search(text).group(1))
            self.assertIn("`sprint-status` sections 1 to 4 and 6", text)
            for rule in SprintStatusSkillTests.RULES:
                self.assertNotIn(rule, text, f"{path}: {rule}")
            report = text.split("## 2. Report")[1]
            order = [report.index(f"**{name}:**") for name in
                     ("Sprint", "Work in flight", "Problems", "Roadmap", "Next action", "Not checked")]
            self.assertEqual(sorted(order), order, path)
            self.assertIn("Change no file, label, issue or PR", text)

    def test_bundle_ships_the_skill_to_repositories_only(self):
        manifest = json.loads(self.read(self.PHASE2 + "bundle/deployment.json"))
        files = {f["destination"]: f for f in manifest["files"] if f["phase"] != "retirement"}
        for destination in [".mt-agent-devkit/skills/project-status/SKILL.md"] + [
                f".{provider}/skills/project-status/SKILL.md" for provider in validator.PROVIDERS]:
            self.assertEqual(["repo"], files[destination]["profiles"], destination)


class StoryImplementationPlanTests(unittest.TestCase):
    """ST-000404: a plan template and a skill that points to it, shipped to targets."""
    PHASE2 = ".mt-agent-devkit/distribution/phase2/"
    SKILLS = (".mt-agent-devkit/skills/story-implementation-plan/SKILL.md",
              PHASE2 + "templates/skills/story-implementation-plan/SKILL_template.md")
    TEMPLATES = (".mt-agent-devkit/templates/plan/Story_Implementation_Plan.md",
                 PHASE2 + "templates/plan/Story_Implementation_Plan_template.md")
    SECTIONS = ("Purpose and Scope", "Decisions", "Current State at Base", "Code Impact Map", "Steps",
                "Tests", "Risks and Side Effects", "Verification")

    def read(self, relative):
        return (ROOT / relative).read_text(encoding="utf-8")

    def test_template_has_the_sections_in_order_and_copies_match(self):
        self.assertEqual(self.read(self.TEMPLATES[0]), self.read(self.TEMPLATES[1]))
        text = self.read(self.TEMPLATES[0])
        order = [text.index(f"## {n}. {name}") for n, name in enumerate(self.SECTIONS, 1)]
        self.assertEqual(sorted(order), order)
        self.assertLess(order[-1], text.index("## Amendments"))
        for field in ("**Base commit:**", "**Status:** Draft", "**Tier:**", "**Size:**"):
            self.assertIn(field, text)

    def test_skill_states_tier_limits_and_contract_once_and_stays_in_budget(self):
        self.assertEqual(self.read(self.SKILLS[0]), self.read(self.SKILLS[1]))
        text = self.read(self.SKILLS[0])
        self.assertLessEqual(len(text.encode()), 4000)
        self.assertEqual(1, text.count("at most 8 steps"))
        for phrase in ("2,000 lines", "4,000 lines", "Standard stop conditions", "Amendments",
                       "Technical Lead and QA both review", "docs/plan/ST-XXXXXX_Implementation_Plan.md"):
            self.assertIn(phrase, text)
        self.assertIn(".mt-agent-devkit/templates/plan/Story_Implementation_Plan.md", text)

    def test_bundle_ships_skill_and_template(self):
        manifest = json.loads(self.read(self.PHASE2 + "bundle/deployment.json"))
        files = {f["destination"] for f in manifest["files"] if f["phase"] != "retirement"}
        for destination in [".mt-agent-devkit/skills/story-implementation-plan/SKILL.md",
                            ".mt-agent-devkit/templates/plan/Story_Implementation_Plan.md"] + [
                f".{provider}/skills/story-implementation-plan/SKILL.md" for provider in validator.PROVIDERS]:
            self.assertIn(destination, files)


class AdrFormatInvariantTests(unittest.TestCase):
    """ST-000245: the shipped tl-design ADR format keeps all five NFR headings."""
    RELATIVE = f"{validator.SKILL_TEMPLATES}/tl-design/SKILL_template.md"

    def errors_for(self, text):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / self.RELATIVE
            path.parent.mkdir(parents=True)
            path.write_text(text, encoding="utf-8")
            return validator.adr_format_errors(Path(folder))

    def shipped(self):
        return (ROOT / self.RELATIVE).read_text(encoding="utf-8")

    def test_shipped_section_passes(self):
        self.assertEqual([], self.errors_for(self.shipped()))

    def test_each_missing_nfr_heading_fails(self):
        for name in ("Performance impact", "Scalability", "Security", "Reliability", "Observability"):
            with self.subTest(heading=name):
                heading = f"### {name}\n"
                self.assertIn(heading, self.shipped())
                self.assertEqual([f"ADR format lacks NFR heading '{name}': {self.RELATIVE}"],
                                 self.errors_for(self.shipped().replace(heading, "")))

    def test_heading_outside_the_section_does_not_count(self):
        moved = self.shipped().replace("### Security\n", "") + "\n## 8. Other\n\n### Security\n"
        self.assertEqual([f"ADR format lacks NFR heading 'Security': {self.RELATIVE}"], self.errors_for(moved))

    def test_missing_section_fails(self):
        self.assertEqual([f"missing ADR format section: {self.RELATIVE}"],
                         self.errors_for(self.shipped().replace("ADR Format", "Other")))

    def test_canonical_section_matches_the_shipped_one(self):
        canonical = (ROOT / ".mt-agent-devkit/skills/tl-design/SKILL.md").read_text(encoding="utf-8")
        self.assertEqual(validator.ADR_SECTION.search(self.shipped()).group(1),
                         validator.ADR_SECTION.search(canonical).group(1))


class Phase2OtherRolesPointerTests(unittest.TestCase):
    """ST-000312: Phase 2 TL, QA, UI/UX, BA and PO templates point to the common skill templates."""
    TEMPLATES = ROOT / ".mt-agent-devkit/distribution/phase2/templates"
    def text(self, relative):
        return (self.TEMPLATES / relative).read_text(encoding="utf-8")

    def test_no_template_cites_clean_code_rules(self):
        # ST-000311 deleted the old Developer templates, the last ones citing it, and cleaned the Sync lists.
        self.assertEqual([], sorted(p.name for p in self.TEMPLATES.rglob("*.md") if "Clean_Code_Rules.md" in p.read_text(encoding="utf-8")))
        self.assertIn("`clean-code`", self.text("skills/tl-review/SKILL_template.md"))

    def test_implementer_gates_and_procedures_point_to_skills(self):
        skill = ".mt-agent-devkit/skills/{}/SKILL.md".format
        expected = {
            "rules/UI_UX_Designer_Rules_template.md": ("raise-question", "git-workflow", "project-docs", "working-record"),
            "rules/Business_Analyst_Rules_template.md": ("pre-pr-gate", "comment"),
            "instructions/business_analyst_instructions_template.md": ("project-docs",),
        }
        for relative, skills in expected.items():
            text = self.text(relative)
            for name in skills:
                self.assertIn(skill(name), text, (relative, name))
            # No restated pre-PR check table or mid-implementation consultation format survives.
            self.assertNotIn("| Change type | Required local check |", text, relative)
            self.assertNotIn("Mid-implementation consultation needed", text, relative)
        # TL as implementer runs the stricter gate: no docs-only exemption is left (design section 6).
        self.assertNotIn("| Docs or config only | Exempt |", self.text("skills/tl-implement/SKILL_template.md"))
        self.assertNotIn("Conventional Commits", self.text("rules/UI_UX_Designer_Rules_template.md"))

    def test_po_skill_templates_point_to_common_skills(self):
        self.assertIn("**Requires:** `agent-security`, `working-record`", self.text("skills/po-core/SKILL_template.md"))
        self.assertIn("**Requires:** `po-core`, `project-docs`", self.text("skills/po-plan-docs/SKILL_template.md"))
        self.assertNotIn("## Placement and Naming", self.text("skills/po-plan-docs/SKILL_template.md"))
        for name in ("po-comment", "po-answer-questions"):
            self.assertIn("`comment`", self.text(f"skills/{name}/SKILL_template.md"))
        self.assertNotIn("**Same-pass body update.**", self.text("skills/po-comment/SKILL_template.md"))

    def test_document_index_is_the_single_path_list(self):
        priming = self.text("context/Project_Priming_template.md")
        section = priming.split("## 6. Internal Project Documents", 1)[1].split("\n## ", 1)[0]
        self.assertIn("Document_Index.md", section)
        self.assertNotIn("`docs/", section)
        index = self.text("context/Document_Index_template.md")
        for path in ("docs/plan/Implementation_Roadmap.md", "docs/plan/Product_Backlog.md", "docs/sprints/Sprint_N_Overview.md",
                     "docs/wiki/Code_Review_Checklist.md", "docs/api/{project-api-spec}.yaml", "tests/feature/<feature_name>/report/"):
            self.assertIn(path, index)
        cited = [p.name for p in self.TEMPLATES.rglob("*.md") if "Priming.md §Internal Documents" in p.read_text(encoding="utf-8")]
        self.assertEqual([], cited)


class PoExecutionSettingTests(unittest.TestCase):
    """ST-000291: the po_execution setting and the contracts that let the orchestrator act as PO."""
    PHASE2 = ".mt-agent-devkit/distribution/phase2/templates/"
    ACTOR = "the orchestrator acting as PO under `po_execution: orchestrator`"

    def read(self, relative):
        return (ROOT / relative).read_text(encoding="utf-8")

    def test_init_creates_subagent_default_and_sync_never_overwrites(self):
        builder = validator.module("bundle_builder_291", ROOT / ".mt-agent-devkit/distribution/phase2/build_bundle.py")
        deployment = validator.module("bundle_deployment_291", ROOT / ".mt-agent-devkit/distribution/phase2/deployment.py")
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder); bundle = base / "bundle"; builder.build(ROOT, bundle)
            manifest = bundle / "deployment.json"
            items = [f for f in json.loads(manifest.read_text(encoding="utf-8"))["files"] if f["destination"] == ".mt-agent-devkit/project_settings.json"]
            self.assertEqual([("project_owned", "create_if_absent", "content")], [(f["ownership"], f["renderer"], f["phase"]) for f in items])
            source = dict(kind="local", tag=None, commit="a" * 40, snapshot_version="0.1.55-SNAPSHOT", manifest_sha256=deployment.digest(manifest.read_bytes()))
            target = base / "target"; target.mkdir()
            bound = {"claude": {"PROVIDER_ROOT": ".claude", "RUNTIME_ROOT": ".claude/agents", "COMMAND_ROOT": ".claude/agents"}}
            adaptations = {"CLAUDE.md": "# Fixture\n", ".mt-agent-devkit/context/Project_Priming.md": "# Fixture\n", ".mt-agent-devkit/context/Document_Index.md": "# Docs\n", ".gitignore": "# Ignore\n"}
            deployment.apply(target, deployment.plan(target, manifest, source, "github", "repo", bound, adaptations))
            settings = target / ".mt-agent-devkit/project_settings.json"
            self.assertEqual(json.loads(settings.read_text(encoding="utf-8")), {"po_execution": "subagent", "sprint_capacity": 60, "implementation_plan": False})
            settings.write_text('{"po_execution": "orchestrator"}\n', encoding="utf-8")
            deployment.apply(target, deployment.plan(target, manifest, source, "github", "repo", bound, adaptations))
            deployment.verify(target)
            self.assertEqual(settings.read_text(encoding="utf-8"), '{"po_execution": "orchestrator"}\n')
            # No entrypoint mirror: the managed CLAUDE.md block never states the setting.
            self.assertNotIn("po_execution", (target / "CLAUDE.md").read_text(encoding="utf-8"))

    def test_orchestrator_pins_setting_and_documents_the_trade_off(self):
        for relative in (".mt-agent-devkit/instructions/orchestrator_instructions.md", self.PHASE2 + "shared/orchestrator_instructions_shared_template.md"):
            with self.subTest(relative=relative):
                text = self.read(relative)
                for required in ("project_settings.py po_execution", "**PO Execution:**", "A resumed run uses its pinned value",
                                 "resolves to `subagent` and the script reports it once", "**Accepted trade-off:**", "one actor both merges and records acceptance"):
                    self.assertIn(required, text)
        for relative in (".mt-agent-devkit/workflows/Sprint_Workflow.md", self.PHASE2 + "shared/workflows/Sprint_Workflow_Shared_template.md"):
            self.assertIn("**PO Execution:** <subagent | orchestrator>", self.read(relative))

    def test_story_standard_and_record_access_contracts_are_amended(self):
        for relative in (".mt-agent-devkit/rules/Story_Standard.md", self.PHASE2 + "rules/Story_Standard_template.md"):
            with self.subTest(relative=relative):
                text = self.read(relative)
                done = next(line for line in text.splitlines() if line.startswith("| **Done** |"))
                role = next(line for line in text.splitlines() if line.startswith("| **PO** |"))
                section = text[text.index("## 14."):text.index("## 15.")]
                self.assertIn(self.ACTOR, done)
                self.assertIn(self.ACTOR, role)
                self.assertEqual(3, section.count(self.ACTOR))
                self.assertIn("In `orchestrator` mode, the scope decision is the user's.", section)
        for relative in (".mt-agent-devkit/rules/Agent_Common_Bootstrap.md", ".mt-agent-devkit/rules/Agent_Common_Working_Record.md",
                         self.PHASE2 + "rules/Agent_Common_Bootstrap_template.md", self.PHASE2 + "rules/Agent_Common_Working_Record_template.md"):
            self.assertIn(self.ACTOR + " owns the PO record and memory for that activity", self.read(relative), relative)


class AgentModelsSettingTests(unittest.TestCase):
    """ST-000322: the agent_models override survives sync and update, and the contracts describe it."""
    PHASE2 = ".mt-agent-devkit/distribution/phase2/templates/"

    def read(self, relative):
        return (ROOT / relative).read_text(encoding="utf-8")

    def test_init_creates_no_overrides_and_sync_update_keep_an_existing_block(self):
        builder = validator.module("bundle_builder_322", ROOT / ".mt-agent-devkit/distribution/phase2/build_bundle.py")
        deployment = validator.module("bundle_deployment_322", ROOT / ".mt-agent-devkit/distribution/phase2/deployment.py")
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder); bundle = base / "bundle"; builder.build(ROOT, bundle)
            manifest = bundle / "deployment.json"
            source = dict(kind="local", tag=None, commit="a" * 40, snapshot_version="0.1.55-SNAPSHOT", manifest_sha256=deployment.digest(manifest.read_bytes()))
            target = base / "target"; target.mkdir()
            bound = {"claude": {"PROVIDER_ROOT": ".claude", "RUNTIME_ROOT": ".claude/agents", "COMMAND_ROOT": ".claude/agents"}}
            adaptations = {"CLAUDE.md": "# Fixture\n", ".mt-agent-devkit/context/Project_Priming.md": "# Fixture\n", ".mt-agent-devkit/context/Document_Index.md": "# Docs\n", ".gitignore": "# Ignore\n"}
            deployment.apply(target, deployment.plan(target, manifest, source, "github", "repo", bound, adaptations))
            settings = target / ".mt-agent-devkit/project_settings.json"
            self.assertNotIn("agent_models", json.loads(settings.read_text(encoding="utf-8")))
            block = '{"po_execution": "subagent", "agent_models": {"Developer": {"model": "opus"}, "closure": {"effort": "low"}}}\n'
            settings.write_text(block, encoding="utf-8")
            for _ in range(2):  # the second pass is the sync or update re-run over an existing file
                deployment.apply(target, deployment.plan(target, manifest, source, "github", "repo", bound, adaptations))
                deployment.verify(target)
                self.assertEqual(settings.read_text(encoding="utf-8"), block)
            self.assertNotIn("agent_models", (target / "CLAUDE.md").read_text(encoding="utf-8"))

    def test_orchestrator_pipeline_stages_and_guide_describe_the_setting(self):
        for relative in (".mt-agent-devkit/instructions/orchestrator_instructions.md", self.PHASE2 + "shared/orchestrator_instructions_shared_template.md"):
            with self.subTest(relative=relative):
                text = self.read(relative)
                for required in ("project_settings.py agent_models --role", "**Agent Models:**", "A resumed run uses its pinned value",
                                 "explicit user instruction, role override, policy override, plan tier, adapter policy, workflow default",
                                 "an unsupported `effort` falls back the same way for that field only", "reported as not applied",
                                 "record the model actually used in the spawn's telemetry row", "never reads or changes `CLAUDE.md` or `AGENTS.md`"):
                    self.assertIn(required, text)
        for relative in (".mt-agent-devkit/workflows/Shared_Pipeline_Stages.md", self.PHASE2 + "shared/workflows/Shared_Pipeline_Stages_Shared_template.md"):
            text = self.read(relative)
            self.assertIn("## Model and Effort Overrides", text, relative)
            self.assertIn('{"agent_models": {"Developer": {"model": "opus"}', text, relative)
        for relative in (".mt-agent-devkit/workflows/Workflow_Guide.md", self.PHASE2 + "workflows/Workflow_Guide_template.md"):
            self.assertIn('{"agent_models": {"Developer": {"model": "opus"} } }', self.read(relative), relative)

    def test_state_schemas_carry_agent_models_forward(self):
        for relative in (".mt-agent-devkit/workflows/Sprint_Workflow.md", ".mt-agent-devkit/workflows/Refine_Sprint_Workflow.md",
                         self.PHASE2 + "shared/workflows/Sprint_Workflow_Shared_template.md", self.PHASE2 + "shared/workflows/Refine_Sprint_Workflow_Shared_template.md"):
            with self.subTest(relative=relative):
                text = self.read(relative)
                self.assertIn("**Agent Models:** <JSON object keyed", text)
                self.assertIn("Set `Agent Models` the same way", text)
                self.assertIn("carry forward unchanged on every", text)
                self.assertIn("never re-read mid-run; a state file that predates the field resolves it once and then pins it, never silently meaning `none`", text)

    def test_each_provider_adapter_states_fallback_and_not_applied(self):
        for provider in (".claude", ".antigravity", ".codex"):
            with self.subTest(provider=provider):
                text = " ".join(self.read(provider + "/harness/Provider_Adapter.md").split())
                self.assertIn("Project model overrides:", text)
                self.assertIn("agent_models", text)
                self.assertIn("unsupported", text)
                self.assertIn("reported as not applied", text)


class OrchestratorPoModeTests(unittest.TestCase):
    """ST-000292: every design section 5 row in the devkit workflows and their Phase 2 templates."""
    PHASE2 = ".mt-agent-devkit/distribution/phase2/templates/"
    ORCH = (".mt-agent-devkit/instructions/orchestrator_instructions.md", PHASE2 + "shared/orchestrator_instructions_shared_template.md")
    ROWS = {
        "Create Stories": ("Inline (already)", "Inline", "`po-core`, `po-write-story`"),
        "Plan Sprint Stages 1, 2, 4": ("Spawn/resume `po_session`", "**Spawn/resume (forced)**", "`po-plan-sprint`"),
        "Refine Sprint Stage 2 (after TL)": ("Spawn/resume", "Inline; TL still answers first", "`po-answer-questions`"),
        "Refine Sprint Stage 4": ("Resume", "Inline", "`po-promote-ready`"),
        "Pipeline Stage 2: Developer question with owner PO": ("Spawn/resume", "Inline", "`po-answer-questions`"),
        "Scope change after Stage 1 starts": ("PO decides", "**Escalate to the user**", "none"),
        "Pipeline Stage 3, QA is the implementer": ("Spawn", "**Spawn (forced)**", "`po-validate-ac`"),
        "Pipeline Stage 4 non-behavioral": ("Inline (already)", "Inline (unchanged)", "none"),
        "Pipeline Stage 4 behavioral": ("Spawn (`closure` policy)", "Inline", "`po-verify-close`"),
        "Sprint Workflow next-story promotion": ("PO", "Inline", "`po-promote-ready`"),
    }

    def read(self, relative):
        return (ROOT / relative).read_text(encoding="utf-8")

    def pair(self, devkit, template):
        return ((".mt-agent-devkit/workflows/" + devkit, self.read(".mt-agent-devkit/workflows/" + devkit)),
                (self.PHASE2 + template, self.read(self.PHASE2 + template)))

    def test_orchestrator_instructions_carry_the_full_behavior_matrix(self):
        for relative in self.ORCH:
            text = self.read(relative)
            table = [line for line in text[text.index("## PO Touchpoints by `PO Execution`"):].splitlines() if line.startswith("| ")]
            for touchpoint, (subagent, orchestrator, skill) in self.ROWS.items():
                with self.subTest(relative=relative, touchpoint=touchpoint):
                    row = next(line for line in table if line.startswith("| " + touchpoint))
                    cells = [cell.strip() for cell in row.strip("|").split("|")]
                    self.assertEqual((cells[1], cells[2]), (subagent, orchestrator))
                    self.assertIn(skill, cells[3])

    def test_inline_procedure_state_telemetry_and_retro_follow_section_7(self):
        for relative in self.ORCH:
            text = self.read(relative)
            for required in (".mt-agent-devkit/skills/<name>/SKILL.md", "verified native skill discovery", "`po_session: inline`", "`**PO Skills:**`",
                             "Product_Owner_Memory.md` in full and record `**PO Memory:** read`", "`## Stored Facts`", "Product_Owner_Working_Record.md",
                             "Stage 4 closure skips it", "role is `Orchestrator`", "`role: PO`, `session_mode: orchestrator_inline`",
                             "`usage_source: unavailable`", "Never extract, capture boundaries or estimate inline usage",
                             "`po_session: inline` with a matching `PO Skills` entry satisfies it"):
                with self.subTest(relative=relative, required=required):
                    self.assertIn(required, text)

    def test_inline_skills_load_at_point_of_use_with_explicit_checks(self):
        """ST-000303: point-of-use loading, numbered per-action checks and one Working Record write rule, in both layers."""
        for relative in self.ORCH:
            text = self.read(relative)
            for required in ("not a bulk-load list", "**Skills, at the point of use.** Load each skill immediately before the action it governs",
                             "`po-comment` (with `comment`) before each post", "`po-write-story` only when an AC",
                             "`po-promote-ready` before each promotion", "only when work is interrupted, blocked or continues in another session, or to clear a recorded blocker, watch-out or in-progress entry"):
                self.assertIn(required, text, relative)
            self.assertNotIn("Before acting, load each listed skill", text, relative)
        for name, required in (("po-promote-ready", ("1. **Open points.**", "2. **AC against the decided approach.**", "TL refinement answers",
                                                     "design-first approval", "3. **Dependencies.**", "`**Depends on:**`", "5. **Promote.**")),
                               ("po-comment", ("## Before Each Post", "2. Run the word count before posting", "write conditions (`po-core`)")),
                               ("po-write-story", ("**AC states the testable requirement only, no rationale.**",)),
                               ("po-core", ("written only under the `working-record` conditions", "Stage 4 closure skips"))):
            for relative in (f".mt-agent-devkit/skills/{name}/SKILL.md", f"{self.PHASE2}skills/{name}/SKILL_template.md"):
                text = self.read(relative)
                for phrase in required:
                    with self.subTest(relative=relative, phrase=phrase):
                        self.assertIn(phrase, text)

    def test_forced_spawns_hold_in_both_modes(self):
        for relative, text in self.pair("Plan_Sprint_Workflow.md", "shared/workflows/Plan_Sprint_Workflow_Shared_template.md"):
            self.assertIn("**forced spawn:** Plan Sprint always spawns a PO in both `PO Execution` modes and never runs inline", text, relative)
            self.assertIn("**Forced PO spawn**", text, relative)
        for relative, text in self.pair("Shared_Pipeline_Stages.md", "shared/workflows/Shared_Pipeline_Stages_Shared_template.md"):
            self.assertIn("always **spawn** Product Owner (**forced spawn** in both `PO Execution` modes, never inline", text, relative)
            self.assertIn("manifest task `po_validation`", text, relative)

    def test_scope_change_after_stage_1_escalates_to_the_user(self):
        for relative in self.ORCH:
            text = self.read(relative)
            self.assertIn("a defer, a split or **any** AC body edit is never decided inline", text)
            self.assertIn("Blocked Story Procedure in `Shared_Pipeline_Stages.md` addressed to the user", text)
        for relative, text in self.pair("Shared_Pipeline_Stages.md", "shared/workflows/Shared_Pipeline_Stages_Shared_template.md"):
            section = text[text.index("### Scope-Change Escalation (`PO Execution: orchestrator`)"):text.index("### Blocked Story Procedure")]
            for required in ("**any** AC body edit is never decided inline", "Every AC body edit counts, whatever its direction",
                             "with the **user** as the owner to tag", "`subagent` mode is unchanged: the PO decides"):
                self.assertIn(required, section, relative)
            self.assertIn("run the Scope-Change Escalation below instead", text, relative)
            self.assertIn("approved (by the user under `PO Execution: orchestrator`, through the Scope-Change Escalation)", text, relative)
        for relative, text in self.pair("Resume_Story_Workflow.md", "shared/workflows/Resume_Story_Workflow_Shared_template.md"):
            self.assertIn("the user's recorded decision is the scope decision", text, relative)
            self.assertIn("resume the recorded stage from the pipeline state file instead of restarting at Stage 0", text, relative)
        for skill in ("po-answer-questions", "po-verify-close"):
            for relative in (f".mt-agent-devkit/skills/{skill}/SKILL.md", f"{self.PHASE2}skills/{skill}/SKILL_template.md"):
                self.assertIn("`po_execution: orchestrator`", self.read(relative), relative)

    def test_each_workflow_touchpoint_routes_on_the_pinned_value(self):
        for relative, text in self.pair("Create_Stories_Workflow.md", "shared/workflows/Create_Stories_Workflow_Shared_template.md"):
            self.assertIn("**Do not spawn a PO agent.**", text, relative)
            self.assertIn("this is the Create Stories row of the PO touchpoint table", text, relative)
        for relative, text in self.pair("Refine_Sprint_Workflow.md", "shared/workflows/Refine_Sprint_Workflow_Shared_template.md"):
            stage2 = text[text.index("## Stage 2"):text.index("## Stage 3")]
            stage4 = text[text.index("## Stage 4"):text.index("## Pipeline Rules")]
            self.assertIn("**`PO Execution: subagent`:** spawn or resume PO", stage2, relative)
            self.assertIn("**`PO Execution: orchestrator`:** after TL completes, the orchestrator answers inline as PO", stage2, relative)
            self.assertIn("`po-core`, `po-answer-questions` and `po-comment`", stage2, relative)
            self.assertIn("**`PO Execution: subagent`:** resume the PO agent via `po_session`", stage4, relative)
            self.assertIn("load `po-core` and `po-promote-ready`", stage4, relative)
            for field in ("**PO Execution:**", "**PO Skills:**", "**PO Memory:**", "inline (`orchestrator` mode)"):
                self.assertIn(field, text, relative)
        for relative, text in self.pair("Shared_Pipeline_Stages.md", "shared/workflows/Shared_Pipeline_Stages_Shared_template.md"):
            consultation = text[text.index("### Mid-Implementation Consultation Procedure"):text.index("### Scope-Change Escalation")]
            self.assertIn("(manifest task `scope_question`). **`PO Execution: orchestrator`:** do not spawn; the orchestrator answers inline as PO", consultation, relative)
            self.assertIn("spawn TL only, then answer the PO part inline", consultation, relative)
            stage4 = text[text.index("## Stage 4 — PO Story Closure"):text.index("## Stage 5")]
            fast = stage4[stage4.index("### Non-behavioral fast path"):stage4.index("### Behavioral path")]
            self.assertIn("Orchestrator executes closure directly — no PO agent spawn", fast, relative)
            self.assertNotIn("PO Execution", fast, relative)  # unchanged in both modes
            behavioral = stage4[stage4.index("### Behavioral path"):stage4.index("### Orchestrator Observation Check")]
            self.assertIn("**`PO Execution: orchestrator`:** do not spawn. The orchestrator closes the story inline as PO", behavioral, relative)
            self.assertIn("load `po-core`, `po-verify-close` and `po-comment`", behavioral, relative)
            self.assertIn("Skip the PO Working Record, record the completion identity with role `Orchestrator`", behavioral, relative)
            self.assertIn("**`PO Execution: subagent`:** steps 1–5 below, unchanged.", behavioral, relative)
            self.assertIn("manifest task `closure`", behavioral, relative)
            self.assertIn("`po_session: inline` with a `stage4-closure` entry in `PO Skills` satisfies this", stage4, relative)
            self.assertIn("`Orchestrator` story-total telemetry row written after Stage 4", stage4, relative)
        for relative, text in self.pair("Sprint_Workflow.md", "shared/workflows/Sprint_Workflow_Shared_template.md"):
            self.assertIn("Under `PO Execution: orchestrator` the orchestrator performs this promotion inline as PO", text, relative)
            self.assertIn("**PO Skills:**", text, relative)
            self.assertIn("A forced PO spawn (Stage 3 with QA as the implementer) still records its real session handle", text, relative)

    def test_r1_comparison_rule_is_documented_with_the_collector(self):
        for relative in self.ORCH:
            text = self.read(relative)
            self.assertIn("telemetry.py compare --subagent", text)
            self.assertIn("is reported as **unmeasured**, never estimated", text)
            self.assertIn("(`usage_source: harness_report`)", text)


if __name__ == "__main__":
    unittest.main()
