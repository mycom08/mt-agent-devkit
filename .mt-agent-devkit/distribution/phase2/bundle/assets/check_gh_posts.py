#!/usr/bin/env python3
"""Shared hook for the `comment`, `pr-review` and `git-workflow` skill rules.

Two entry points:
- pre-tool hook on GitHub posts (hook JSON on stdin): check_gh_posts.py [claude|antigravity]
- git `commit-msg` hook: check_gh_posts.py commit-msg <message-file>
  Exits 65 to block the commit and 0 otherwise, including on any failure of its own.

The pre-tool hook always exits 0: only a JSON `deny` blocks a command. Anything that cannot be
parsed or read passes, because the hook enforces rules and is not a sandbox. The
one exception: on a story branch, a `gh pr create` body that cannot be read is denied.
Without an absolute working directory in the payload, a relative body file cannot
be placed, so its content is not judged. The branch is then read from the project
holding this script; a command run from another worktree or repository is judged by
that branch unless it moves there with an absolute `cd` or names `--head`.
Standard library only.
"""
import json
import os
import re
import subprocess
import sys

WORD_CAP = 200
POSTING_COMMANDS = {("issue", "comment"), ("pr", "comment"), ("pr", "review")}
SHELL_PREFIX_WORDS = {"if", "then", "elif", "else", "do", "while", "until", "!", "{", "time", "command", "env", "nohup"}
VALUE_FLAGS = {"-R", "--repo", "--hostname"}
PR_CREATE_COMMANDS = {("pr", "create"), ("pr", "new")}
# The `gh pr create` flags that take a value.
CREATE_SHORT_FLAGS = {"t": "--title", "b": "--body", "F": "--body-file", "H": "--head", "B": "--base",
                      "a": "--assignee", "l": "--label", "m": "--milestone", "p": "--project",
                      "r": "--reviewer", "T": "--template", "R": "--repo"}
CREATE_VALUE_FLAGS = set(CREATE_SHORT_FLAGS.values()) | {"--recover", "--hostname"}
STORY_ID = re.compile(r"ST-\d{6}(?!\d)")
ISSUE_LINK = re.compile(r"(?<![\w-])(?:closes|refs):?[ \t]+(?:[\w.-]+/[\w.-]+)?#\d+\b", re.I)
# Only this exit code blocks a commit: the launcher passes every other result, so a
# crash or an interpreter that cannot start never stops one.
COMMIT_BLOCKED = 65
COMMIT_TYPES = ("feat", "fix", "docs", "style", "refactor", "perf", "test", "build", "ci", "chore", "revert")
# Headers git writes itself, and the devkit's own bookkeeping commits.
EXEMPT_HEADERS = ("Merge ", 'Revert "', 'Reapply "', "fixup!", "squash!", "amend!", "Agent:",
                  "prototype adaptation:")
CONVENTIONAL_HEADER = re.compile(r"(?:%s)(?:\([^()]+\))?!?: \S" % "|".join(COMMIT_TYPES))
STRICT_HEADER = re.compile(r"(?:(?P<story>ST-\d{6})|(?P<external>[^\s\[\]:]+) \[ST-\d{6}\]): (?P<message>\S.*)")
HEADER_CAP = 50
STRICT_MESSAGE_CAP = 60
SCISSORS = " ------------------------ >8 ------------------------"
# `<root>/.mt-agent-devkit/scripts/<this file>`, in this repository and in every install.
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BODY_FIX = ("Write the body to a file with the file tool and pass `--body-file` with that literal path: "
            "no variables, `$(...)` or `cd`.")


class Unparseable(ValueError):
    pass


def git_output(*arguments):
    """The stripped output of a read-only git command, or None when there is none."""
    try:
        result = subprocess.run(["git", *arguments], capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout.strip() or None


def current_branch(directory="."):
    """None on a detached HEAD and wherever the branch cannot be read."""
    return git_output("-C", directory, "symbolic-ref", "--quiet", "--short", "HEAD")


# --- Shell reading -----------------------------------------------------------

class Word:
    def __init__(self, text, raw, dynamic, substituted=False):
        self.text = text          # value as far as it can be known
        self.raw = raw            # source spelling
        self.dynamic = dynamic    # part of the value is only known at run time
        # `text` keeps source that the shell replaces at run time (backticks, an expanding here-document).
        self.substituted = substituted

    @property
    def complete(self):
        return not (self.dynamic or self.substituted)

    def part(self, text, raw):
        """A value cut out of this word, as in `--body=value`."""
        return Word(text, raw, self.dynamic, self.substituted)


class Command:
    def __init__(self, piped_from):
        self.words = []
        self.heredoc = None
        self.heredoc_expands = False
        self.herestring = None
        self.redirects = []       # (operator, Word)
        self.piped_from = piped_from
        self.scope = ()           # the bash subshells it runs in, outermost first


class ShellReader:
    """Splits a bash or PowerShell command line into simple commands."""

    def __init__(self, source, powershell):
        self.source = source.replace("\r\n", "\n")
        self.powershell = powershell
        self.escape = "`" if powershell else "\\"
        self.commands = []
        self.variables = {}
        self.position = 0
        self.scope = []
        self.subshells = 0

    def _enter_subshell(self):
        # PowerShell parentheses keep a `Set-Location`; bash subshells drop a `cd`.
        if not self.powershell:
            self.subshells += 1
            self.scope.append(self.subshells)

    def _leave_subshell(self):
        if not self.powershell and self.scope:
            self.scope.pop()

    def read(self):
        self._read_commands(nested=False)
        return self.commands

    def _peek(self, text):
        return self.source.startswith(text, self.position)

    def _read_commands(self, nested):
        """Reads until the end, or until the `)` closing a substitution."""
        first = len(self.commands)
        current, pending_heredocs, redirect, depth = Command(None), [], None, 0

        def finish(piped=False):
            nonlocal current
            previous = None
            if current.words or current.redirects or current.heredoc is not None:
                self._remember_assignment(current)
                current.scope = tuple(self.scope)
                self.commands.append(current)
                previous = current
            current = Command(previous if piped else None)

        while self.position < len(self.source):
            char = self.source[self.position]
            if char in " \t\r":
                self.position += 1
            elif self._peek(self.escape + "\n"):
                self.position += 2
            elif char == "\n":
                self.position += 1
                self._read_heredoc_bodies(pending_heredocs)
                # A pipe may continue on the next line.
                if current.words or current.piped_from is None:
                    finish()
            elif self.powershell and self._peek("<#"):
                end = self.source.find("#>", self.position)
                self.position = len(self.source) if end < 0 else end + 2
            elif char == "#":
                end = self.source.find("\n", self.position)
                self.position = len(self.source) if end < 0 else end
            elif self._peek("<<<"):
                self.position += 3
                redirect = "<<<"
            elif self._peek("<<"):
                self.position += 2
                pending_heredocs.append(self._read_heredoc_start(current))
            elif char in "<>" or self._peek("&>"):
                operator = re.compile(r"&>>?|>>|>&|>\||[<>]").match(self.source, self.position).group(0)
                self.position += len(operator)
                if current.words and current.words[-1].raw.isdigit() and self.source[self.position - len(operator) - 1].isdigit():
                    current.words.pop()
                redirect = operator
            elif self._peek("||") or self._peek("&&"):
                self.position += 2
                finish()
            elif char == "|":
                self.position += 1
                finish(piped=True)
            elif char in ";&":
                self.position += 1
                finish()
            elif char == "(":
                self.position += 1
                depth += 1
                finish()
                self._enter_subshell()
            elif char == ")":
                self.position += 1
                if nested and depth == 0:
                    break
                depth -= 1
                finish()
                self._leave_subshell()
            else:
                word = self._read_word()
                if redirect == "<<<":
                    current.herestring = word
                elif redirect:
                    current.redirects.append((redirect, word))
                else:
                    current.words.append(word)
                redirect = None
        else:
            if nested or pending_heredocs:
                raise Unparseable("unterminated substitution or heredoc")
        finish()
        return self.commands[first:]

    def _read_heredoc_start(self, command):
        match = re.compile(r"(-?)[ \t]*(?:'([^'\n]*)'|\"([^\"\n]*)\"|\\?([A-Za-z0-9_.-]+))").match(self.source, self.position)
        if not match:
            raise Unparseable("heredoc without delimiter")
        self.position = match.end()
        quoted = match.group(4) is None or "\\" in match.group(0)
        delimiter = next(group for group in match.group(2, 3, 4) if group is not None)
        return command, delimiter, bool(match.group(1)), quoted

    def _read_heredoc_bodies(self, pending):
        for command, delimiter, strip_tabs, quoted in pending:
            lines = []
            while True:
                if self.position >= len(self.source):
                    raise Unparseable("unterminated heredoc")
                end = self.source.find("\n", self.position)
                end = len(self.source) if end < 0 else end
                line = self.source[self.position:end]
                self.position = end + 1
                if strip_tabs:
                    line = line.lstrip("\t")
                if line == delimiter:
                    break
                lines.append(line)
            body = "\n".join(lines)
            command.heredoc = body if quoted else re.sub(r"\\([$`\\])", r"\1", body)
            command.heredoc_expands = not quoted and self._expands(body)
        pending.clear()

    def _expands(self, text):
        """Whether the shell would replace part of this unquoted or double-quoted text."""
        unescaped = re.sub(re.escape(self.escape) + ".", "", text, flags=re.S)
        pattern = r"\$[A-Za-z0-9_({?$^]" if self.powershell else r"`|\$[A-Za-z0-9_({@*#?$!-]"
        return bool(re.search(pattern, unescaped))

    def _read_word(self):
        start, parts, dynamic, substituted = self.position, [], False, False
        while self.position < len(self.source):
            char = self.source[self.position]
            following = self.source[self.position + 1:self.position + 2]
            if char in " \t\r\n;&|()<>":
                break
            if self.powershell and re.compile(r"@['\"][ \t]*\n").match(self.source, self.position):
                expandable = self.source[self.position + 1] == '"'
                text = self._read_here_string()
                parts.append(text)
                substituted = substituted or expandable and self._expands(text)
            elif char == "'":
                parts.append(self._read_single_quoted())
            elif char == '"':
                text, quoted_dynamic, quoted_substituted = self._read_double_quoted()
                parts.append(text)
                dynamic = dynamic or quoted_dynamic
                substituted = substituted or quoted_substituted
            elif char == "$" and following == "'" and not self.powershell:
                parts.append(self._read_ansi_quoted())
            elif char == "$":
                text, expanded_dynamic, expanded_substituted = self._read_expansion()
                parts.append(text)
                dynamic = dynamic or expanded_dynamic
                substituted = substituted or expanded_substituted
            elif char == self.escape:
                if following == "\n":
                    break
                # A backslash before an ordinary character stays, so Windows paths survive.
                if self.powershell or following in " \t'\"\\;&|()<>$`#":
                    parts.append(following)
                else:
                    parts.append(char + following)
                self.position += 2
            else:
                # Only bash gets here with a backtick: in PowerShell it is the escape.
                substituted = substituted or char == "`"
                parts.append(char)
                self.position += 1
        if self.position == start:
            raise Unparseable("unreadable shell text")
        return Word("".join(parts), self.source[start:self.position], dynamic, substituted)

    def _read_here_string(self):
        quote = self.source[self.position + 1]
        begin = self.source.index("\n", self.position) + 1
        end = self.source.find("\n" + quote + "@", begin - 1)
        if end < 0:
            raise Unparseable("unterminated here-string")
        self.position = end + 3
        return self.source[begin:end] if end >= begin else ""

    def _read_single_quoted(self):
        parts = []
        self.position += 1
        while True:
            end = self.source.find("'", self.position)
            if end < 0:
                raise Unparseable("unterminated quote")
            parts.append(self.source[self.position:end])
            self.position = end + 1
            if not (self.powershell and self._peek("'")):
                return "".join(parts)
            parts.append("'")
            self.position += 1

    def _read_ansi_quoted(self):
        match = re.compile(r"\$'((?:\\.|[^'\\])*)'", re.S).match(self.source, self.position)
        if not match:
            raise Unparseable("unterminated quote")
        self.position = match.end()
        escapes = {"n": "\n", "t": "\t", "r": ""}
        return re.sub(r"\\(.)", lambda found: escapes.get(found.group(1), found.group(1)), match.group(1))

    def _read_double_quoted(self):
        parts, dynamic, substituted = [], False, False
        self.position += 1
        while self.position < len(self.source):
            char = self.source[self.position]
            following = self.source[self.position + 1:self.position + 2]
            if char == '"':
                self.position += 1
                if self.powershell and self._peek('"'):
                    parts.append('"')
                    self.position += 1
                    continue
                return "".join(parts), dynamic, substituted
            if char == self.escape and following:
                if self.powershell:
                    parts.append({"n": "\n", "t": "\t", "r": ""}.get(following, following))
                elif following in "$`\"\\":
                    parts.append(following)
                elif following != "\n":
                    parts.append(char + following)
                self.position += 2
            elif char == "$":
                text, expanded_dynamic, expanded_substituted = self._read_expansion()
                parts.append(text)
                dynamic = dynamic or expanded_dynamic
                substituted = substituted or expanded_substituted
            else:
                substituted = substituted or char == "`" and not self.powershell
                parts.append(char)
                self.position += 1
        raise Unparseable("unterminated quote")

    def _read_expansion(self):
        if self._peek("$("):
            self.position += 2
            self._enter_subshell()
            inner = self._read_commands(nested=True)
            self._leave_subshell()
            # `$(cat <<'EOF' ... EOF)` is the usual way to pass a multi-line body.
            if len(inner) == 1 and [word.text for word in inner[0].words] == ["cat"] and inner[0].heredoc is not None:
                return inner[0].heredoc.rstrip("\n"), False, inner[0].heredoc_expands
            return "", True, False
        match = re.compile(r"\$(?:\{([^}\n]*)\}|([A-Za-z_][A-Za-z0-9_]*(?::[A-Za-z_][A-Za-z0-9_]*)?))").match(self.source, self.position)
        if not match:
            # Positional and special parameters, such as `$1`, `$@` or `$?`.
            special = re.compile(r"\$(?:[0-9]|[?$^])" if self.powershell else r"\$[0-9@*#?$!-]").match(self.source, self.position)
            if special:
                self.position = special.end()
                return "", True, False
            self.position += 1
            return "$", False, False
        self.position = match.end()
        name = match.group(1) or match.group(2)
        if name in self.variables:
            return self.variables[name].text, False, self.variables[name].substituted
        return "", True, False

    def _remember_assignment(self, command):
        words = command.words
        if self.powershell and len(words) == 3 and words[1].raw == "=" and words[0].raw.startswith("$"):
            name, value = words[0].raw[1:], words[2]
        elif len(words) == 1 and re.match(r"[A-Za-z_][A-Za-z0-9_]*=", words[0].raw):
            name, text = words[0].text.split("=", 1)
            value = words[0].part(text, "")
        else:
            return
        if value.dynamic:
            self.variables.pop(name, None)
        else:
            self.variables[name] = value


# --- Finding the posts -------------------------------------------------------

class Post:
    def __init__(self, kind, approve, bodies, problems=()):
        self.kind = kind          # ("issue"|"pr", "comment"|"review"|"create")
        self.approve = approve
        self.bodies = bodies      # texts the comment rules apply to
        self.problems = list(problems)


def program_words(command):
    words = list(command.words)
    while words and (words[0].text in SHELL_PREFIX_WORDS or re.match(r"[A-Za-z_][A-Za-z0-9_]*=", words[0].raw)):
        words.pop(0)
    return words


def program_name(words):
    if not words:
        return ""
    name = re.split(r"[/\\]", words[0].text)[-1].lower()
    return name[:-4] if name.endswith(".exe") else name


class Workspace:
    """The files a body can come from, as they will be when the command runs."""

    def __init__(self, cwd):
        self.start = cwd          # the payload's working directory, None when not given
        self.moves = {}           # where a `cd` led, per subshell scope; None when unknown
        self.pushed = []          # (scope, directory before) for `popd`
        self.scope = ()
        self.unplaced = False     # a relative path could not be read for lack of a directory
        self.written = {}         # path -> what `read` returns for a file written earlier in this command
        self.switched_to = None   # branch switched to earlier in this command, "" if unknown

    def _moved_scope(self):
        """The innermost scope whose `cd` applies here, or None when none happened."""
        scopes = (self.scope[:length] for length in range(len(self.scope), -1, -1))
        return next((scope for scope in scopes if scope in self.moves), None)

    @property
    def cwd(self):
        scope = self._moved_scope()
        return self.start if scope is None else self.moves[scope]

    def branch(self):
        """The branch the command will run on, or None when it cannot be known."""
        if self.switched_to is not None:
            return self.switched_to or None
        directory = self.cwd
        # An unmoved command with no directory in the payload still belongs to this project.
        if directory is None and self._moved_scope() is None:
            directory = PROJECT_ROOT
        return None if directory is None else current_branch(directory)

    def resolve(self, word):
        if not word.complete or not word.text:
            return None
        path = os.path.expanduser(word.text)
        if not os.path.isabs(path):
            if self.cwd is None:
                return None
            path = os.path.join(self.cwd, path)
        return os.path.normpath(path)

    def read(self, word):
        """Returns (text or None, whether the text is what the command will see)."""
        path = self.resolve(word)
        if path is None:
            self.unplaced = self.unplaced or bool(word.text) and word.complete
            return None, False
        if path in self.written:
            return self.written[path]
        try:
            with open(path, "rb") as stream:
                return stream.read().decode("utf-8-sig", "replace"), True
        except OSError:
            return None, False

    def track(self, command):
        words = program_words(command)
        name = program_name(words)
        arguments = [word for word in words[1:] if not word.text.startswith("-")]
        if name in ("pushd", "push-location"):
            self.pushed.append((self.scope, self.moves.get(self.scope, False)))
        if name in ("cd", "set-location", "pushd", "push-location"):
            # `cd -` and a bare `cd` lead somewhere the command text does not say.
            self.moves[self.scope] = self.resolve(arguments[0]) if arguments else None
        if name in ("popd", "pop-location"):
            self._return_to_pushed()
        if name == "git":
            self._track_branch([word.text for word in words[1:]])
        for operator, target in command.redirects:
            if operator.startswith("<") or operator == ">&":
                continue
            known = name == "cat" and len(words) == 1 and operator in (">", ">|") and command.heredoc is not None
            self._mark_written(target, (command.heredoc, not command.heredoc_expands) if known else (None, False))
        if name in ("tee", "set-content", "out-file", "add-content", "cp", "mv", "copy-item", "move-item"):
            for argument in arguments:
                self._mark_written(argument, (None, False))

    def _return_to_pushed(self):
        if not self.pushed or self.pushed[-1][0] != self.scope:
            self.moves[self.scope] = None
            return
        previous = self.pushed.pop()[1]
        if previous is False:
            del self.moves[self.scope]
        else:
            self.moves[self.scope] = previous

    def _track_branch(self, arguments):
        while arguments and arguments[0].startswith("-"):
            arguments = arguments[2 if arguments[0] in ("-C", "-c") else 1:]
        if not arguments or arguments[0] not in ("checkout", "switch") or "--" in arguments:
            return
        rest = arguments[1:]
        for flag, value in zip(rest, rest[1:]):
            if flag in ("-b", "-B", "-c", "-C", "--create", "--orphan"):
                self.switched_to = value
                return
        self.switched_to = next((value for value in rest if STORY_ID.search(value)), "")

    def _mark_written(self, target, content):
        path = self.resolve(target)
        if path is not None:
            self.written[path] = content


def piped_text(command, workspace):
    """The text arriving on a command's stdin, in the form `Workspace.read` returns."""
    if command.heredoc is not None:
        return command.heredoc, not command.heredoc_expands
    if command.herestring is not None:
        return command.herestring.text, command.herestring.complete
    for operator, target in command.redirects:
        if operator == "<":
            return workspace.read(target)
    source = command.piped_from
    if source is None:
        return None, False
    words = program_words(source)
    name = program_name(words)
    if name == "cat" and len(words) == 2:
        return workspace.read(words[1])
    if name == "cat" and len(words) == 1 and source.heredoc is not None:
        return source.heredoc, not source.heredoc_expands
    if len(words) == 1 and words[0].raw[:1] in ("$", "@", "'", '"'):
        return words[0].text, words[0].complete
    return None, False


def gh_subcommand(words):
    found, index = [], 1
    while index < len(words) and len(found) < 2:
        text = words[index].text
        if text in VALUE_FLAGS:
            index += 1
        elif not text.startswith("-"):
            found.append(text)
        index += 1
    return tuple(found)


def create_flags(words):
    """The flags of a `gh pr create`, and whether some argument is only known at run time."""
    flags, unknown, index = {}, False, 1
    while index < len(words):
        word = words[index]
        text = word.text
        if text.startswith("--"):
            name, has_value, value = text.partition("=")
            if name not in CREATE_VALUE_FLAGS:
                if value != "false":
                    flags[name] = None
            elif has_value:
                flags[name] = word.part(value, word.raw.partition("=")[2])
            else:
                index += 1
                flags[name] = words[index] if index < len(words) else None
        elif text.startswith("-") and len(text) > 1:
            for offset, letter in enumerate(text[1:], 1):
                name = CREATE_SHORT_FLAGS.get(letter)
                if not name:
                    flags["-" + letter] = None
                    continue
                value = text[offset + 1:]
                value = value[1:] if value.startswith("=") else value
                if value:
                    flags[name] = word.part(value, value)
                else:
                    index += 1
                    flags[name] = words[index] if index < len(words) else None
                break
        elif word.dynamic and not text:
            unknown = True
        index += 1
    return flags, unknown


def title_problems(flags, unknown, stories):
    expected = "`[%s][FEATURE] Title`" % stories[0]
    if "--title" not in flags:
        return [] if unknown else ["no PR title: pass `--title` as %s." % expected]
    title = flags["--title"]
    # A title only known at run time cannot be proved wrong.
    if title is None or title.dynamic:
        return []
    pattern = r"\[(?:%s)\]\[[^\[\]]+\][ \t]+\S" % "|".join(stories)
    if re.match(pattern, title.text):
        return []
    return ["wrong PR title: this branch's story needs %s." % expected]


def body_problems(flags, unknown, command, workspace):
    missing = "PR body needs a `Closes #N` or `Refs #N` line outside code."
    name = next((flag for flag in ("--body-file", "--body") if flag in flags), None)
    if name is None:
        return [] if unknown else [missing + " " + BODY_FIX]
    value = flags[name]
    if value is None:
        text, complete = None, False
    elif name == "--body":
        text, complete = value.text, value.complete
    else:
        workspace.unplaced = False
        text, complete = piped_text(command, workspace) if value.text == "-" else workspace.read(value)
        # The file may well be readable where the command runs, which is not known here.
        if text is None and workspace.unplaced:
            return []
    if text is not None:
        prose, _ = split_fences(text)
        if ISSUE_LINK.search(without_code_and_links(prose)):
            return []
    if complete:
        return [missing]
    return ["cannot read body (`%s %s`): the hook reads only literal text and existing files. %s"
            % (name, value.raw if value else "...", BODY_FIX)]


def parse_pr_create(words, command, workspace):
    flags, unknown = create_flags(words)
    if {"--help", "-h", "--dry-run"} & set(flags):
        return None
    head = flags.get("--head")
    branch = head.text.split(":", 1)[-1] if head and not head.dynamic else workspace.branch()
    stories = list(dict.fromkeys(STORY_ID.findall(branch or "")))
    if not stories:
        return None
    problems = title_problems(flags, unknown, stories) + body_problems(flags, unknown, command, workspace)
    return Post(("pr", "create"), False, [], problems)


def parse_gh(command, workspace):
    words = program_words(command)
    if program_name(words) != "gh":
        return None
    if gh_subcommand(words) in PR_CREATE_COMMANDS:
        return parse_pr_create(words, command, workspace)
    positional, flags, index = [], [], 1
    while index < len(words):
        text = words[index].text
        if text.startswith("-") and len(text) > 1:
            if text in VALUE_FLAGS:
                index += 1
            elif text.startswith("--"):
                name, has_value, value = text.partition("=")
                if name in ("--body", "--body-file"):
                    if not has_value:
                        index += 1
                        flags.append((name, words[index] if index < len(words) else None))
                    else:
                        flags.append((name, words[index].part(value, value)))
                elif name == "--approve" and value != "false":
                    flags.append((name, None))
            else:
                index = parse_short_flags(words, index, flags)
        else:
            positional.append(text)
        index += 1
    kind = tuple(positional[:2])
    if kind not in POSTING_COMMANDS:
        return None
    return Post(kind, kind == ("pr", "review") and any(name == "--approve" for name, _ in flags), bodies_of(flags, command, workspace))


def parse_short_flags(words, index, flags):
    text = words[index].text
    for offset, letter in enumerate(text[1:], 1):
        if letter == "a":
            flags.append(("--approve", None))
        elif letter in "bFR":
            name = {"b": "--body", "F": "--body-file", "R": "--repo"}[letter]
            value = text[offset + 1:].lstrip("=")
            if value:
                flags.append((name, words[index].part(value, value)))
            else:
                index += 1
                flags.append((name, words[index] if index < len(words) else None))
            break
    return index


def bodies_of(flags, command, workspace):
    bodies = []
    for name, value in flags:
        if value is None:
            continue
        if name == "--body":
            bodies.append(value.text)
        elif name == "--body-file":
            text, _ = piped_text(command, workspace) if value.text == "-" else workspace.read(value)
            if text is not None:
                bodies.append(text)
    return bodies


def find_posts(command_line, cwd, powershell):
    workspace = Workspace(cwd)
    posts = []
    for command in ShellReader(command_line, powershell).read():
        workspace.scope = command.scope
        post = parse_gh(command, workspace)
        if post:
            posts.append(post)
        workspace.track(command)
    return posts


# --- Rules -------------------------------------------------------------------

FENCE = re.compile(r"^[ \t>]*(`{3,}|~{3,})[ \t]*([^`\n]*)$")
OUTPUT_LANGUAGES = {"console", "shell-session", "sh-session", "terminal", "output", "log"}
UNTYPED_LANGUAGES = {"", "text", "txt", "plaintext", "bash", "sh", "shell", "powershell", "pwsh", "ps1"}
# A script line that only talks about a result: a comment or a print statement.
NOT_SCRIPT_TALK = r"^(?![ \t]*(?:#|echo\b|printf\b|Write-Host\b|Write-Output\b)).*?"
# Each entry matches the wording a tool prints, never a statement a script contains.
OUTPUT_SIGNS = re.compile("|".join((
    r"^\s*\$ \S",
    r"^\s*PS [A-Z]:\\[^>]*> ",
    r"^Ran \d+ tests? in ",
    r"^OK( \(.*\))?$",
    r"^FAILED($| \(|:| \S+::)",
    r"^(PASS|FAIL|PASSED|ERROR)\b(?![ \t]*[=\"'$(])[ \t:]",
    r"^(not )?ok \d+\b",
    r"^ok[ \t]+\S+[ \t]+(\(cached\)|[\d.]+s\b)",
    r"^\s*\[(PASS|FAIL|ERROR|OK|WARN)\]",
    r"^\s*(---|===) (PASS|FAIL|RUN)\b",
    NOT_SCRIPT_TALK + r"\b\d+ (passed|failed|passing|failing)\b",
    r"^\s*(Tests?|Test Suites|Results):\s+\d+",
    r"^Traceback \(most recent call last\)",
    r"^npm (ERR!|error) ",
    NOT_SCRIPT_TALK + r"\b(?:[Ee]xit(?:ed with)? (?:code|status)|[Ee]xited with)[ :=]+\d+\b",
    r"^(\[[A-Z]+\] )?BUILD (SUCCESS|FAILURE|FAILED)",
    r"^(Preflight|Outcome): (PASS|FAIL|BLOCKED)",
    r"\berror TS\d+:",
    r"^(fatal|error): ",
    r"^On branch \S",
)), re.M)
CHECK_ROW = re.compile("|".join((
    r"^.+?(\t| {2,})(pass|fail|pending|skipping|cancel)(\t| {2,}|\s*$)",
    r"^[✓✔X✗×*○◦-]\s+\S",
    r"^(All|Some) checks\b",
    r"^\d+ (cancelled|failing|successful|skipped|pending)\b",
    r"^NAME\s+",
    r"^\$ gh pr checks\b",
    r"^no checks reported\b",
)))
CHECK_STATE = re.compile(r"(\t| {2,})(pass|fail|pending|skipping|cancel)(\t| {2,}|\s*$)|^(All|Some) checks\b|^no checks reported\b", re.M)


def split_fences(body):
    """Returns the prose outside fenced blocks and each (language, content) block."""
    prose, blocks, fence, content, language = [], [], None, [], ""
    for line in body.replace("\r\n", "\n").split("\n"):
        match = FENCE.match(line)
        if fence is None and match:
            fence, content = match.group(1), []
            language = (match.group(2).split() or [""])[0].lower()
        elif fence is not None and match and match.group(1).startswith(fence) and not match.group(2).strip():
            blocks.append((language, "\n".join(content)))
            fence = None
        elif fence is None:
            prose.append(line)
        else:
            content.append(re.sub(r"^\s*> ?", "", line))
    if fence is not None:
        blocks.append((language, "\n".join(content)))
    return "\n".join(prose), blocks


def is_checks_table(content):
    lines = [line for line in content.split("\n") if line.strip()]
    return bool(CHECK_STATE.search(content)) and all(CHECK_ROW.match(line) for line in lines)


def looks_like_output(language, content):
    if language in OUTPUT_LANGUAGES:
        return True
    if language not in UNTYPED_LANGUAGES:
        return False
    return bool(OUTPUT_SIGNS.search(content)) or is_checks_table(content)


def without_code_and_links(prose):
    prose = re.sub(r"<!--.*?-->", " ", prose, flags=re.S)
    prose = re.sub(r"(?<!`)(`+)(?!`)(?:(?!\n[ \t]*\n).)+?(?<!`)\1(?!`)", " ", prose, flags=re.S)
    return re.sub(r"https?://[^\s)>\]]+", " ", prose)


def blocking_violations(post, body):
    prose, blocks = split_fences(body)
    visible = without_code_and_links(prose)
    found = []
    mentions = sorted(set(re.findall(r"(?<![\w.+/@\\-])@[A-Za-z0-9][A-Za-z0-9-]*", visible)))
    if mentions:
        found.append("`@name` outside code (%s): it notifies a real account. Write the role without `@`, or put the text in backticks." % ", ".join(mentions[:5]))
    numbers = sorted(set(re.findall(r"(?<![\w/&\\])#\d+\b", visible)))
    if numbers:
        found.append("bare `#N` outside code (%s): it cross-links another issue or PR. Use `ST-XXXXXX` or plain text." % ", ".join(numbers[:5]))
    for language, content in blocks:
        if post.kind[0] == "pr" and is_checks_table(content):
            continue
        if looks_like_output(language, content):
            found.append("fenced block that looks like command or test output: cite what was checked and a one-line result instead. Only the `gh pr checks` table is allowed, and only in PR comments.")
            break
    return found


def warnings_for(post, body):
    prose, blocks = split_fences(body)
    found = []
    pasted_checks = sum(len(content.split()) for _, content in blocks if post.kind[0] == "pr" and is_checks_table(content))
    count = len(body.split()) - pasted_checks
    stated = any(re.search(r"\bexempt|\bexception\b", line, re.I) and re.search(r"words?\b|\bcap\b|\b200\b|\blength\b|by exception", line, re.I)
                 for line in prose.split("\n"))
    if count > WORD_CAP and not stated:
        found.append("about %d words (cap about %d) with no stated exception: cut it, or state the exemption in the comment." % (count, WORD_CAP))
    visible = without_code_and_links(prose)
    if "**Thread Status:**" in visible and not re.search(r"\*\*Decision\b[^*\n]*\*\*", visible):
        found.append("`**Thread Status:**` without `**Decision:**`.")
    return found


def evaluate(posts):
    denials, warnings = [], []
    for post in posts:
        denials += post.problems
        if post.approve:
            denials.append("`gh pr review --approve` is not allowed: GitHub blocks self-approval. Post the verdict with `gh pr comment`.")
        for body in post.bodies:
            denials += blocking_violations(post, body)
            warnings += warnings_for(post, body)
    return list(dict.fromkeys(denials)), list(dict.fromkeys(warnings))


# --- Commit messages ---------------------------------------------------------

def commit_lines(text):
    """The message as git will record it, without what an editor session adds."""
    lines = text.replace("\r\n", "\n").split("\n")
    # git sets `GIT_EDITOR=:` when no editor opens; `#` lines are then part of the message.
    if os.environ.get("GIT_EDITOR") != ":":
        comment = git_output("config", "--get", "core.commentChar")
        comment = "#" if comment in (None, "auto") else comment
        if comment + SCISSORS in lines:
            lines = lines[:lines.index(comment + SCISSORS)]
        lines = [line for line in lines if not line.startswith(comment)]
    while lines and not lines[0].strip():
        lines.pop(0)
    return [line.rstrip() for line in lines]


def project_mode():
    """`strict` or `github`, from the install receipt; the devkit repository has none."""
    receipt = os.path.join(PROJECT_ROOT, ".mt-agent-devkit", "install-receipt.json")
    if not os.path.exists(receipt):
        return "github"
    with open(receipt, encoding="utf-8-sig") as stream:
        return json.load(stream)["mode"]


def github_commit_findings(lines, branch):
    header, denials, warnings = lines[0], [], []
    if not CONVENTIONAL_HEADER.match(header):
        denials.append("header must be `<type>(<scope>): <subject>` (scope optional) with a type from: %s."
                       % ", ".join(COMMIT_TYPES))
    stories = STORY_ID.findall(branch or "")
    if stories and not any(re.match(r"Story:[ \t]*%s(?!\d)" % story, line)
                           for story in stories for line in lines[1:]):
        denials.append("missing the `Story: %s` footer for this branch." % stories[0])
    if len(header) > HEADER_CAP:
        warnings.append("header is %d characters (limit %d)." % (len(header), HEADER_CAP))
    return denials, warnings


def branch_names_id(name, identifier):
    """Whether `<name>` of a `story/<id>-<slug>` branch starts with exactly this ID."""
    if name != identifier and not name.startswith(identifier + "-"):
        return False
    # `PROJ` is not the ID of `story/PROJ-123-slug`.
    return identifier[-1].isdigit() or not re.match(r"-\d+(?:-|$)", name[len(identifier):])


def strict_commit_findings(lines, branch):
    if not (branch or "").startswith("story/"):
        return [], []
    match = STRICT_HEADER.fullmatch(lines[0])
    if not match:
        return ["header must be `ST-XXXXXX: <message>` or `<external-id> [ST-XXXXXX]: <message>`."], []
    denials, warnings = [], []
    identifier = match["story"] or match["external"]
    if not branch_names_id(branch[len("story/"):], identifier):
        denials.append("header ID `%s` does not match branch `%s`." % (identifier, branch))
    if len(match["message"]) > STRICT_MESSAGE_CAP:
        warnings.append("message is %d characters (limit %d)." % (len(match["message"]), STRICT_MESSAGE_CAP))
    return denials, warnings


def commit_findings(text, mode, branch):
    lines = commit_lines(text)
    # git itself aborts an empty message.
    if not lines or lines[0].startswith(EXEMPT_HEADERS):
        return [], []
    check = strict_commit_findings if mode == "strict" else github_commit_findings
    return check(lines, branch)


def check_commit_message(path):
    try:
        with open(path, "rb") as stream:
            text = stream.read().decode("utf-8-sig", "replace")
        denials, warnings = commit_findings(text, project_mode(), current_branch())
        for title, items in (("Commit blocked by check_gh_posts (rules: `git-workflow` skill):", denials),
                             ("check_gh_posts warning:", warnings)):
            if items:
                print("\n".join([title] + ["- " + item for item in items]), file=sys.stderr)
    except Exception:  # fail open: a hook defect must never stop commits
        return 0
    return COMMIT_BLOCKED if denials else 0


# --- Provider adapter --------------------------------------------------------

def read_request(provider, payload):
    """Returns (command line, working directory, is PowerShell)."""
    if provider == "antigravity":
        arguments = payload["toolCall"]["args"]
        command, cwd, powershell = arguments["CommandLine"], arguments.get("Cwd"), os.name == "nt"
    else:
        command, cwd = payload["tool_input"]["command"], payload.get("cwd")
        powershell = payload.get("tool_name") == "PowerShell"
    if not isinstance(command, str):
        raise Unparseable("no command text")
    # Only PowerShell has these here-strings, whatever the tool is called.
    return command, cwd, powershell or bool(re.search(r"@['\"][ \t]*\r?\n", command))


def reply(provider, denials, warnings):
    """The provider's JSON answer, or None when saying nothing means pass."""
    reason = ""
    if denials:
        reason = "Blocked by check_gh_posts (rules: `comment` and `git-workflow` skills):\n" + "\n".join("- " + item for item in denials)
    if warnings:
        reason += ("\n" if reason else "") + "check_gh_posts warning:\n" + "\n".join("- " + item for item in warnings)
    if provider == "antigravity":
        answer = {"decision": "deny" if denials else "allow"}
        if reason:
            answer["reason"] = reason
        return answer
    if not reason:
        return None
    output = {"hookEventName": "PreToolUse"}
    if denials:
        output.update(permissionDecision="deny", permissionDecisionReason=reason)
    else:
        output["additionalContext"] = reason
    return {"hookSpecificOutput": output}


def respond(provider, raw):
    denials, warnings = [], []
    try:
        payload = json.loads(raw)
        provider = provider or ("antigravity" if "toolCall" in payload else "claude")
        command, cwd, powershell = read_request(provider, payload)
        if "gh" in command:
            # The hook's own directory is not the command's: Antigravity starts it in `.agents/`.
            directory = cwd if isinstance(cwd, str) and os.path.isabs(cwd) else None
            denials, warnings = evaluate(find_posts(command, directory, powershell))
    except Exception:  # fail open: a hook defect must never stop shell commands
        denials, warnings = [], []
    return reply(provider, denials, warnings)


def main(argv):
    if argv[:1] == ["commit-msg"]:
        return check_commit_message(argv[1]) if len(argv) > 1 else 0
    provider = argv[0] if argv and argv[0] in ("claude", "antigravity") else None
    answer = respond(provider, sys.stdin.buffer.read().decode("utf-8", "replace"))
    if answer is not None:
        print(json.dumps(answer))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
