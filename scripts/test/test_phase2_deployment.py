"""Meaningful transaction/preservation tests, separate from native discovery."""
import contextlib
import copy
import importlib.util
import io
import json
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
ENGINE = ROOT / ".mt-agent-devkit/distribution/phase2/deployment.py"
spec = importlib.util.spec_from_file_location("phase2_deployment", ENGINE)
d = importlib.util.module_from_spec(spec)
spec.loader.exec_module(d)


class DeploymentTests(unittest.TestCase):
    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory()
        self.addCleanup(self.scratch.cleanup)
        self.root = Path(self.scratch.name)
        self.target = self.root / "target"
        self.target.mkdir()
        self.bundle = self.root / "bundle"
        self.bundle.mkdir()
        (self.bundle / "rule.md").write_bytes(b"shared authority\n")
        (self.bundle / "wrapper.md").write_bytes(b"{{PROVIDER_ROOT}} {{RUNTIME_ROOT}}\n")
        (self.bundle / "memory.md").write_bytes(b"empty seed\n")
        self.manifest = {"schema_version": 1, "layout_version": 2, "minimum_python": "3.10", "profiles": ["repo", "project_root"], "legacy_support": {}, "assets": [], "files": []}
        for name in ("rule", "wrapper", "memory"):
            content = (self.bundle / (name + ".md")).read_bytes()
            self.manifest["assets"].append({"id": name, "path": name + ".md", "sha256": d.digest(content), "bytes": len(content), "kind": "template"})
        for name, path, owner, ownership, renderer, phase in (
            ("rule", ".mt-agent-devkit/rules/Rule.md", "shared", "managed", "copy", "content"),
            ("wrapper", "{{PROVIDER_ROOT}}/harness/Wrapper.md", "selected_provider", "managed", "tokens", "discovery"),
            ("memory", "{{RUNTIME_ROOT}}/memory/Developer_Memory.md", "selected_provider", "runtime_seed", "create_if_absent", "content"),
        ):
            self.manifest["files"].append({"id": name, "sources": [name], "destination": path, "owner": owner, "ownership": ownership, "profiles": ["repo"], "modes": ["github", "strict"], "providers": sorted(d.PROVIDERS), "renderer": renderer, "legacy_paths": [], "phase": phase, "required": True})
        self.path = self.bundle / "deployment.json"
        self.flush()

    def flush(self):
        self.path.write_text(json.dumps(self.manifest), encoding="utf-8")

    def plan(self, provider="codex", mode="github", all_providers=False):
        bound = {p: {"PROVIDER_ROOT": "." + p, "RUNTIME_ROOT": "." + p + "/agents", "COMMAND_ROOT": "." + p + "/agents"} for p in (sorted(d.PROVIDERS) if all_providers else [provider])}
        source = {"kind": "release", "tag": "v0.1.51", "commit": "a" * 40, "snapshot_version": None, "manifest_sha256": d.digest(self.path.read_bytes())}
        return d.plan(self.target, self.path, source, mode, "repo", bound)

    def test_six_combinations_preserve_memory_and_repeat_noop(self):
        for provider in sorted(d.PROVIDERS):
            for mode in ("github", "strict"):
                with self.subTest(provider=provider, mode=mode):
                    target = self.root / (provider + mode)
                    target.mkdir()
                    self.target = target
                    memory = target / ("." + provider) / "agents/memory/Developer_Memory.md"
                    memory.parent.mkdir(parents=True)
                    memory.write_bytes(b"user facts\r\n")
                    d.apply(target, self.plan(provider, mode))
                    self.assertEqual(memory.read_bytes(), b"user facts\r\n")
                    before = {p.relative_to(target): p.read_bytes() for p in target.rglob("*") if p.is_file()}
                    self.assertTrue(d.apply(target, self.plan(provider, mode))["no_op"])
                    self.assertEqual(before, {p.relative_to(target): p.read_bytes() for p in target.rglob("*") if p.is_file()})

    def test_asset_tamper_stops_before_writes(self):
        (self.bundle / "rule.md").write_bytes(b"untrusted changed source")
        with self.assertRaisesRegex(d.Conflict, "asset bytes"):
            self.plan()
        self.assertEqual(list(self.target.iterdir()), [])

    def test_unknown_schema_and_fields_rejected(self):
        for field, value in (("schema_version", 2), ("execute", "unsafe")):
            original = copy.deepcopy(self.manifest)
            self.manifest[field] = value
            self.flush()
            with self.assertRaises(d.Conflict): self.plan()
            self.manifest = original

    def test_escape_and_case_collision_rejected(self):
        for destination in ("../escape.md", "C:/escape.md", "/escape.md"):
            self.manifest["files"][0]["destination"] = destination
            self.flush()
            with self.assertRaises(d.Conflict): self.plan()
        self.manifest["files"][0]["destination"] = ".mt-agent-devkit/rules/Rule.md"
        duplicate = copy.deepcopy(self.manifest["files"][0])
        duplicate["id"] = "collision"
        duplicate["destination"] = ".MT-AGENT-DEVKIT/RULES/RULE.MD"
        self.manifest["files"].append(duplicate)
        self.flush()
        with self.assertRaisesRegex(d.Conflict, "collision"): self.plan()

    def test_custom_managed_file_is_conflict(self):
        path = self.target / ".mt-agent-devkit/rules/Rule.md"
        path.parent.mkdir(parents=True)
        path.write_bytes(b"custom rule")
        with self.assertRaisesRegex(d.Conflict, "unknown baseline"): self.plan()
        self.assertEqual(path.read_bytes(), b"custom rule")

    def test_approved_customization_survives_repeat_and_upstream_change_conflicts(self):
        original = self.plan()
        path = ".mt-agent-devkit/rules/Rule.md"
        adapted = d.plan(self.target, self.path, original["source"], "github", "repo", original["providers"], {path: "custom rule\n"})
        d.apply(self.target, adapted)
        self.assertTrue(d.verify(self.target)["managed_files"][0]["adapted"])
        d.apply(self.target, self.plan())
        self.assertEqual((self.target / path).read_bytes(), b"custom rule\n")
        (self.target / path).write_bytes(b"unreviewed local edit\n")
        with self.assertRaisesRegex(d.Conflict, "divergent adapted baseline"):
            self.plan()
        (self.target / path).write_bytes(b"custom rule\n")
        content = b"new stock rule\n"
        (self.bundle / "rule.md").write_bytes(content)
        self.manifest["assets"][0].update(sha256=d.digest(content), bytes=len(content))
        self.flush()
        with self.assertRaisesRegex(d.Conflict, "review adapted content"):
            self.plan()
        self.assertEqual((self.target / path).read_bytes(), b"custom rule\n")

    def test_project_owned_settings_created_once_and_never_overwritten(self):
        # ST-000291: project_owned + create_if_absent, as the po_execution settings file uses.
        stock = b'{\n  "po_execution": "subagent"\n}\n'
        (self.bundle / "settings.json").write_bytes(stock)
        self.manifest["assets"].append({"id": "settings", "path": "settings.json", "sha256": d.digest(stock), "bytes": len(stock), "kind": "contract"})
        self.manifest["files"].append({"id": "project_settings", "sources": ["settings"], "destination": ".mt-agent-devkit/project_settings.json", "owner": "shared", "ownership": "project_owned", "profiles": ["repo"], "modes": ["github", "strict"], "providers": sorted(d.PROVIDERS), "renderer": "create_if_absent", "legacy_paths": [], "phase": "content", "required": True})
        self.flush()
        settings = self.target / ".mt-agent-devkit/project_settings.json"
        d.apply(self.target, self.plan())
        self.assertEqual(settings.read_bytes(), stock)
        for value in (b'{"po_execution": "orchestrator"}\n', b'{"po_execution": "subagent", "note": 1}\n', b"not json\n"):
            with self.subTest(value=value):
                settings.write_bytes(value)
                plan = self.plan()
                self.assertEqual(next(op for op in plan["operations"] if op["path"] == settings.relative_to(self.target).as_posix())["action"], "preserve")
                self.assertNotIn("no_op", d.apply(self.target, plan))
                self.assertEqual(settings.read_bytes(), value)
                d.verify(self.target)
                self.assertTrue(d.apply(self.target, self.plan())["no_op"])
        content = b'{\n  "po_execution": "subagent",\n  "future": true\n}\n'
        (self.bundle / "settings.json").write_bytes(content)
        self.manifest["assets"][-1].update(sha256=d.digest(content), bytes=len(content))
        self.flush()
        d.apply(self.target, self.plan())
        self.assertEqual(settings.read_bytes(), b"not json\n")

    def test_posix_without_proc_applies_and_recovers(self):
        import os
        from types import SimpleNamespace
        original_is_dir = Path.is_dir
        def no_proc(path):
            return False if str(path) == "/proc" else original_is_dir(path)
        with patch.object(Path, "is_dir", no_proc), patch("subprocess.run", return_value=SimpleNamespace(returncode=0, stdout="Fri Oct  9 01:02:03 2026\n", stderr="")):
            self.assertEqual(d.posix_process_identity(os.getpid()), "ps:Fri Oct  9 01:02:03 2026")
        # Exercise the actual apply and same-owner recovery paths using the
        # non-/proc identity backend without changing pathlib's host flavour.
        with patch.object(d, "process_identity", return_value="ps:Fri Oct  9 01:02:03 2026"):
            with self.assertRaises(OSError): d.apply(self.target, self.plan(), "locked")
            lock = d.load(self.target / d.LOCK)
            d.recover(self.target, lock["transaction_id"])
            d.verify(self.target)

    def test_settings_merge_preserves_custom_permissions_hooks_and_is_idempotent(self):
        before = {"permissions": {"allow": ["Read"], "deny": ["Bash(rm *)"]}, "hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "custom hook"}]}]}, "custom": True}
        required = {"permissions": {"allow": ["Bash(gh pr *)"]}, "hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "python version_notice.py"}]}]}}
        merged = d.provider_settings(json.dumps(before), json.dumps(required))
        self.assertEqual(json.loads(merged)["permissions"]["deny"], before["permissions"]["deny"])
        self.assertTrue(json.loads(merged)["custom"])
        self.assertEqual(d.provider_settings(merged, json.dumps(required)), merged)

    def test_settings_merge_replaces_stale_version_notice_hook(self):
        wanted = {"hooks": [{"type": "command", "command": "python3 x/version_notice.py || python x/version_notice.py"}]}
        required = {"permissions": {"allow": []}, "hooks": {"SessionStart": [wanted]}}
        for stale in ("python .mt-agent-devkit/scripts/version_notice.py", "python3 .mt-agent-devkit/scripts/version_notice.py"):
            with self.subTest(stale=stale):
                before = {"hooks": {"SessionStart": [{"matcher": "startup", "hooks": [{"type": "command", "command": stale}, {"type": "command", "command": "custom hook"}]}]}}
                merged = json.loads(d.provider_settings(json.dumps(before), json.dumps(required)))
                commands = [hook["command"] for session in merged["hooks"]["SessionStart"] for hook in session["hooks"]]
                self.assertEqual(commands.count(wanted["hooks"][0]["command"]), 1)
                self.assertIn("custom hook", commands)
                self.assertNotIn(stale, commands)
                again = d.provider_settings(json.dumps(merged), json.dumps(required))
                self.assertEqual(json.loads(again), merged)

    def test_settings_merge_drops_session_left_empty_by_stale_hook_removal(self):
        wanted = {"hooks": [{"type": "command", "command": "python3 v/version_notice.py || python v/version_notice.py"}]}
        required = {"permissions": {"allow": []}, "hooks": {"SessionStart": [wanted]}}
        before = {"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "python v/version_notice.py"}]}]}}
        merged = json.loads(d.provider_settings(json.dumps(before), json.dumps(required)))
        self.assertEqual(merged["hooks"]["SessionStart"], [wanted])

    def test_runtime_change_after_plan_blocks(self):
        memory = self.target / ".codex/agents/memory/Developer_Memory.md"
        memory.parent.mkdir(parents=True)
        memory.write_bytes(b"before")
        plan = self.plan()
        memory.write_bytes(b"after")
        with self.assertRaises(d.Conflict): d.apply(self.target, plan)
        self.assertFalse((self.target / d.RECEIPT).exists())

    def test_injected_failure_resume_and_delayed_receipt(self):
        plan = self.plan()
        with self.assertRaises(OSError): d.apply(self.target, plan, "applied:0")
        self.assertFalse((self.target / d.RECEIPT).exists())
        lock = d.load(self.target / d.LOCK)
        d.recover(self.target, lock["transaction_id"])
        d.verify(self.target)
        self.assertFalse((self.target / d.LOCK).exists())

    def test_rollback_restores_existing_and_removes_new_files(self):
        d.apply(self.target, self.plan())
        before = (self.target / ".mt-agent-devkit/rules/Rule.md").read_bytes()
        receipt_before = (self.target / d.RECEIPT).read_bytes()
        (self.bundle / "rule.md").write_bytes(b"new rule\n")
        asset = self.manifest["assets"][0]
        asset.update(sha256=d.digest(b"new rule\n"), bytes=len(b"new rule\n"))
        self.flush()
        with self.assertRaises(OSError): d.apply(self.target, self.plan(), "verified")
        lock = d.load(self.target / d.LOCK)
        d.recover(self.target, lock["transaction_id"], rollback=True)
        self.assertEqual((self.target / ".mt-agent-devkit/rules/Rule.md").read_bytes(), before)
        self.assertEqual((self.target / d.RECEIPT).read_bytes(), receipt_before)

    def test_rollback_rejects_intervening_edit(self):
        with self.assertRaises(OSError): d.apply(self.target, self.plan(), "verified")
        rule = self.target / ".mt-agent-devkit/rules/Rule.md"
        rule.write_bytes(b"human changed after interruption")
        lock = d.load(self.target / d.LOCK)
        with self.assertRaisesRegex(d.Conflict, "intervening edit"):
            d.recover(self.target, lock["transaction_id"], rollback=True)
        self.assertEqual(rule.read_bytes(), b"human changed after interruption")

    def test_multiple_providers_have_one_rule_and_separate_wrappers(self):
        d.apply(self.target, self.plan(all_providers=True))
        self.assertEqual(len(list((self.target / ".mt-agent-devkit/rules").glob("*.md"))), 1)
        for provider in d.PROVIDERS:
            self.assertIn(("." + provider).encode(), (self.target / ("." + provider) / "harness/Wrapper.md").read_bytes())

    def test_mode_switch_and_active_pipeline_block(self):
        d.apply(self.target, self.plan())
        with self.assertRaisesRegex(d.Conflict, "switching"): self.plan(mode="strict")
        state = self.target / ".codex/agents/tmp/sprint_pipeline_state.md"
        state.parent.mkdir(parents=True, exist_ok=True)
        state.write_text("**Stage:** 1\n")
        with self.assertRaisesRegex(d.Conflict, "nonterminal"): self.plan()

    def test_initial_journal_write_failure_never_publishes_lock(self):
        value = self.plan()
        with patch.object(d, "jsonwrite", side_effect=OSError("journal disk failure")):
            with self.assertRaisesRegex(OSError, "journal disk failure"):
                d.apply(self.target, value)
        self.assertFalse((self.target/d.LOCK).exists())
        self.assertFalse((self.target/".mt-agent-devkit/rules/Rule.md").exists())
        d.apply(self.target, self.plan())
        d.verify(self.target)

    def test_lock_publication_failure_cleans_prepared_file_and_keeps_target_unlocked(self):
        with patch.object(d.os,"link",side_effect=OSError("hard links unavailable")):
            with self.assertRaisesRegex(OSError,"hard links unavailable"):
                d.apply(self.target,self.plan())
        self.assertFalse((self.target/d.LOCK).exists())
        self.assertFalse(list(self.target.glob(d.LOCK+".*.prepared")))
        self.assertFalse((self.target/".mt-agent-devkit/rules/Rule.md").exists())
        d.apply(self.target,self.plan()); d.verify(self.target)

    def test_real_process_interruption_at_initial_publication_boundaries(self):
        for boundary in ("journal_prepared", "locked"):
            for rollback in (False, True):
                with self.subTest(boundary=boundary, rollback=rollback):
                    self.target = self.root/(boundary+str(rollback)); self.target.mkdir()
                    value = self.plan(); plan_path = self.root/"child-plan.json"
                    plan_path.write_text(json.dumps(value),encoding="utf-8")
                    code = "import importlib.util,json,os; s=importlib.util.spec_from_file_location('d',"+repr(str(ENGINE))+");d=importlib.util.module_from_spec(s);s.loader.exec_module(d);d.checkpoint=lambda name,fail_at=None: os._exit(73) if name=="+repr(boundary)+" else None;d.apply("+repr(str(self.target))+",json.load(open("+repr(str(plan_path))+")))"
                    child=subprocess.run([sys.executable,"-c",code],capture_output=True)
                    self.assertEqual(child.returncode,73)
                    if boundary == "journal_prepared":
                        self.assertFalse((self.target/d.LOCK).exists())
                        d.apply(self.target,self.plan()); d.verify(self.target)
                    else:
                        lock=d.load(self.target/d.LOCK)
                        self.assertTrue((self.target/lock["journal"]).is_file())
                        d.recover(self.target,lock["transaction_id"],rollback=rollback)
                        if rollback: self.assertFalse((self.target/d.RECEIPT).exists())
                        else: d.verify(self.target)
                    self.assertFalse((self.target/d.LOCK).exists())

    def test_receipt_edit_blocks_both_recovery_paths_without_losing_recoverability(self):
        for rollback in (False,True):
            with self.subTest(rollback=rollback):
                self.target=self.root/("receipt-edit"+str(rollback));self.target.mkdir()
                with self.assertRaises(OSError):d.apply(self.target,self.plan(),"receipt")
                receipt=self.target/d.RECEIPT; expected=receipt.read_bytes()
                lock=d.load(self.target/d.LOCK); journal=self.target/lock["journal"]
                lock_before=(self.target/d.LOCK).read_bytes(); journal_before=journal.read_bytes()
                receipt.write_bytes(b"human receipt decisions\n")
                with self.assertRaisesRegex(d.Conflict,"receipt edit"):
                    d.recover(self.target,lock["transaction_id"],rollback=rollback)
                self.assertEqual(receipt.read_bytes(),b"human receipt decisions\n")
                self.assertEqual(journal.read_bytes(),journal_before)
                self.assertEqual((self.target/d.LOCK).read_bytes(),lock_before)
                receipt.write_bytes(expected)  # Explicit restoration by the operator.
                d.recover(self.target,lock["transaction_id"],rollback=rollback)
                if rollback:self.assertFalse(receipt.exists())
                else:d.verify(self.target)

    def test_receipt_edit_before_initial_publication_is_preserved(self):
        real_write=d.jsonwrite; changed=False
        def write_with_human_edit(path,value):
            nonlocal changed
            real_write(path,value)
            if not changed and isinstance(value,dict) and "receipt_after_sha256" in value:
                changed=True
                receipt=self.target/d.RECEIPT;receipt.parent.mkdir(parents=True,exist_ok=True)
                receipt.write_bytes(b"human receipt created during transaction\n")
        with patch.object(d,"jsonwrite",side_effect=write_with_human_edit):
            with self.assertRaisesRegex(d.Conflict,"receipt edit"):
                d.apply(self.target,self.plan())
        self.assertEqual((self.target/d.RECEIPT).read_bytes(),b"human receipt created during transaction\n")
        lock=d.load(self.target/d.LOCK)
        (self.target/d.RECEIPT).unlink()  # Explicit operator restores recorded absence.
        d.recover(self.target,lock["transaction_id"])
        d.verify(self.target)

    def test_cli_dead_owner_recovery(self):
        plan = self.plan()
        plan_path = self.root / "plan.json"
        plan_path.write_text(json.dumps(plan))
        code = "import importlib.util,json; s=importlib.util.spec_from_file_location('d',r'" + str(ENGINE) + "');d=importlib.util.module_from_spec(s);s.loader.exec_module(d);d.apply(r'" + str(self.target) + "',json.load(open(r'" + str(plan_path) + "')),'backed_up')"
        child = subprocess.run([sys.executable, "-c", code], capture_output=True)
        self.assertNotEqual(child.returncode, 0)
        lock = d.load(self.target / d.LOCK)
        d.recover(self.target, lock["transaction_id"])
        d.verify(self.target)

    def test_shared_mode_assembly_keeps_real_appendix(self):
        (self.bundle / "rule.md").write_bytes(b"<!-- header -->\n<!-- SHARED-START -->\nshared\n<!-- SHARED-END -->\n")
        (self.bundle / "wrapper.md").write_bytes(b"<!-- Shared logic: source -->\nstrict appendix {{MODE}}\n")
        for asset in self.manifest["assets"]:
            content = (self.bundle / asset["path"]).read_bytes()
            asset.update(sha256=d.digest(content), bytes=len(content))
        self.manifest["files"] = [self.manifest["files"][0]]
        self.manifest["files"][0].update(sources=["rule", "wrapper"], renderer="shared_mode")
        self.flush()
        d.apply(self.target, self.plan(mode="strict"))
        self.assertEqual((self.target / ".mt-agent-devkit/rules/Rule.md").read_text(), "shared\n\n---\n\nstrict appendix strict\n")

    def test_exact_resolution_allows_reviewed_custom_replacement(self):
        path = self.target / ".mt-agent-devkit/rules/Rule.md"
        path.parent.mkdir(parents=True)
        path.write_bytes(b"custom baseline")
        bound = {"codex": {"PROVIDER_ROOT": ".codex", "RUNTIME_ROOT": ".codex/agents", "COMMAND_ROOT": ".codex/agents"}}
        source = {"kind": "local", "tag": None, "commit": "b" * 40, "snapshot_version": "0.1.51-SNAPSHOT", "manifest_sha256": d.digest(self.path.read_bytes())}
        resolution = {".mt-agent-devkit/rules/Rule.md": {"before_sha256": d.digest(b"custom baseline"), "after_sha256": d.digest(b"shared authority\n"), "reason": "reviewed custom replacement"}}
        plan = d.plan(self.target, self.path, source, "github", "repo", bound, resolutions=resolution)
        d.apply(self.target, plan)
        self.assertEqual(d.verify(self.target)["source"]["kind"], "local")

    def test_add_provider_preserves_first_provider_files(self):
        d.apply(self.target, self.plan(provider="claude"))
        wrapper = self.target / ".claude/harness/Wrapper.md"
        before = wrapper.read_bytes()
        d.apply(self.target, self.plan(all_providers=True))
        self.assertEqual(wrapper.read_bytes(), before)
        self.assertEqual(len(d.verify(self.target)["providers"]), 3)

    def test_receipt_tamper_after_failure_blocks_rollback(self):
        with self.assertRaises(OSError): d.apply(self.target, self.plan(), "receipt")
        (self.target / d.RECEIPT).write_bytes(b"user receipt edit")
        lock = d.load(self.target / d.LOCK)
        with self.assertRaisesRegex(d.Conflict, "receipt edit"):
            d.recover(self.target, lock["transaction_id"], rollback=True)

    def retirement_plan(self, path=".codex/agents/rules/Old.md", ownership="managed"):
        destination = self.target / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(b"legacy managed rule")
        item = copy.deepcopy(self.manifest["files"][0])
        item.update(id="old", sources=[], destination=path, ownership=ownership, phase="retirement")
        self.manifest["files"].append(item)
        self.manifest["legacy_support"]["retirements"] = [{"logical_id": "old", "path": path, "after_verified_ids": ["rule"]}]
        self.flush()
        bound = {"codex": {"PROVIDER_ROOT": ".codex", "RUNTIME_ROOT": ".codex/agents", "COMMAND_ROOT": ".codex/agents"}}
        source = {"kind": "release", "tag": "v0.1.51", "commit": "a" * 40, "snapshot_version": None, "manifest_sha256": d.digest(self.path.read_bytes())}
        resolutions = {path: {"before_sha256": d.digest(b"legacy managed rule"), "after_sha256": None, "reason": "reviewed exact obsolete managed file"}}
        return d.plan(self.target, self.path, source, "github", "repo", bound, resolutions=resolutions)

    def test_surviving_reference_to_retired_path_blocks_serialized_apply(self):
        value = self.retirement_plan()
        op = next(op for op in value["operations"] if op["operation_id"] == "rule")
        content = b"Read .codex/agents/rules/Old.md before work\n"
        op["content_hex"], op["after_sha256"] = content.hex(), d.digest(content)
        value.pop("plan_id")
        value["plan_id"] = d.digest(d.canonical(value))
        with self.assertRaisesRegex(d.Conflict, "references retired"):
            d.apply(self.target, value)
        self.assertFalse((self.target/d.LOCK).exists())

    def test_final_stamp_waits_for_content_verification_and_rolls_back(self):
        item = copy.deepcopy(self.manifest["files"][1])
        item.update(id="stamp", destination="{{RUNTIME_ROOT}}/devkit_version.txt", phase="compatibility", ownership="provider_config")
        self.manifest["files"].append(item); self.flush()
        value = self.plan()
        with self.assertRaises(OSError): d.apply(self.target, value, "before_compatibility")
        self.assertTrue((self.target/".mt-agent-devkit/rules/Rule.md").is_file())
        self.assertFalse((self.target/".codex/agents/devkit_version.txt").exists())
        self.assertFalse((self.target/d.RECEIPT).exists())
        lock = d.load(self.target/d.LOCK)
        d.recover(self.target, lock["transaction_id"], rollback=True)
        self.assertFalse((self.target/".mt-agent-devkit/rules/Rule.md").exists())

    def test_retirement_verifies_survivor_and_rollback_restores_legacy(self):
        plan = self.retirement_plan()
        with self.assertRaises(OSError): d.apply(self.target, plan, "verified")
        self.assertFalse((self.target / ".codex/agents/rules/Old.md").exists())
        self.assertTrue((self.target / ".mt-agent-devkit/rules/Rule.md").exists())
        lock = d.load(self.target / d.LOCK)
        d.recover(self.target, lock["transaction_id"], rollback=True)
        self.assertEqual((self.target / ".codex/agents/rules/Old.md").read_bytes(), b"legacy managed rule")

    def test_reviewed_retirement_cannot_override_protected_ownership(self):
        for ownership in ("project_owned", "project_adapted", "runtime_seed", "provider_config"):
            with self.subTest(ownership=ownership):
                self.setUp()
                with self.assertRaisesRegex(d.Conflict, "forbidden"):
                    self.retirement_plan(ownership=ownership)

    def test_runtime_retirement_rejected_in_manifest_and_serialized_plan(self):
        with self.assertRaisesRegex(d.Conflict, "forbidden"):
            self.retirement_plan(path=".codex/agents/memory/Custom_Memory.md")
        self.setUp()
        value = self.retirement_plan()
        operation = next(op for op in value["operations"] if op["action"] == "retire")
        operation["path"] = ".codex/agents/docs/custom.md"
        identity = dict(value)
        identity.pop("plan_id")
        value["plan_id"] = d.digest(d.canonical(identity))
        with self.assertRaisesRegex(d.Conflict, "runtime retirement"):
            d.apply(self.target, value)
        self.assertFalse((self.target / d.LOCK).exists())



class SkillInstallTests(unittest.TestCase):
    """ST-000310/ST-000329/ST-000332: a fresh install for each provider receives the common, Developer, Technical Lead and QA skills."""
    PHASE2 = ROOT / ".mt-agent-devkit/distribution/phase2"

    def test_fresh_install_per_provider_receives_common_and_developer_skills(self):
        spec = importlib.util.spec_from_file_location("phase2_builder", self.PHASE2 / "build_bundle.py")
        builder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(builder)
        skills = builder.COMMON_SKILLS + builder.DEV_SKILLS + builder.TL_SKILLS + builder.QA_SKILLS
        self.assertNotIn("change-metadata", skills)
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            builder.build(ROOT, base / "bundle")
            manifest = base / "bundle/deployment.json"
            source = {"kind": "local", "tag": None, "commit": "a" * 40, "snapshot_version": "0.1.55-SNAPSHOT", "manifest_sha256": d.digest(manifest.read_bytes())}
            for provider in sorted(d.PROVIDERS):
                with self.subTest(provider=provider):
                    target = base / provider
                    target.mkdir()
                    bound = {"PROVIDER_ROOT": "." + provider, "RUNTIME_ROOT": "." + provider + "/agents", "COMMAND_ROOT": "." + provider + "/agents"}
                    entrypoint = "CLAUDE.md" if provider == "claude" else "AGENTS.md"
                    adaptations = {entrypoint: "# Fixture\n", ".mt-agent-devkit/context/Project_Priming.md": "# Fixture\n",
                                   ".mt-agent-devkit/context/Document_Index.md": "# Docs\n", ".gitignore": "# Ignore\n"}
                    d.apply(target, d.plan(target, manifest, source, "github", "repo", {provider: bound}, adaptations))
                    d.verify(target)
                    for name in skills:
                        canonical = ".mt-agent-devkit/skills/" + name + "/SKILL.md"
                        template = (self.PHASE2 / "templates/skills" / name / "SKILL_template.md").read_text(encoding="utf-8")
                        self.assertEqual((target / canonical).read_text(encoding="utf-8").rstrip("\n"), template.rstrip("\n"), name)
                        wrapper = (target / ("." + provider + "/skills/" + name + "/SKILL.md")).read_text(encoding="utf-8")
                        self.assertIn("name: " + name + "\n", wrapper)
                        self.assertIn(canonical, wrapper)
                        for other in set(d.PROVIDERS) - {provider}:
                            self.assertFalse((target / ("." + other + "/skills/" + name)).exists(), other + "/" + name)
                    self.assertFalse((target / ".mt-agent-devkit/skills/change-metadata").exists())
                    # ST-000311: the old Developer rules no longer install.
                    for name in ("Developer_Rules_Bootstrap.md", "Developer_Rules_Read_On_Demand.md", "Story_Standard_Dev.md", "Clean_Code_Rules.md"):
                        self.assertFalse((target / ".mt-agent-devkit/rules" / name).exists(), name)
                    instructions = (target / ".mt-agent-devkit/instructions/developer_instructions.md").read_text(encoding="utf-8")
                    self.assertIn("## Load Map", instructions)
                    self.assertNotIn("Developer_Rules_", instructions)
                    # ST-000329: the Technical Lead instructions load the skills, not the TL rules files.
                    tl = (target / ".mt-agent-devkit/instructions/technical_lead_instructions.md").read_text(encoding="utf-8")
                    self.assertIn("## Load Map", tl)
                    self.assertNotIn("Technical_Lead_Rules_", tl)
                    self.assertNotIn("Story_Standard_TL", tl)
                    # ST-000332: the QA instructions load the skills, not the QA rules files.
                    qa = (target / ".mt-agent-devkit/instructions/qa_instructions.md").read_text(encoding="utf-8")
                    self.assertIn("## Load Map", qa)
                    self.assertNotIn("QA_Rules_", qa)
                    self.assertNotIn("Story_Standard_QA", qa)

    def test_sync_over_an_install_without_tl_and_qa_skills_delivers_them(self):
        spec = importlib.util.spec_from_file_location("phase2_builder_sync", self.PHASE2 / "build_bundle.py")
        builder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(builder)
        added = builder.TL_SKILLS + builder.QA_SKILLS
        tl_destinations = {".mt-agent-devkit/skills/" + n + "/SKILL.md" for n in added}
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            builder.build(ROOT, base / "bundle")
            full = json.loads((base / "bundle/deployment.json").read_text(encoding="utf-8"))
            old = json.loads(json.dumps(full))
            old["files"] = [f for f in old["files"] if not any(f["destination"].endswith("/skills/" + n + "/SKILL.md") for n in added)]
            (base / "old").mkdir()
            shutil.copytree(base / "bundle/assets", base / "old/assets")
            (base / "old/deployment.json").write_text(json.dumps(old, indent=2), encoding="utf-8")
            digest = lambda path: d.digest(path.read_bytes())
            bound = {"PROVIDER_ROOT": ".claude", "RUNTIME_ROOT": ".claude/agents", "COMMAND_ROOT": ".claude/agents"}
            adaptations = {"CLAUDE.md": "# Fixture\n", ".mt-agent-devkit/context/Project_Priming.md": "# Fixture\n",
                           ".mt-agent-devkit/context/Document_Index.md": "# Docs\n", ".gitignore": "# Ignore\n"}
            target = base / "target"
            target.mkdir()
            first = {"kind": "local", "tag": None, "commit": "a" * 40, "snapshot_version": "0.1.57-SNAPSHOT", "manifest_sha256": digest(base / "old/deployment.json")}
            d.apply(target, d.plan(target, base / "old/deployment.json", first, "github", "repo", {"claude": bound}, adaptations))
            self.assertFalse(any((target / path).exists() for path in tl_destinations))
            second = {"kind": "local", "tag": None, "commit": "b" * 40, "snapshot_version": "0.1.58-SNAPSHOT", "manifest_sha256": digest(base / "bundle/deployment.json")}
            d.apply(target, d.plan(target, base / "bundle/deployment.json", second, "github", "repo", {"claude": bound}, adaptations))
            d.verify(target)
            for name in added:
                self.assertTrue((target / ".mt-agent-devkit/skills" / name / "SKILL.md").is_file(), name)
                self.assertTrue((target / ".claude/skills" / name / "SKILL.md").is_file(), name)


class AgentToolsTests(unittest.TestCase):
    """ST-000393: role tool limits in the Claude wrappers and the project's agent_tools override."""
    PHASE2 = ROOT / ".mt-agent-devkit/distribution/phase2"
    DEVELOPER = ".claude/agents/developer.md"
    QA = ".claude/agents/qa.md"

    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location("phase2_builder_tools", cls.PHASE2 / "build_bundle.py")
        cls.builder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.builder)
        scratch = tempfile.TemporaryDirectory()
        cls.addClassCleanup(scratch.cleanup)
        cls.bundle = Path(scratch.name)
        cls.builder.build(ROOT, cls.bundle)

    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.base = Path(scratch.name)
        self.target = self.base / "target"
        self.target.mkdir()
        self.manifest = self.bundle / "deployment.json"

    def plan(self, provider="claude"):
        source = {"kind": "local", "tag": None, "commit": "a" * 40, "snapshot_version": "0.1.61-SNAPSHOT", "manifest_sha256": d.digest(self.manifest.read_bytes())}
        bound = {"PROVIDER_ROOT": "." + provider, "RUNTIME_ROOT": "." + provider + "/agents", "COMMAND_ROOT": "." + provider + "/agents"}
        entrypoint = "CLAUDE.md" if provider == "claude" else "AGENTS.md"
        adaptations = {entrypoint: "# Fixture\n", ".mt-agent-devkit/context/Project_Priming.md": "# Fixture\n",
                       ".mt-agent-devkit/context/Document_Index.md": "# Docs\n", ".gitignore": "# Ignore\n"}
        self.errors = io.StringIO()
        with contextlib.redirect_stderr(self.errors):
            return d.plan(self.target, self.manifest, source, "github", "repo", {provider: bound}, adaptations)

    def install(self):
        d.apply(self.target, self.plan())
        d.verify(self.target)

    def settings(self, value):
        path = self.target / d.SETTINGS
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value if isinstance(value, str) else json.dumps(value), encoding="utf-8")

    def wrapper(self, path):
        return (self.target / path).read_text(encoding="utf-8")

    def receipt(self, path):
        return next(f for f in d.load(self.target / d.RECEIPT)["managed_files"] if f["path"] == path)

    def next_release(self, path):
        """A later release whose wrapper body differs, as a bundle beside the built one."""
        folder = self.base / "next"
        shutil.copytree(self.bundle, folder)
        manifest = d.load(folder / "deployment.json")
        [item] = [f for f in manifest["files"] if f["destination"] == path]
        [asset] = [a for a in manifest["assets"] if a["id"] == item["sources"][0]]
        content = (folder / asset["path"]).read_bytes() + b"Changed upstream.\n"
        (folder / asset["path"]).write_bytes(content)
        asset.update(sha256=d.digest(content), bytes=len(content))
        (folder / "deployment.json").write_text(json.dumps(manifest), encoding="utf-8")
        self.manifest = folder / "deployment.json"

    def test_shipped_wrappers_declare_their_limit_as_plain_copies(self):
        # An installed older engine must still plan them: a new renderer name would stop it.
        manifest = d.load(self.manifest)
        wrappers = {f["destination"]: f for f in manifest["files"] if f["destination"] in d.CLAUDE_WRAPPERS}
        self.assertEqual(set(wrappers), set(d.CLAUDE_WRAPPERS))
        self.assertEqual({f["renderer"] for f in wrappers.values()}, {"copy"})
        self.install()
        for path in d.CLAUDE_WRAPPERS:
            slug = Path(path).stem
            self.assertIn("\ndisallowedTools: " + self.builder.ROLE_DISALLOWED_TOOLS[slug] + "\n---\n", self.wrapper(path))
            self.assertFalse(self.receipt(path)["adapted"], path)
        self.assertNotIn("Skill", " ".join(self.builder.ROLE_DISALLOWED_TOOLS.values()))
        self.assertNotIn("mcp__", " ".join(self.builder.ROLE_DISALLOWED_TOOLS.values()))

    def test_sync_auditor_is_a_limited_definition_and_not_a_role(self):
        self.settings({"agent_tools": {"QA": {"disallowedTools": []}}})
        self.install()
        path = ".claude/agents/sync-auditor.md"
        self.assertIn("\ntools: Read, Grep, Glob, Bash\nmodel: sonnet\n---\n", self.wrapper(path))
        self.assertNotIn("instructions", self.wrapper(path))
        self.assertNotIn(path, d.CLAUDE_WRAPPERS)

    def test_override_renders_survives_repeat_and_newer_release_and_can_be_removed(self):
        self.install()
        stock = self.wrapper(self.QA)
        developer = self.wrapper(self.DEVELOPER)
        self.settings({"agent_tools": {"QA": {"disallowedTools": ["Artifact", "mcp__github", "mcp__*"]}}})
        self.install()
        self.assertIn(d.TOOL_OVERRIDE_MARKER + "\ndisallowedTools: Artifact, mcp__github, mcp__*\n---\n", self.wrapper(self.QA))
        self.assertEqual(self.wrapper(self.QA).count("disallowedTools:"), 1)
        self.assertEqual(self.wrapper(self.DEVELOPER), developer)
        self.assertTrue(self.receipt(self.QA)["adapted"])
        self.assertTrue(d.apply(self.target, self.plan())["no_op"])
        self.next_release(self.QA)
        self.install()
        self.assertTrue(self.wrapper(self.QA).endswith("Changed upstream.\n"))
        self.assertIn("mcp__github", self.wrapper(self.QA))
        self.settings({})
        self.install()
        self.assertEqual(self.wrapper(self.QA), stock + "Changed upstream.\n")
        self.assertFalse(self.receipt(self.QA)["adapted"])

    def test_empty_list_lets_the_role_inherit_everything(self):
        self.settings({"agent_tools": {"Developer": {"disallowedTools": []}}})
        self.install()
        self.assertNotIn("\ndisallowedTools:", self.wrapper(self.DEVELOPER))
        self.assertIn(d.TOOL_OVERRIDE_MARKER, self.wrapper(self.DEVELOPER))

    def test_invalid_settings_keep_the_shipped_limit_and_are_reported(self):
        self.install()
        stock = self.wrapper(self.QA)
        for value in ("not json", {"agent_tools": []}, {"agent_tools": {"qa": {"disallowedTools": []}}},
                      {"agent_tools": {"QA": ["Artifact"]}}, {"agent_tools": {"QA": {}}},
                      {"agent_tools": {"QA": {"disallowedTools": "Artifact"}}},
                      {"agent_tools": {"QA": {"disallowedTools": ["Bash(git push *)"]}}},
                      {"agent_tools": {"QA": {"disallowedTools": ["Artifact\nmodel: opus"]}}},
                      {"agent_tools": {"QA": {"disallowedTools": [1]}}}):
            with self.subTest(value=value):
                self.settings(value)
                self.install()
                self.assertEqual(self.wrapper(self.QA), stock)
                self.assertTrue(self.errors.getvalue().startswith("project_settings: "))

    def test_unknown_field_is_reported_and_the_list_still_applies(self):
        self.settings({"agent_tools": {"QA": {"disallowedTools": ["Artifact", "Artifact"], "tools": ["Read"]}}})
        self.install()
        self.assertIn("\ndisallowedTools: Artifact\n", self.wrapper(self.QA))
        self.assertIn('unknown field "tools"', self.errors.getvalue())

    def test_hand_edited_wrapper_is_never_overwritten(self):
        self.install()
        for override in (None, ["NotebookEdit"]):
            with self.subTest(override=override):
                if override:
                    (self.target / self.QA).write_bytes(original)
                    self.settings({"agent_tools": {"QA": {"disallowedTools": override}}})
                    self.install()
                original = (self.target / self.QA).read_bytes()
                (self.target / self.QA).write_bytes(original + b"Project note.\n")
                with self.assertRaisesRegex(d.Conflict, "baseline"):
                    self.plan()

    def test_other_providers_ignore_the_setting(self):
        self.settings({"agent_tools": []})
        d.apply(self.target, self.plan("codex"))
        self.assertEqual(self.errors.getvalue(), "")
        self.assertFalse((self.target / ".claude").exists())


if __name__ == "__main__": unittest.main()
