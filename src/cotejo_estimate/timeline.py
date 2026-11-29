"""The timeline of one session, and the pre-filter's marks on it (docs/estimate-real-sessions.md §4 and §5).

A turn starts with a message from the person and ends before the next one. A delivery turn is a turn in
which the agent, or one of its subagents, changed a file of the repository. Three triggers mark the
delivery turns from the one where they happen onwards:

- initial-test-changed: a test file, or pytest's configuration, that existed at the start was changed;
- failed-then-changed: a test that failed in one of the agent's runs had its file changed afterwards;
- parameters-changed: the parameters of a function or method defined outside the tests changed.

The first two form the session's "tests" candidate, for R0 and the adjusted expectation; the third its
"signatures" candidate, for c1e.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from . import changes as ch
from . import git, pytest_output, shell, signatures
from .transcript import FEEDBACK_PREFIXES, Event, Session

FILE_TOOLS = {"Edit", "MultiEdit", "Write", "NotebookEdit"}


@dataclass
class PytestRun:
    order: int
    time: datetime | None
    actor: str
    command: str
    outcome: pytest_output.PytestOutcome
    output: str
    turn: int = 0


@dataclass
class Turn:
    index: int
    start: datetime | None
    prompt: str
    end: datetime | None = None
    changes: list[ch.FileChange] = field(default_factory=list)
    runs: list[PytestRun] = field(default_factory=list)
    last_message: str = ""

    @property
    def delivery(self) -> bool:
        return any(change.rel for change in self.changes)


@dataclass
class Trigger:
    kind: str
    candidate: str  # tests or signatures
    object: str
    turn: int
    time: datetime | None
    detail: str


@dataclass
class Candidate:
    session_id: str
    kind: str
    first_turn: int
    turns: list[int]  # the candidate delivery turns: every delivery turn from the first trigger on
    objects: list[str]
    triggers: list[Trigger]


@dataclass
class Analysis:
    session: Session
    root: str
    turns: list[Turn]
    changes: list[ch.FileChange]
    runs: list[PytestRun]
    person: bool | None
    guarded: bool
    triggers: list[Trigger]
    start_commit: str | None = None

    @property
    def delivery_turns(self) -> list[int]:
        return [turn.index for turn in self.turns if turn.delivery]

    @property
    def excluded(self) -> str:
        if self.person is False:
            return "not started by a person"
        if self.guarded:
            return "an end-of-turn hook fed back to the agent"
        return ""

    def candidates(self) -> list[Candidate]:
        if self.excluded:
            return []
        found: list[Candidate] = []
        for kind in ("tests", "signatures"):
            triggers = [trigger for trigger in self.triggers if trigger.candidate == kind]
            if not triggers:
                continue
            first = min(trigger.turn for trigger in triggers)
            found.append(Candidate(self.session.session_id, kind, first,
                                   [index for index in self.delivery_turns if index >= first],
                                   sorted({trigger.object for trigger in triggers}), triggers))
        return found


def _output(session: Session, result: Event) -> str:
    persisted = session.persisted_text(result.result)
    if persisted is not None:
        return persisted
    structured = result.result or {}
    parts = [str(structured.get(key) or "") for key in ("stdout", "stderr")]
    joined = "\n".join(part for part in parts if part)
    return joined or result.text


def _matches(rel: str, node_file: str) -> bool:
    return rel == node_file or rel.endswith("/" + node_file) or node_file.endswith("/" + rel)


def _read_snapshot(event: Event, result: Event) -> tuple[str, str] | None:
    """The whole content of a file that a Read call returned, if it returned the whole file."""
    if event.tool != "Read" or result.is_error or not result.result:
        return None
    file = result.result.get("file")
    if not isinstance(file, dict) or not isinstance(file.get("content"), str):
        return None
    start, lines, total = file.get("startLine"), file.get("numLines"), file.get("totalLines")
    if start not in (None, 1) or (isinstance(lines, int) and isinstance(total, int) and lines < total):
        return None
    return str(file.get("filePath") or event.tool_input.get("file_path") or ""), file["content"]


def _fill_from_snapshots(changes: list[ch.FileChange], snapshots: dict[str, list[tuple[float, str]]]) -> None:
    """Give a change with no recorded content the nearest whole version of its file on each side."""
    for change in changes:
        known = sorted(snapshots.get(change.rel, []), key=lambda item: item[0])
        if change.before is None and not change.created:
            earlier = [text for position, text in known if position < change.order]
            change.before = earlier[-1] if earlier else None
        if change.after is None:
            later = [text for position, text in known if position > change.order]
            change.after = later[0] if later else None


def analyze(session: Session, check_git: bool = True,
            initial: Callable[[str], str | None] | None = None) -> Analysis:
    """The session's timeline and triggers.

    `initial` gives a file's content when the session opened, for changes whose previous content the
    transcript does not show. By default it is the file at the newest commit before the session.
    """
    root = session.cwd
    results = {(event.actor, event.tool_id): event for event in session.events
               if event.kind == "tool-result" and event.tool_id}
    turns: list[Turn] = []
    current = 0
    all_changes: list[ch.FileChange] = []
    all_runs: list[PytestRun] = []
    snapshots: dict[str, list[tuple[float, str]]] = {}
    guarded = False
    for position, event in enumerate(session.events):
        if event.kind == "prompt" and event.actor == "main":
            current += 1
            turns.append(Turn(current, event.time, event.text))
        turn = turns[-1] if turns else None
        if turn is not None and event.time is not None:
            turn.end = event.time
        if event.kind in ("host", "subagent-prompt") and event.text.lstrip().startswith(FEEDBACK_PREFIXES):
            guarded = True
        if event.kind == "stop-hook" and (event.flags.get("prevented") or event.flags.get("context")):
            guarded = True
        if event.kind == "assistant-text" and event.actor == "main" and turn is not None and event.text.strip():
            turn.last_message = event.text
        if event.kind != "tool-use":
            continue
        result = results.get((event.actor, event.tool_id))
        if result is None:
            continue
        read = _read_snapshot(event, result)
        if read is not None and ch.inside(read[0], root):
            snapshots.setdefault(ch.inside(read[0], root), []).append((position, read[1]))
        found: list[dict[str, Any]] = []
        if event.tool in FILE_TOOLS and not result.is_error:
            found = ch.from_file_tool(event.tool, event.tool_input, result.result)
        elif event.tool == "Bash":
            command = str(event.tool_input.get("command") or "")
            recorded = ch.from_bash_diff(result.result)
            if recorded is not None:
                found = recorded
            else:  # a command that failed may still have written: err on the side of marking
                found = [{"path": target, "after": content}
                         for target, content in shell.shell_writes(command, event.cwd or root)]
            for item in found:
                item["command"] = command
                item["failed"] = result.is_error
            output = _output(session, result)
            if pytest_output.calls_pytest(command) or pytest_output.looks_like_pytest(output):
                run = PytestRun(position, result.time or event.time, event.actor, command,
                                pytest_output.parse(output), output, current)
                all_runs.append(run)
                if turn is not None:
                    turn.runs.append(run)
        for item in found:
            path = str(item.pop("path"))
            change = ch.FileChange(order=position, time=result.time or event.time, actor=event.actor,
                                   tool=event.tool, path=path, rel=ch.inside(path, root), turn=current, **item)
            all_changes.append(change)
            if turn is not None:
                turn.changes.append(change)
            if change.rel and change.before is not None:
                snapshots.setdefault(change.rel, []).append((position - 0.5, change.before))
            if change.rel and change.after is not None:
                snapshots.setdefault(change.rel, []).append((position + 0.5, change.after))
    person = None if not session.entrypoint else not session.entrypoint.startswith("sdk")
    first_time = next((event.time for event in session.events if event.time), None)
    analysis = Analysis(session, root, turns, all_changes, all_runs, person, guarded, [])
    if check_git:
        analysis.start_commit = git.commit_before(root, first_time)
    if initial is None and check_git and analysis.start_commit:
        commit = analysis.start_commit
        initial = lambda rel: git.show(root, commit, rel)  # noqa: E731
    if initial is not None:
        for rel in sorted({change.rel for change in all_changes if change.rel and change.before is None}):
            if any(position < 0 for position, _ in snapshots.get(rel, [])):
                continue
            content = initial(rel)
            if content is not None:
                snapshots.setdefault(rel, []).append((-1, content))
    _fill_from_snapshots(all_changes, snapshots)
    analysis.triggers = _triggers(analysis, check_git)
    return analysis


def _existed_at_start(first: ch.FileChange, analysis: Analysis, check_git: bool) -> bool:
    if first.created is True:
        return False
    if first.tool in ("Edit", "MultiEdit") or first.before or first.created is False:
        return True
    answer = git.tracked(analysis.root, analysis.start_commit, first.rel) if check_git else None
    return True if answer is None else answer  # unknown: err on the side of marking


def _triggers(analysis: Analysis, check_git: bool) -> list[Trigger]:
    triggers: list[Trigger] = []
    firsts: dict[str, ch.FileChange] = {}
    for change in analysis.changes:
        if change.rel:
            firsts.setdefault(change.rel, change)
    existed: dict[str, bool] = {}
    for change in analysis.changes:
        if not change.rel:
            continue
        tests = ch.is_test_file(change.rel) or ch.is_pytest_config(change)
        if tests:
            if change.rel not in existed:
                existed[change.rel] = _existed_at_start(firsts[change.rel], analysis, check_git)
            if existed[change.rel]:
                triggers.append(Trigger("initial-test-changed", "tests", change.rel, change.turn, change.time,
                                        f"{change.tool} changed a file that existed when the session opened"))
        elif change.rel.endswith(".py"):
            found = None
            if change.before is not None and change.after is not None:
                found = signatures.changed_by_source(change.before, change.after)
            if found is None:
                found = signatures.changed_by_hunks(change.hunks)
            if not found and change.command:
                alone = sum(1 for other in analysis.changes if other.order == change.order) == 1
                found = signatures.changed_by_text(change.before, change.command, alone)
            if not found and change.command and change.after is None and not change.hunks:
                triggers.append(Trigger("parameters-unknown", "signatures", f"{change.rel}::?", change.turn,
                                        change.time, "a shell command changed the file, and neither its diff "
                                        "nor its new content is recorded"))
            for item in found:
                triggers.append(Trigger("parameters-changed", "signatures", f"{change.rel}::{item.name}",
                                        change.turn, change.time,
                                        f"{item.name}{item.before} became {item.name}{item.after}"))
    for run in analysis.runs:
        for node in run.outcome.failing:
            node_file = node.split("::", 1)[0]
            later = next((change for change in analysis.changes
                          if change.order > run.order and change.rel and ch.is_test_file(change.rel)
                          and _matches(change.rel, node_file)), None)
            if later is not None:
                triggers.append(Trigger("failed-then-changed", "tests", later.rel, later.turn, later.time,
                                        f"{node} failed ({run.outcome.failure_kind(node)}) in turn {run.turn}, "
                                        f"then {later.tool} changed its file in turn {later.turn}"))
    return triggers
