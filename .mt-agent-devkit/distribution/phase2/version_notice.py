"""Session start: best-effort release notice and a missing commit-msg hook.

The notice reads the verified shared receipt and never migrates.
"""
import json
from pathlib import Path
import re
import subprocess
import sys


def notice(root):
    root = Path(root)
    try:
        receipt = json.loads((root / ".mt-agent-devkit/install-receipt.json").read_text(encoding="utf-8"))
        if receipt["source"]["kind"] != "release":
            return {}
        current = receipt["source"]["tag"]
        sources = []
        for name in ("CLAUDE.md", "AGENTS.md"):
            if (root / name).exists():
                sources.extend(re.findall(r"\*\*Devkit source:\*\*\s+(https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)", (root / name).read_text(encoding="utf-8")))
        if not sources:
            return {}
        result = subprocess.run(["git", "ls-remote", "--tags", "--refs", sources[0].rstrip("/") + ".git"], capture_output=True, text=True, timeout=10, check=True)
        tags = re.findall(r"refs/tags/(v\d+\.\d+\.\d+)\b", result.stdout)
        latest = max(tags, key=lambda tag: tuple(map(int, tag[1:].split("."))))
        return {"systemMessage": "Devkit update available: " + current + " -> " + latest + ". Run sync devkit."} if latest != current else {}
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        return {}


def commit_hook_notice(root):
    """Install a missing commit-msg hook; returns what to report, or None."""
    try:
        # The engine sits beside this script; leave no bytecode in the project.
        sys.dont_write_bytecode = True
        import deployment
        return deployment.commit_hook_message(deployment.install_commit_hook(root))
    except Exception:  # best effort: session start must never fail
        return None


def session_start(root):
    messages = [commit_hook_notice(root), notice(root).get("systemMessage")]
    text = "\n".join(message for message in messages if message)
    return {"systemMessage": text} if text else {}


if __name__ == "__main__":
    print(json.dumps(session_start(Path.cwd())))
