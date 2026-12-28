#!/usr/bin/env python3
"""Write pipeline bookkeeping at each stage change and check it.

start    check the status, add the expected entry, record the start, write the state
session  record the spawned worker's session handle
end      write the telemetry row, the retro record and the state
check    read-only gate: resume, next-story, closure or final

Exit codes: 0 done, 2 blocked, 3 wrong status, 4 a worker may already exist.
The command reads story status and never changes it.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

# A delegating mirror passes SIBLING_DIR so the sibling helpers resolve beside it.
SIBLINGS = Path(globals().get("SIBLING_DIR") or Path(__file__).resolve().parent)


def load_sibling(name):
    spec = importlib.util.spec_from_file_location(name, SIBLINGS / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True
    spec.loader.exec_module(module)
    return module


telemetry = load_sibling("telemetry")
retro = load_sibling("retro_completion")

PENDING = "PENDING"
ANY_ACTIVE = ("in-progress", "review", "testing")
# kind: (statuses allowed at start, statuses allowed after a completed end, pipeline stage)
KINDS = {
    "implement": (("ready", "in-progress"), ("review",), 1),
    "review": (("review", "testing"), ("review", "testing"), 2),
    "qa": (("testing",), ("testing",), 3),
    "closure": (("testing",), ("done",), 4),
    "total": (("done",), ("done",), 5),
    "fix": (ANY_ACTIVE, ("review", "testing"), None),
    "hotfix": (("done", "hotfix"), ("review",), None),
    "consult": (ANY_ACTIVE, ANY_ACTIVE, None),
    "refine": (None, None, None),
    "sprint": (None, None, None),
}
SESSION_KEYS = {"implement": "impl_session", "fix": "impl_session", "hotfix": "impl_session",
                "review": "reviewer_session", "qa": "qa_session"}
ROLE_SESSION_KEYS = {"Technical_Lead": "reviewer_session", "Product_Owner": "po_session",
                     "Developer": "impl_session", "QA": "qa_session"}
TELEMETRY_ROLES = {"Developer": "Developer", "Technical_Lead": "TL", "QA": "QA", "Product_Owner": "PO",
                   "Business_Analyst": "BA", "UI_UX_Designer": "UI/UX", "Orchestrator": "Orchestrator"}
ROLE_INPUTS = {**{value: key for key, value in TELEMETRY_ROLES.items()}, **{key: key for key in TELEMETRY_ROLES}}
LABEL_STAGES = {"in-progress": 1, "review": 2, "testing": 3, "done": 4}
CLOSING_KINDS = ("closure", "total")
STORY_ID = re.compile(r"ST-[0-9]{6}")
SPRINT_ID = re.compile(r"sprint-[0-9]+")
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")


class Blocked(ValueError):
    code = 2


class WrongStatus(Blocked):
    code = 3


class PendingWorker(Blocked):
    code = 4


def utc_now():
    return datetime.now(timezone.utc).replace(microsecond=0)


def stamp(moment):
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_stamp(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc).replace(microsecond=0)


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(prefix=".stage-", dir=path.parent)
    with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, sort_keys=True)
        stream.write("\n")
    os.replace(temporary, path)


class Pipeline:
    """One provider runtime: its ledger, expected lists, rows, retro records and state."""

    def __init__(self, args):
        self.args = args
        self.target = Path(args.target).resolve()
        self.provider = args.provider
        self.root = retro.runtime_root(self.target, args.provider, args.runtime_root)

    # Ledger and expected list

    def ledger_path(self, run, story, stage, role):
        return self.root / "tmp/stage-ledger" / run / story / (stage + "_" + role + ".json")

    def ledger(self, run=None, story=None):
        pattern = "tmp/stage-ledger/{}/{}/*.json".format(run or "*", story or "*")
        return [json.loads(path.read_text(encoding="utf-8")) for path in sorted(self.root.glob(pattern))]

    def expected_path(self, story):
        return self.root / "tmp" / (story + "_expected.json")

    def expected(self, run, story):
        path = self.expected_path(story)
        entries = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []
        return [item for item in entries if item["run"] == run and item["story"] == story]

    def identity(self, entry):
        return {"provider": self.provider, "run": entry["run"], "story": entry["story"],
                "stage": entry["stage"], "role": entry["role"]}

    def add_expected(self, entry):
        path = self.expected_path(entry["story"])
        entries = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []
        identity = self.identity(entry)
        if identity not in entries:
            write_json(path, entries + [identity])

    # Telemetry rows

    def rows_path(self, run):
        return self.root / "tmp/token-metrics" / (run + ".jsonl")

    def rows(self, run, story):
        path = self.rows_path(run)
        if not path.is_file():
            return []
        return [row for row in telemetry.read_records(path) if row["story_id"] == story]

    def row_of(self, entry):
        return next((row for row in self.rows(entry["run"], entry["story"])
                     if row["stage"] == entry["stage"] and row["role"] == entry["telemetry_role"]), None)

    def has_row(self, entry):
        return self.row_of(entry) is not None

    def story_span(self, story):
        """Start and end of the whole story from its stage rows; None where no row proves a time.

        The start stays with the first implementation, so a hotfix keeps it.
        """
        implementations = [entry for entry in self.ledger(story=story) if entry["kind"] == "implement"]
        first = min(implementations, key=lambda entry: entry.get("order", 0), default=None)
        opening = self.row_of(first) if first else None
        closure = self.latest_closure(story)
        closing = self.row_of(closure) if closure else None
        if closing and closing["completion_status"] != "completed":
            closing = None
        return row_time(opening, "started_at"), row_time(closing, "ended_at")

    # Story status

    def status(self, story):
        if self.args.mode == "strict":
            return self.strict_status(story)
        command = ["gh", "issue", "view", str(self.issue_number(story)), "--json", "labels", "--jq", ".labels[].name"]
        if self.args.repo:
            command += ["--repo", self.args.repo]
        result = subprocess.run(command, cwd=self.target, capture_output=True, text=True)
        if result.returncode:
            raise Blocked("cannot read the story labels: " + result.stderr.strip()[:200])
        statuses = [line[len("status:"):] for line in result.stdout.split() if line.startswith("status:")]
        return statuses[0] if len(statuses) == 1 else " and ".join(statuses) or "none"

    def issue_number(self, story):
        if self.args.issue and story == self.args.story:
            return self.args.issue
        return int(story[3:])

    def strict_status(self, story):
        if not self.args.story_file:
            raise Blocked("strict mode needs --story-file")
        given = self.target / self.args.story_file
        files = [given] if story == self.args.story else sorted(given.parent.glob("*" + story + "*.md"))
        if len(files) != 1 or not files[0].is_file():
            raise Blocked("cannot find the story file of " + story)
        match = re.search(r"^\*\*Status:\*\*\s*(\S+)", files[0].read_text(encoding="utf-8"), re.M)
        return match[1].removeprefix("status:") if match else "none"

    def require_status(self, story, allowed, moment):
        if allowed is None:
            return
        actual = self.status(story)
        if actual not in allowed:
            raise WrongStatus("status of {} is '{}' {}; expected {}".format(story, actual, moment, " or ".join(allowed)))

    # Pipeline state file

    def state_path(self):
        if self.args.state_file:
            return self.target / self.args.state_file
        return self.root / "tmp/sprint_pipeline_state.md"

    def state_text(self, story):
        path = self.state_path()
        if not path.is_file():
            return None
        text = path.read_text(encoding="utf-8")
        named = re.search(r"^\*\*Story:\*\*\s*(\S+)", text, re.M)
        return None if named and named[1] != story else text

    def write_state(self, entry, stage_number=None, sessions=()):
        story = entry["story"]
        if entry["kind"] in ("refine", "sprint") and not self.args.state_file:
            return
        text = self.state_text(story)
        if text is None:
            print("stage_transition: no pipeline state file for " + story + "; state not written", file=sys.stderr)
            return
        if stage_number is not None:
            current = re.search(r"^\*\*Stage:\*\*\s*(\d+)", text, re.M)
            if current:
                text = text[:current.start(1)] + str(max(int(current[1]), stage_number)) + text[current.end(1):]
        for key, value in sessions:
            line = "- {}: {}".format(key, value).rstrip()
            text, found = re.subn(r"^- " + re.escape(key) + r":.*$", lambda _: line, text, flags=re.M)
            if not found:
                print("stage_transition: state file has no " + key + " line", file=sys.stderr)
        text = re.sub(r"^\*\*Updated:\*\*.*$", "**Updated:** " + datetime.now().strftime("%Y-%m-%dT%H:%M"), text, flags=re.M)
        self.state_path().write_text(text, encoding="utf-8")

    # Gates

    def problems(self, run, story, skip_closing=False):
        """Return the errors and warnings of one story in one run."""
        started = self.ledger(run, story)
        listed = self.expected(run, story)
        errors, warnings = [], []
        # A story whose implementation the command did not start predates it.
        predates = not any(entry["kind"] == "implement" for entry in self.ledger(story=story))
        orphan = warnings if predates else errors
        for entry in started:
            if skip_closing and entry["kind"] in CLOSING_KINDS:
                continue
            if self.identity(entry) not in listed:
                errors.append("stage missing from the expected list: " + entry["stage"])
            if not self.has_row(entry):
                errors.append("no telemetry row: {} ({})".format(entry["stage"], entry["telemetry_role"]))
        errors += self.earlier_run_problems(run, story, skip_closing)
        by_key = {(entry["stage"], entry["role"]): entry for entry in started}
        matched = set()
        for item in listed:
            entry = by_key.get((item["stage"], item["role"]))
            if entry is None:
                orphan.append("listed stage was never started by this command: " + item["stage"])
            matched.add((item["stage"], entry["telemetry_role"] if entry else TELEMETRY_ROLES[item["role"]]))
        for row in self.rows(run, story):
            if (row["stage"], row["role"]) not in matched:
                orphan.append("telemetry row without an expected entry: {} ({})".format(row["stage"], row["role"]))
        names = {item["stage"] + "_" + item["role"] for item in listed}
        for record in sorted((self.root / "tmp/retro-completion" / run / story).glob("*.json")):
            if record.stem not in names:
                orphan.append("retro record without an expected entry: " + record.stem)
        sessions = {entry["session_id"] for entry in self.ledger(run) + self.ledger(story=story)}
        state = self.state_text(story) if self.state_path().is_file() else None
        for key, value in re.findall(r"^- (\w+_session):[ \t]*(\S+)", state or "", re.M):
            if value not in sessions and value not in (PENDING, "inline"):
                orphan.append("session ID without a recorded start: " + key)
        if predates:
            listed = [item for item in listed if (item["stage"], item["role"]) in by_key
                      or retro.record_path(self.root, item).is_file()]
        self.check_retro(story, listed, by_key, skip_closing, errors)
        return errors, warnings

    def check_retro(self, story, listed, by_key, skip_closing, errors):
        if skip_closing:
            listed = [item for item in listed
                      if by_key.get((item["stage"], item["role"]), {}).get("kind") not in CLOSING_KINDS]
        if not listed:
            return
        try:
            retro.check(self.root, self.provider, listed)
        except (ValueError, OSError) as error:
            errors.append("retro: " + str(error))

    def earlier_run_problems(self, run, story, skip_closing):
        """A stage of this cycle from another run still needs its row, expected entry and retro record."""
        errors = []
        for entry in self.current_cycle(story):
            if entry["run"] == run or (skip_closing and entry["kind"] in CLOSING_KINDS):
                continue
            found = []
            if self.identity(entry) not in self.expected(entry["run"], story):
                found.append("stage missing from the expected list")
            if not self.has_row(entry):
                found.append("no telemetry row")
            try:
                retro.check(self.root, self.provider, [self.identity(entry)])
            except (ValueError, OSError) as error:
                found.append("retro: " + str(error))
            if found:
                hint = "" if entry["ended"] else " (finish it with `end --run {}`)".format(entry["run"])
                errors.append("run {}, stage {}{}: {}".format(entry["run"], entry["stage"], hint, ", ".join(found)))
        return errors

    def current_cycle(self, story):
        """The story's stages in every run since its latest hotfix start, else since its start."""
        entries = self.ledger(story=story)
        hotfix = max((entry.get("order", 0) for entry in entries if entry["kind"] == "hotfix"), default=0)
        return [entry for entry in entries if entry.get("order", 0) >= hotfix]

    def closing_entries(self, story):
        return [entry for entry in self.current_cycle(story) if entry["kind"] in CLOSING_KINDS]

    def latest_closure(self, story):
        closures = [entry for entry in self.closing_entries(story) if entry["kind"] == "closure"]
        return max(closures, key=lambda entry: entry.get("order", 0), default=None)

    def require_closure_row(self, story):
        closure = self.latest_closure(story)
        if closure is None or not self.has_row(closure):
            raise Blocked("no closure row for " + story)

    def closing_rows(self, story):
        closing = self.closing_entries(story)
        recorded = {entry["kind"] for entry in closing if self.has_row(entry)}
        missing = ["no telemetry row: {} of {} (run {})".format(entry["stage"], story, entry["run"])
                   for entry in closing if not self.has_row(entry)]
        return missing + ["no {} row for {}".format("closure" if kind == "closure" else "story_total", story)
                          for kind in CLOSING_KINDS if kind not in recorded]

    def previous_story_problems(self, story):
        """The next story starts only after the previous one has its closing rows."""
        others = [entry for entry in self.ledger()
                  if STORY_ID.fullmatch(entry["story"]) and entry["story"] != story and entry["kind"] != "refine"]
        if not others:
            return []
        latest = max(others, key=lambda entry: (entry["started_at"], entry.get("order", 0)))
        previous = latest["story"]
        reached_closure = any(entry["kind"] == "closure" for entry in self.closing_entries(previous))
        if reached_closure or self.status(previous) == "done":
            return self.closing_rows(previous)
        return []


def require_clear(errors, warnings=()):
    for warning in warnings:
        print("stage_transition: warning: " + warning, file=sys.stderr)
    if errors:
        raise Blocked("; ".join(errors))


def resolve_role(args):
    role = ROLE_INPUTS.get(args.role)
    if role is None:
        raise Blocked("unsupported role")
    if role == "Product_Owner" and args.session_mode == "orchestrator_inline":
        return "Orchestrator", "PO"
    return role, TELEMETRY_ROLES[role]


def transcript_of(pipeline, session_id):
    if pipeline.provider != "claude" or not session_id or session_id == PENDING:
        return None
    try:
        return telemetry.find_claude_agent_transcript(session_id, pipeline.target)
    except telemetry.TelemetryError:
        return None


def start(pipeline):
    args = pipeline.args
    run, story, stage, kind = args.run, args.story, args.stage, args.kind
    if kind is None:
        raise Blocked("start needs --kind")
    if (kind == "sprint") != bool(SPRINT_ID.fullmatch(story)):
        raise Blocked("sprint-level stages, and only they, use a sprint-N story")
    if kind == "total" and args.session_mode is None:
        args.session_mode = "orchestrator_inline"
    role, telemetry_role = resolve_role(args)
    if role == "Orchestrator" and args.session_mode is None:
        args.session_mode = "orchestrator_inline"
    mode = args.session_mode or ("same_session_resume" if args.session_id else "fresh")
    path = pipeline.ledger_path(run, story, stage, role)
    entry = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None
    if entry and entry["ended"]:
        raise Blocked("stage {} already ended; use a new stage name".format(stage))

    allowed, _, stage_number = KINDS[kind]
    late = bool(entry and entry.get("late"))
    if kind == "closure" and (late or not any(item["kind"] == "closure" for item in pipeline.closing_entries(story))):
        allowed += ("done",)
        late = late or pipeline.status(story) == "done"
    pipeline.require_status(story, allowed, "at start")
    for other in pipeline.ledger(run, story):
        if other["session_id"] == PENDING and other["role"] == role and other["stage"] != stage:
            raise PendingWorker("stage {} still has a PENDING session; record it with `session` first".format(other["stage"]))
    underway = any(item["kind"] not in ("refine", "sprint") for item in pipeline.ledger(story=story))
    if kind not in ("refine", "sprint") and not underway:
        require_clear(pipeline.previous_story_problems(story))
    if kind == "closure":
        require_clear(*pipeline.problems(run, story, skip_closing=True))

    owner = "Product_Owner" if telemetry_role == "PO" else role
    key = args.session_key or SESSION_KEYS.get(kind) or ROLE_SESSION_KEYS.get(owner)
    if telemetry_role == "PO":
        key = args.session_key or "po_session"
    waiting = entry is not None and entry["session_id"] == PENDING
    if entry is None:
        session_id = args.session_id
        if session_id is None and mode != "orchestrator_inline":
            session_id = PENDING
        entry = {"run": run, "story": story, "stage": stage, "role": role, "telemetry_role": telemetry_role,
                 "kind": kind, "session_mode": mode, "session_key": key, "session_id": session_id,
                 "boundary": start_boundary(pipeline, mode, args.session_id), "started_at": stamp(utc_now()),
                 "ended": False, "late": late, "order": time.time_ns()}
    elif entry["session_id"] is None and entry["session_mode"] != "orchestrator_inline":
        entry["session_id"] = args.session_id or PENDING
    write_json(path, entry)
    if kind != "sprint":
        pipeline.add_expected(entry)
    sessions = [(entry["session_key"], entry["session_id"] or "inline")] if entry["session_key"] else []
    pipeline.write_state(entry, stage_number, sessions)
    if waiting:
        raise PendingWorker("a worker may already exist for stage " + stage
                            + "; record its handle with `session`, or `session --no-worker` after confirming none")
    return entry


def start_boundary(pipeline, mode, session_id):
    transcript = transcript_of(pipeline, session_id)
    if mode != "same_session_resume" or transcript is None:
        return None
    try:
        return telemetry.capture_boundary(transcript, pipeline.provider, session_id)
    except telemetry.TelemetryError as error:
        print("stage_transition: start boundary unavailable: " + str(error), file=sys.stderr)
        return None


def load_entry(pipeline):
    args = pipeline.args
    role, _ = resolve_role(args)
    if role == "Product_Owner" and not pipeline.ledger_path(args.run, args.story, args.stage, role).is_file():
        role = "Orchestrator"
    path = pipeline.ledger_path(args.run, args.story, args.stage, role)
    if not path.is_file():
        raise Blocked("stage {} was never started".format(args.stage))
    return path, json.loads(path.read_text(encoding="utf-8"))


def record_session(pipeline):
    args = pipeline.args
    path, entry = load_entry(pipeline)
    if bool(args.session_id) == args.no_worker:
        raise Blocked("session needs exactly one of --session-id and --no-worker")
    if entry["session_id"] not in (PENDING, None, args.session_id):
        raise Blocked("stage already has another session")
    entry["session_id"] = None if args.no_worker else args.session_id
    write_json(path, entry)
    if entry["session_key"]:
        pipeline.write_state(entry, sessions=[(entry["session_key"], entry["session_id"] or "")])
    return entry


def row_time(row, field):
    return parse_stamp(row[field]) if row and row[field] else None


def stage_times(pipeline, entry, status):
    """Times come from the transcript, else this command's own clock, else they are unavailable.

    The story total spans the story instead of the moment of its own calls.
    """
    if entry["kind"] == "total":
        return pipeline.story_span(entry["story"])
    if entry.get("late"):
        return None, None
    times = transcript_times(pipeline, entry)
    if times:
        return times
    interrupted = status == "interrupted"
    return parse_stamp(entry["started_at"]), None if interrupted else utc_now()


def transcript_times(pipeline, entry):
    transcript = transcript_of(pipeline, entry["session_id"])
    boundary = entry["boundary"]
    if transcript is None or entry["session_mode"] == "same_session_resume" and boundary is None:
        return None
    moments = []
    try:
        data = transcript.read_bytes()[boundary["offset"] if boundary else 0:]
        for line in data.decode("utf-8").splitlines():
            event = json.loads(line) if line.strip() else {}
            # Attachment events copy the parent's earlier timestamps into a worker transcript.
            if event.get("type") in ("user", "assistant") and isinstance(event.get("timestamp"), str):
                moments.append(parse_stamp(event["timestamp"]))
    except (OSError, ValueError, AttributeError):
        return None
    return (min(moments), max(moments)) if moments else None


def stage_usage(pipeline, entry, status):
    """Measured cumulative usage, or None when the transcript cannot prove it."""
    transcript = transcript_of(pipeline, entry["session_id"])
    if transcript is None:
        return None
    try:
        if entry["session_mode"] != "same_session_resume":
            return telemetry.extract_transcript_usage(transcript)
        if entry["boundary"] is None or status == "interrupted":
            return None
        end_boundary = telemetry.capture_boundary(transcript, pipeline.provider, entry["session_id"])
        return telemetry.extract_bounded_usage(transcript, entry["boundary"], end_boundary,
                                               pipeline.provider, entry["session_id"])
    except telemetry.TelemetryError as error:
        print("stage_transition: usage unavailable: " + str(error), file=sys.stderr)
        return None


def write_row(pipeline, entry):
    args = pipeline.args
    if pipeline.has_row(entry):
        return
    if not args.model:
        raise Blocked("end needs --model")
    started, ended = stage_times(pipeline, entry, args.status)
    usage = None if entry["session_mode"] == "orchestrator_inline" else stage_usage(pipeline, entry, args.status)
    metadata = {"run_id": entry["run"], "story_id": entry["story"], "role": entry["telemetry_role"],
                "stage": entry["stage"], "session_mode": entry["session_mode"], "model": args.model,
                "started_at": stamp(started) if started else None, "ended_at": stamp(ended) if ended else None,
                "duration_ms": int((ended - started).total_seconds() * 1000) if started and ended else None,
                "completion_status": args.status, "notes": args.notes}
    if args.session_final_tokens is not None:
        metadata["session_final_tokens"] = args.session_final_tokens
    source = "raw_transcript" if usage else "harness_report" if args.session_final_tokens is not None else "unavailable"
    telemetry.write_record(telemetry.build_record(metadata, source, usage), pipeline.rows_path(entry["run"]), append=True)


def write_retro(pipeline, entry):
    """Keep the worker's own record; write clean only when the worker reported clean."""
    identity = pipeline.identity(entry)
    path = retro.record_path(pipeline.root, identity)
    if path.is_file() and retro.load_record(path)["state"] != "unknown":
        return
    retro.write_record(pipeline.root, identity, "clean" if pipeline.args.retro == "clean" else "unknown")


def end(pipeline):
    args = pipeline.args
    path, entry = load_entry(pipeline)
    if args.status is None:
        raise Blocked("end needs --status")
    if entry["session_id"] == PENDING:
        raise PendingWorker("record the session with `session` before ending the stage")
    if entry["kind"] == "total":
        pipeline.require_closure_row(entry["story"])
    write_row(pipeline, entry)
    if entry["kind"] != "sprint":
        write_retro(pipeline, entry)
    entry["ended"] = True
    write_json(path, entry)
    pipeline.write_state(entry)
    if args.status == "completed":
        pipeline.require_status(args.story, KINDS[entry["kind"]][1], "after the stage")
    if entry["kind"] == "total":
        errors, warnings = pipeline.problems(args.run, args.story)
        require_clear(errors + pipeline.closing_rows(args.story), warnings)
    return entry


def resume_report(pipeline, story):
    args = pipeline.args
    pending = [entry["stage"] for entry in pipeline.ledger(args.run, story) if entry["session_id"] == PENDING]
    report = {"pending": pending, "stale_stage": None}
    text = pipeline.state_text(story)
    current = re.search(r"^\*\*Stage:\*\*\s*(\d+)", text or "", re.M)
    if current:
        label = pipeline.status(story)
        expected = LABEL_STAGES.get(label)
        if expected and int(current[1]) < expected:
            report["stale_stage"] = {"state": int(current[1]), "label": label, "continue_at": expected}
    print(json.dumps(report, sort_keys=True))
    if pending:
        raise PendingWorker("PENDING session: " + ", ".join(pending))
    if report["stale_stage"]:
        raise Blocked("stale Stage: continue at Stage " + str(report["stale_stage"]["continue_at"]))


def check(pipeline):
    args = pipeline.args
    gate = args.gate
    if gate in ("resume", "next-story", "closure") and not args.story:
        raise Blocked("this gate needs --story")
    if gate == "resume":
        resume_report(pipeline, args.story)
        return None
    if gate == "next-story":
        require_clear(pipeline.previous_story_problems(args.story))
        return {"gate": gate, "status": "clear"}
    stories = [args.story] if args.story else sorted(
        {entry["story"] for entry in pipeline.ledger(args.run) if STORY_ID.fullmatch(entry["story"])})
    errors, warnings = [], []
    for story in stories:
        found, noted = pipeline.problems(args.run, story, skip_closing=gate == "closure")
        errors += found
        warnings += noted
        entries = pipeline.ledger(args.run, story)
        reached = any(entry["kind"] == "closure" for entry in entries)
        if gate == "final" and any(entry["kind"] != "refine" for entry in entries):
            if reached or pipeline.status(story) == "done":
                errors += pipeline.closing_rows(story)
    require_clear(errors, warnings)
    return {"gate": gate, "status": "clear", "stories": stories}


def parse_arguments(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("start", "session", "end", "check"))
    parser.add_argument("--target", default=".")
    parser.add_argument("--provider", required=True, choices=sorted(retro.PROVIDERS))
    parser.add_argument("--runtime-root", required=True)
    parser.add_argument("--run", required=True)
    parser.add_argument("--story", help="ST-XXXXXX, or sprint-N for a sprint-level stage")
    parser.add_argument("--stage")
    parser.add_argument("--role")
    parser.add_argument("--kind", choices=sorted(KINDS))
    parser.add_argument("--mode", choices=("github", "strict"), default="github")
    parser.add_argument("--story-file", help="strict mode: the story file holding **Status:**")
    parser.add_argument("--repo")
    parser.add_argument("--issue", type=int, help="github mode, when the issue number differs from the story ID")
    parser.add_argument("--state-file")
    parser.add_argument("--session-key")
    parser.add_argument("--session-id")
    parser.add_argument("--session-mode", choices=sorted(telemetry.ALLOWED_SESSION_MODES))
    parser.add_argument("--no-worker", action="store_true")
    parser.add_argument("--status", choices=sorted(telemetry.ALLOWED_COMPLETION_STATUSES))
    parser.add_argument("--model")
    parser.add_argument("--retro", choices=("clean", "required"), help="exactly what the worker reported")
    parser.add_argument("--session-final-tokens", type=int)
    parser.add_argument("--notes", default="")
    parser.add_argument("--gate", choices=("resume", "next-story", "closure", "final"), default="final")
    return parser.parse_args(argv)


def validate_names(args):
    if not NAME.fullmatch(args.run):
        raise Blocked("invalid run identity")
    if args.story and not (STORY_ID.fullmatch(args.story) or SPRINT_ID.fullmatch(args.story)):
        raise Blocked("invalid story identity")
    if args.command != "check":
        if not (args.story and args.stage and args.role):
            raise Blocked(args.command + " needs --story, --stage and --role")
        if not NAME.fullmatch(args.stage):
            raise Blocked("invalid stage name")


def main(argv=None):
    args = parse_arguments(argv)
    commands = {"start": start, "session": record_session, "end": end, "check": check}
    try:
        validate_names(args)
        result = commands[args.command](Pipeline(args))
    except Blocked as error:
        print("stage_transition: blocked: " + str(error), file=sys.stderr)
        return error.code
    except (ValueError, OSError) as error:
        print("stage_transition: blocked: " + str(error), file=sys.stderr)
        return 2
    if result is not None:
        print(json.dumps({key: value for key, value in result.items() if key != "boundary"}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
