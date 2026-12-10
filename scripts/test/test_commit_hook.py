"""The git commit-msg hook: message rules, installation, launcher and session start.

Every case runs in a disposable repository with its own git configuration.
"""
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
PHASE2 = ROOT / ".mt-agent-devkit/distribution/phase2"
SCRIPT = ".mt-agent-devkit/scripts/check_gh_posts.py"
INTERNAL, TARGET = ".mt-agent-devkit", ".mt-agent-devkit/distribution/phase2/templates"

# Every commit header an instruction or script prescribes:
# (file, pattern capturing the header, mode, branch, adds the `Story:` footer).
MERGE = r'git merge [^\n]*-m "([^"]+)"'
SCAFFOLD = r'git commit -m "([^"]+)"'
PRESCRIBED = (
    (INTERNAL + "/workflows/commands/Audit_Agent_Files_Workflow.md", r"on the dedicated branch, message: `([^`]+)`",
     "github", "audit/apply-20260101000000", False),
    (INTERNAL + "/skills/qa-validate/SKILL.md", r"with `(test\([^`]+)`", "github", "ST-000001/x", True),
    (TARGET + "/skills/qa-validate/SKILL_template.md", r"with `(test\([^`]+)`", "github", "ST-000001/x", True),
    (INTERNAL + "/skills/po-plan-docs/SKILL.md", r"Commit message: `([^`]+)`", "github", "ST-000001/x", False),
    (TARGET + "/skills/po-plan-docs/SKILL_template.md", r"Commit message: `([^`]+)`", "strict", "story/ST-000001-x", False),
    (TARGET + "/skills/po-plan-docs/SKILL_template.md", r"\(e\.g\. `(Agent: [^`]+)`", "github", "main", False),
    (TARGET + "/shared/workflows/Refine_Prototype_Workflow_Shared_template.md", r"Commit message: `([^`]+)`",
     "github", "ST-000001/x", False),
    (TARGET + "/shared/workflows/Shared_Pipeline_Stages_Shared_template.md", MERGE, "strict", "story/ST-000001-x", False),
    (TARGET + "/rules/Strict_Mode_Story_Guide_template.md", MERGE, "strict", "story/ST-000001-x", False),
    (TARGET + "/rules/Strict_Mode_Story_Guide_template.md", r"With External ID:\*\* `([^`]+)`",
     "strict", "story/PROJ-123-add-login-endpoint", False),
    (TARGET + "/rules/Strict_Mode_Story_Guide_template.md", r"Without External ID:\*\* `([^`]+)`",
     "strict", "story/ST-000001-add-login-endpoint", False),
    (".claude/agents/workflows/Build_Software_Workflow.md", SCAFFOLD, "github", "main", False),
    (".antigravity/agents/workflows/Build_Software_Workflow.md", SCAFFOLD, "github", "main", False),
    (".github/workflows/release.yml", SCAFFOLD, "github", "main", False),
)
PLACEHOLDERS = {"<scope>": "hooks", "ST-XXXXXX": "ST-000001", "<N>": "2", "${VERSION}": "1.2.3"}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


deployment = load("commit_hook_deployment", PHASE2 / "deployment.py")


class RepositoryCase(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name).resolve()
        environment = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        environment.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
                           GIT_AUTHOR_NAME="Fixture", GIT_AUTHOR_EMAIL="fixture@example.invalid",
                           GIT_COMMITTER_NAME="Fixture", GIT_COMMITTER_EMAIL="fixture@example.invalid")
        patcher = patch.dict(os.environ, environment, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.repo = self.base / "repo"
        self.repo.mkdir()
        self.git("init", "-q", "-b", "main")
        self.hook = self.repo / ".git/hooks/commit-msg"

    def git(self, *arguments, cwd=None, check=True, environment=None):
        result = subprocess.run(["git", *arguments], cwd=cwd or self.repo, capture_output=True, text=True,
                                env={**os.environ, **(environment or {})})
        if check and result.returncode:
            raise AssertionError(result.stdout + result.stderr)
        return result

    def add_script(self, mode=None):
        script = self.repo / SCRIPT
        script.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / SCRIPT, script)
        if mode:
            (self.repo / ".mt-agent-devkit/install-receipt.json").write_text(json.dumps({"mode": mode}))
        return script

    def install(self, mode=None):
        self.add_script(mode)
        return deployment.install_commit_hook(self.repo)

    def commit(self, *messages, cwd=None, environment=None, options=()):
        arguments = ["commit", "-q", "--allow-empty", *options]
        for message in messages:
            arguments += ["-m", message]
        return self.git(*arguments, cwd=cwd, check=False, environment=environment)

    def assertCommits(self, *messages, **keywords):
        result = self.commit(*messages, **keywords)
        self.assertEqual(0, result.returncode, (messages, result.stderr))
        return result.stderr

    def assertBlocked(self, *messages, fragment="", **keywords):
        result = self.commit(*messages, **keywords)
        self.assertNotEqual(0, result.returncode, messages)
        self.assertIn("Commit blocked", result.stderr)
        self.assertIn(fragment, result.stderr)

    def branch(self, name):
        self.git("switch", "-q", "-C", name)


class GithubRules(RepositoryCase):
    def setUp(self):
        super().setUp()
        self.install("github")

    def test_standard_types_pass_with_and_without_scope(self):
        for kind in ("feat", "fix", "docs", "style", "refactor", "perf", "test", "build", "ci", "chore", "revert"):
            self.assertCommits(kind + ": change it")
            self.assertCommits(kind + "(hooks): change it")
        self.assertCommits("feat(api)!: drop it")

    def test_other_headers_are_blocked(self):
        for header in ("update the readme", "content: add page", "Feat: add page", "feat:add page",
                       "feat(): add page", "feat : add page", "[ST-000378][DEVKIT]: add tests",
                       "ST-000378: add tests", "#12 fix the page"):
            with self.subTest(header=header):
                self.assertBlocked(header, fragment="header must be")

    def test_a_story_branch_requires_its_own_footer(self):
        self.branch("ST-000378/commit-hook")
        self.assertBlocked("feat: add hook", fragment="Story: ST-000378")
        self.assertBlocked("feat: add hook", "Story: ST-000001", fragment="Story: ST-000378")
        self.assertBlocked("feat: add hook for Story: ST-000378", fragment="Story: ST-000378")
        self.assertCommits("feat: add hook", "Story: ST-000378")
        self.assertCommits("feat: add hook", "Why.", "Story: ST-000378\n[skip ci]")

    def test_no_footer_off_a_story_branch_or_on_a_detached_head(self):
        self.assertCommits("feat: on main")
        self.branch("ST-000378/commit-hook")
        self.assertCommits("feat: first", "Story: ST-000378")
        self.git("switch", "-q", "--detach")
        self.assertCommits("feat: detached")
        self.assertBlocked("detached change", fragment="header must be")

    def test_a_long_header_only_warns(self):
        warning = self.assertCommits("feat: " + "x" * 60)
        self.assertIn("header is 66 characters", warning)
        self.assertNotIn("warning", self.assertCommits("feat: " + "x" * 44))

    def test_git_generated_and_bookkeeping_headers_are_exempt(self):
        self.branch("ST-000378/commit-hook")
        for header in ("Merge branch 'main' into x", 'Revert "feat: add hook"', 'Reapply "feat: add hook"',
                       "fixup! feat: add hook", "squash! feat: add hook", "amend! feat: add hook",
                       "Agent: update roadmap", "prototype adaptation: move the button"):
            with self.subTest(header=header):
                self.assertCommits(header)

    def test_real_merge_revert_and_fixup_commits_pass(self):
        (self.repo / "a.txt").write_text("a\n")
        self.git("add", "a.txt")
        self.assertCommits("feat: add a")
        self.git("revert", "--no-edit", "HEAD")
        self.git("revert", "--no-edit", "HEAD")
        self.git("commit", "-q", "--allow-empty", "--fixup", "HEAD")
        self.git("switch", "-q", "-c", "side")
        self.assertCommits("feat: side")
        self.git("switch", "-q", "main")
        self.assertCommits("feat: main")
        self.git("merge", "-q", "--no-ff", "--no-edit", "side")

    def test_editor_comments_and_the_verbose_diff_are_not_judged(self):
        editor = self.base / "editor.py"
        editor.write_text("import sys\npath = sys.argv[1]\nold = open(path).read()\n"
                          "open(path, 'w').write('\\n# a note\\nfeat: from editor\\n' + old)\n")
        self.branch("ST-000378/commit-hook")
        command = '"%s" "%s"' % (sys.executable, editor)
        result = self.git("commit", "--allow-empty", "-v", check=False, environment={"GIT_EDITOR": command})
        self.assertIn("missing the `Story: ST-000378` footer", result.stderr)
        self.assertNotIn("header must be", result.stderr)

    def test_a_message_file_is_judged(self):
        message = self.base / "message.txt"
        message.write_bytes(b"\xef\xbb\xbffeat: from a file\r\n")
        self.git("commit", "-q", "--allow-empty", "-F", str(message))


class StrictRules(RepositoryCase):
    def setUp(self):
        super().setUp()
        self.install("strict")

    def test_only_story_branches_are_checked(self):
        for name in ("main", "sprint-1-dev", "ST-000001/slug", "feature/story/x"):
            with self.subTest(branch=name):
                self.branch(name)
                self.assertCommits("anything at all")

    def test_story_id_branch(self):
        self.branch("story/ST-000001-add-login")
        self.assertCommits("ST-000001: add login endpoint")
        for header in ("feat: add login", "add login", "ST-000001 add login", "ST-1: add login", "ST-000001:"):
            with self.subTest(header=header):
                self.assertBlocked(header, fragment="header must be")
        for header in ("ST-000002: add login", "PROJ-123 [ST-000001]: add login"):
            with self.subTest(header=header):
                self.assertBlocked(header, fragment="does not match branch")

    def test_external_id_branch(self):
        self.branch("story/PROJ-123-add-login")
        self.assertCommits("PROJ-123 [ST-000001]: add login endpoint")
        for header in ("PROJ-12 [ST-000001]: x", "PROJ [ST-000001]: x", "OTHER-1 [ST-000001]: x", "ST-000001: x"):
            with self.subTest(header=header):
                self.assertBlocked(header, fragment="does not match branch")
        self.assertBlocked("PROJ-123: add login", fragment="header must be")

    def test_a_long_message_only_warns(self):
        self.branch("story/ST-000001-slug")
        self.assertNotIn("warning", self.assertCommits("ST-000001: " + "x" * 60))
        self.assertIn("message is 61 characters", self.assertCommits("ST-000001: " + "x" * 61))

    def test_the_exempt_headers_pass(self):
        self.branch("story/ST-000001-slug")
        for header in ("Merge ST-000001: title", 'Revert "x"', "fixup! x", "squash! x", "Agent: x",
                       "prototype adaptation: x"):
            with self.subTest(header=header):
                self.assertCommits(header)


class Installation(RepositoryCase):
    def test_installs_an_executable_marked_hook_without_touching_configuration(self):
        config = (self.repo / ".git/config").read_bytes()
        result = self.install()
        self.assertEqual("installed", result["status"])
        lines = self.hook.read_bytes().split(b"\n")
        self.assertEqual([b"#!/bin/sh", deployment.COMMIT_HOOK_MARKER.encode()], lines[:2])
        if os.name != "nt":
            self.assertEqual(0o755, self.hook.stat().st_mode & 0o777)
        self.assertEqual(config, (self.repo / ".git/config").read_bytes())
        self.assertIn("installed", deployment.commit_hook_message(result))
        again = deployment.install_commit_hook(self.repo)
        self.assertEqual("current", again["status"])
        self.assertIsNone(deployment.commit_hook_message(again))

    def test_only_a_marked_hook_is_updated(self):
        self.add_script()
        self.hook.parent.mkdir(exist_ok=True)
        self.hook.write_text("#!/bin/sh\n" + deployment.COMMIT_HOOK_MARKER + "\nexit 1\n")
        self.assertEqual("updated", deployment.install_commit_hook(self.repo)["status"])
        self.assertEqual(deployment.COMMIT_HOOK.encode(), self.hook.read_bytes())

    def test_an_existing_hook_is_left_silently(self):
        self.add_script()
        self.hook.parent.mkdir(exist_ok=True)
        for own in (b"#!/bin/sh\nexit 0\n", b"#!/bin/sh\necho '" + deployment.COMMIT_HOOK_MARKER.encode() + b"'\n"):
            self.hook.write_bytes(own)
            result = deployment.install_commit_hook(self.repo)
            self.assertEqual("managed_by_project", result["status"])
            self.assertIsNone(deployment.commit_hook_message(result))
            self.assertEqual(own, self.hook.read_bytes())

    @unittest.skipIf(os.name == "nt", "symlinks need privileges on Windows")
    def test_a_linked_hook_is_never_replaced_even_when_dangling(self):
        self.add_script()
        self.hook.parent.mkdir(exist_ok=True)
        self.hook.symlink_to(self.base / "missing")
        self.assertEqual("managed_by_project", deployment.install_commit_hook(self.repo)["status"])
        self.assertTrue(self.hook.is_symlink())
        self.assertFalse((self.base / "missing").exists())

    def test_a_set_hooks_path_is_left_silently(self):
        for value in (".githooks", ""):
            self.git("config", "core.hooksPath", value)
            config = (self.repo / ".git/config").read_bytes()
            result = self.install()
            self.assertEqual("managed_by_project", result["status"])
            self.assertIn("core.hooksPath is set", result["detail"])
            self.assertIsNone(deployment.commit_hook_message(result))
            self.assertEqual(config, (self.repo / ".git/config").read_bytes())
            self.assertFalse(self.hook.exists())
            self.assertFalse((self.repo / ".githooks").exists())

    def test_a_failure_is_still_reported(self):
        self.add_script()
        real_git = deployment.target_git

        def failing(command, code):
            def run(target, *arguments):
                if command in arguments:
                    return subprocess.CompletedProcess(arguments, code, "", "")
                return real_git(target, *arguments)
            return patch.object(deployment, "target_git", run)

        for fault, reason in ((failing("config", 3), "git configuration cannot be read"),
                              (failing("--git-path", 128), "hooks folder cannot be found"),
                              (patch.object(deployment, "write", side_effect=OSError("disk full")),
                               "installation failed: disk full")):
            with self.subTest(reason=reason), fault:
                result = deployment.install_commit_hook(self.repo)
                self.assertEqual("skipped", result["status"])
                self.assertIn(reason, deployment.commit_hook_message(result))

    def test_nothing_is_installed_outside_a_repository_root(self):
        self.add_script()
        inner = self.repo / "inner"
        shutil.copytree(self.repo / ".mt-agent-devkit", inner / ".mt-agent-devkit")
        plain = self.base / "plain"
        shutil.copytree(self.repo / ".mt-agent-devkit", plain / ".mt-agent-devkit")
        for target in (inner, plain):
            self.assertEqual("not_a_repository", deployment.install_commit_hook(target)["status"])
        self.assertFalse(self.hook.exists())

    def test_without_the_script_there_is_nothing_to_install(self):
        self.assertEqual("unavailable", deployment.install_commit_hook(self.repo)["status"])
        self.assertFalse(self.hook.exists())

    def test_an_inherited_git_dir_does_not_redirect_the_install(self):
        other = self.base / "other"
        self.git("init", "-q", str(other), cwd=self.base)
        with patch.dict(os.environ, {"GIT_DIR": str(other / ".git")}):
            self.assertEqual("installed", self.install()["status"])
        self.assertTrue(self.hook.is_file())
        self.assertFalse((other / ".git/hooks/commit-msg").exists())

    def test_one_install_covers_linked_worktrees(self):
        self.assertCommits("start")
        self.install()
        linked = self.base / "linked"
        self.git("worktree", "add", "-q", "-b", "ST-000009/x", str(linked))
        # The script is untracked here, so the worktree has no copy of its own.
        self.assertFalse((linked / SCRIPT).exists())
        self.assertBlocked("feat: no footer", cwd=linked, fragment="Story: ST-000009")


class Launcher(RepositoryCase):
    def test_a_script_that_cannot_run_does_not_block(self):
        self.install()
        script = self.repo / SCRIPT
        self.assertBlocked("not conventional")
        for content in ("this is not python(", "raise SystemExit(1)\n", "import missing_module\n"):
            with self.subTest(content=content):
                script.write_text(content)
                self.assertCommits("not conventional")
        script.unlink()
        self.assertCommits("not conventional")

    def test_a_defect_inside_the_check_does_not_block(self):
        self.install()
        (self.repo / ".mt-agent-devkit/install-receipt.json").write_text("{not json")
        self.assertCommits("not conventional")

    @unittest.skipIf(os.name == "nt", "builds a POSIX PATH")
    def test_the_first_working_interpreter_is_used_and_none_means_pass(self):
        self.install()
        tools = self.base / "tools"
        tools.mkdir()
        (tools / "git").symlink_to(shutil.which("git"))
        stub = tools / "python3"
        stub.write_text("#!/bin/sh\nexit 9\n")
        stub.chmod(0o755)
        path = {"PATH": str(tools)}
        git = str(tools / "git")

        def commit():
            return subprocess.run([git, "commit", "-q", "--allow-empty", "-m", "not conventional"], cwd=self.repo,
                                  capture_output=True, text=True, env={**os.environ, **path})

        self.assertEqual(0, commit().returncode, "no working interpreter")
        for name in ("python", "py"):
            with self.subTest(interpreter=name):
                shim = tools / name
                # `py` takes the `-3` switch before the real arguments.
                drop = "shift\n" if name == "py" else ""
                shim.write_text('#!/bin/sh\n%sexec "%s" "$@"\n' % (drop, sys.executable))
                shim.chmod(0o755)
                self.assertIn("Commit blocked", commit().stderr)
                shim.unlink()


class PrescribedMessages(RepositoryCase):
    """An instruction must never prescribe a commit the hook blocks."""

    def test_every_prescribed_header_commits(self):
        self.install()
        self.assertCommits("chore: start")
        for path, pattern, mode, branch, footer in PRESCRIBED:
            headers = re.findall(pattern, (ROOT / path).read_text(encoding="utf-8"))
            self.assertTrue(headers, (path, pattern))
            self.add_script(mode)
            self.branch(branch)
            for header in headers:
                for placeholder, value in PLACEHOLDERS.items():
                    header = header.replace(placeholder, value)
                with self.subTest(path=path, header=header):
                    self.assertCommits(header, *(("Story: ST-000001",) if footer else ()))


class Deployed(RepositoryCase):
    """Install, sync and session start deliver the hook to a target."""

    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.bundle = Path(folder.name)
        load("commit_hook_builder", PHASE2 / "build_bundle.py").build(ROOT, cls.bundle)

    def apply(self, mode="github", provider="claude"):
        manifest = self.bundle / "deployment.json"
        source = {"kind": "local", "tag": None, "commit": "a" * 40, "snapshot_version": "0.1.60-SNAPSHOT",
                  "manifest_sha256": deployment.digest(manifest.read_bytes())}
        bound = {"PROVIDER_ROOT": "." + provider, "RUNTIME_ROOT": "." + provider + "/agents",
                 "COMMAND_ROOT": "." + provider + "/agents"}
        entrypoint = "CLAUDE.md" if provider == "claude" else "AGENTS.md"
        adaptations = {name: "# Fixture\n" for name in
                       (entrypoint, ".mt-agent-devkit/context/Project_Priming.md",
                        ".mt-agent-devkit/context/Document_Index.md", ".gitignore")}
        for name in list(adaptations):
            if (self.repo / name).exists():
                adaptations[name] = (self.repo / name).read_text(encoding="utf-8")
        plan = deployment.plan(self.repo, manifest, source, mode, "repo", {provider: bound}, adaptations)
        return deployment.apply(self.repo, plan)

    def session_start(self):
        result = subprocess.run([sys.executable, str(self.repo / ".mt-agent-devkit/scripts/version_notice.py")],
                                cwd=self.repo, capture_output=True, text=True, check=True)
        return json.loads(result.stdout)

    def test_install_adds_the_hook_in_each_mode_and_provider(self):
        for mode, provider, blocked, passes in (("github", "claude", "ST-000001: x", ("feat: x", "Story: ST-000001")),
                                                ("strict", "codex", "feat: x", ("ST-000001: x",))):
            with self.subTest(mode=mode):
                self.repo = self.base / mode
                self.repo.mkdir()
                self.git("init", "-q", "-b", "story/ST-000001-slug")
                result = self.apply(mode, provider)
                self.assertEqual("installed", result["commit_hook"]["status"])
                deployment.verify(self.repo)
                receipt = (self.repo / ".mt-agent-devkit/install-receipt.json").read_text()
                self.assertNotIn("commit-msg", receipt, "the hook stays outside the receipt")
                self.assertBlocked(blocked)
                self.assertCommits(*passes)

    def test_a_repeated_apply_restores_a_missing_hook_and_keeps_a_project_hook(self):
        self.apply()
        hook = self.repo / ".git/hooks/commit-msg"
        hook.unlink()
        repeated = self.apply()
        self.assertTrue(repeated["no_op"])
        self.assertEqual("installed", repeated["commit_hook"]["status"])
        hook.write_text("#!/bin/sh\nexit 0\n")
        self.assertEqual("managed_by_project", self.apply()["commit_hook"]["status"])
        self.assertEqual("#!/bin/sh\nexit 0\n", hook.read_text())

    def test_session_start_installs_a_missing_hook_and_says_so(self):
        self.apply()
        hook = self.repo / ".git/hooks/commit-msg"
        hook.unlink()
        self.assertIn("commit-msg hook installed", self.session_start()["systemMessage"])
        self.assertTrue(hook.is_file())
        self.assertEqual({}, self.session_start())
        self.assertEqual([], list((self.repo / ".mt-agent-devkit/scripts").glob("__pycache__")))
        hook.write_text("#!/bin/sh\nexit 0\n")
        self.assertEqual({}, self.session_start())
        self.assertEqual("#!/bin/sh\nexit 0\n", hook.read_text())
        hook.unlink()
        self.git("config", "core.hooksPath", ".githooks")
        self.assertEqual({}, self.session_start())
        self.assertFalse(hook.exists())

    def test_the_command_line_installs_the_hook(self):
        self.apply()
        (self.repo / ".git/hooks/commit-msg").unlink()
        script = self.repo / ".mt-agent-devkit/scripts/deployment.py"
        result = subprocess.run([sys.executable, "-B", str(script), "commit-hook", "--target", "."],
                                cwd=self.repo, capture_output=True, text=True, check=True)
        self.assertEqual("installed", json.loads(result.stdout)["status"])
        self.assertIn("commit-msg hook installed", result.stderr)
        self.git("config", "core.hooksPath", ".githooks")
        managed = subprocess.run(result.args, cwd=self.repo, capture_output=True, text=True, check=True)
        self.assertEqual("managed_by_project", json.loads(managed.stdout)["status"])
        self.assertEqual("", managed.stderr)

    def test_the_devkit_session_start_installs_the_hook_here(self):
        settings = json.loads((ROOT / ".claude/settings.json").read_text(encoding="utf-8"))
        command = settings["hooks"]["SessionStart"][0]["hooks"][0]["command"]
        for name in (SCRIPT, ".mt-agent-devkit/distribution/phase2/deployment.py",
                     ".mt-agent-devkit/distribution/phase2/version_notice.py"):
            (self.repo / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, self.repo / name)
        bash = shutil.which("bash")
        result = subprocess.run([bash, "-c", command], cwd=self.repo, capture_output=True, text=True, check=True,
                                env={**os.environ, "CLAUDE_PROJECT_DIR": str(self.repo)})
        self.assertIn("commit-msg hook installed", json.loads(result.stdout)["systemMessage"])
        self.assertBlocked("not conventional")


if __name__ == "__main__":
    unittest.main()
