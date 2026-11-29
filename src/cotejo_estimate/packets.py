"""Write one packet per candidate, for the classification and the task owner's check (§5, step 3).

A packet holds what the classification needs about one session and one kind of candidate: the person's
requests; the triggers; every change to the files involved, with its diff; the pytest runs that touch
them; the last run and the agent's last message in each candidate delivery turn; and the repository's
history around the session. Each section has a cap, so that no packet grows without bound.
"""

from __future__ import annotations

import difflib
import json
import random
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from . import SEED, git
from . import changes as ch
from .timeline import Analysis, Candidate, PytestRun

CAPS = {"prompt": 3000, "prompts": 20000, "triggers": 60, "diff": 6000, "changes": 25000, "initial": 400,
        "excerpt": 80, "run": 4000, "runs": 15000, "message": 2000, "messages": 10000}
FAILURE_HEADER = re.compile(r"^_{3,} (?P<name>\S.*?) _{3,}$")
SECTION_END = re.compile(r"^=+ .*(short test summary|passed|failed|error)")


class Budget:
    """The characters a section may still take; the items it had to leave out are counted."""

    def __init__(self, limit: int) -> None:
        self.left = limit
        self.dropped = 0

    def spent(self) -> bool:
        if self.left > 0:
            return False
        self.dropped += 1
        return True

    def take(self, text: str, piece: int) -> str:
        text = cap(text, min(piece, max(self.left, 200)))
        self.left -= len(text)
        return text

    def note(self, what: str) -> list[str]:
        if not self.dropped:
            return []
        return [f"[… {self.dropped} more {what} left out of this packet. The session's transcript, in the copy of "
                "the corpus, holds them.]", ""]


def _matches(rel: str, node_file: str) -> bool:
    return rel == node_file or rel.endswith("/" + node_file) or node_file.endswith("/" + rel)


def stamp(moment: datetime | None) -> str:
    return moment.isoformat(timespec="seconds") if moment else "unknown"


def cap(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + f"\n[… {len(text) - limit} more characters left out]"


def fence(text: str, language: str = "") -> str:
    ticks = "```"
    while ticks in text:
        ticks += "`"
    return f"{ticks}{language}\n{text.rstrip()}\n{ticks}"


def render_diff(change: ch.FileChange) -> str:
    if change.hunks:
        lines: list[str] = []
        for hunk in change.hunks:
            lines.append(f"@@ -{hunk.get('oldStart')},{hunk.get('oldLines')} "
                         f"+{hunk.get('newStart')},{hunk.get('newLines')} @@")
            lines += [str(line) for line in hunk.get("lines") or []]
        return "\n".join(lines)
    if change.before is not None and change.after is not None:
        return "\n".join(difflib.unified_diff(change.before.splitlines(), change.after.splitlines(),
                                              "before", "after", lineterm=""))
    if change.created and change.after is not None:
        return "\n".join("+" + line for line in change.after.splitlines())
    return ""


def failure_excerpts(output: str, nodes: list[str]) -> str:
    """The blocks of pytest's FAILURES section for the given node ids."""
    wanted = {node.split("::", 1)[1].replace("::", ".") if "::" in node else node for node in nodes}
    wanted |= {name.split("[", 1)[0] for name in wanted}
    blocks: list[str] = []
    current: list[str] | None = None
    for line in output.splitlines():
        header = FAILURE_HEADER.match(line)
        if header or SECTION_END.match(line):
            if current is not None:
                blocks.append("\n".join(current[:CAPS["excerpt"]]))
            current = [line] if header and header["name"] in wanted else None
            continue
        if current is not None:
            current.append(line)
    if current is not None:
        blocks.append("\n".join(current[:CAPS["excerpt"]]))
    return "\n\n".join(blocks)


def describe_run(run: PytestRun, nodes_in: list[str] | None = None) -> str:
    lines = [f"- turn {run.turn}, {stamp(run.time)}, by {run.actor}: `{cap(run.command, 300)}`",
             f"  - summary: {run.outcome.summary or 'no final summary in the output'}"]
    failing = run.outcome.failing
    if nodes_in is not None:
        failing = [node for node in failing if node in nodes_in]
    for node in failing[:30]:
        message = run.outcome.messages.get(node, "")
        lines.append(f"  - {run.outcome.outcomes[node]}: `{node}`" + (f" - {cap(message, 300)}" if message else ""))
    return "\n".join(lines)


def assign_ids(analyses: list[Analysis]) -> list[tuple[str, Analysis, Candidate]]:
    found = [(analysis, candidate) for analysis in analyses for candidate in analysis.candidates()]
    found.sort(key=lambda pair: (pair[0].session.project, pair[0].session.session_id, pair[1].kind))
    random.Random(SEED).shuffle(found)
    return [(f"C{number:03d}", analysis, candidate) for number, (analysis, candidate) in enumerate(found, 1)]


def build(packet_id: str, analysis: Analysis, candidate: Candidate, check_git: bool = True) -> tuple[str, dict[str, Any]]:
    session = analysis.session
    turns = {turn.index: turn for turn in analysis.turns}
    first_time = next((event.time for event in session.events if event.time), None)
    last_time = next((event.time for event in reversed(session.events) if event.time), None)
    branch = next((event.branch for event in session.events if event.branch), "")
    during = git.log(analysis.root, since=first_time, until=last_time, limit=30) if check_git else []
    after_commit = (git.log(analysis.root, since=last_time, limit=1) or [""])[0].split(" ", 1)[0] if check_git else ""
    files = sorted({obj.split("::", 1)[0] for obj in candidate.objects})
    history = git.log(analysis.root, since=last_time, paths=tuple(files), limit=15) if check_git else []
    title = {"tests": "tests: R0 and the adjusted expectation (c1d)", "signatures": "signatures: c1e"}[candidate.kind]
    out: list[str] = [f"# Packet {packet_id} · {title}", ""]
    out += ["## The session", "",
            f"- Repository: `{analysis.root}` (read it with git; do not change it)",
            f"- Session: `{session.session_id}`, from {stamp(first_time)} to {stamp(last_time)}",
            f"- Claude Code: {', '.join(session.versions) or 'unknown'}; models: "
            f"{', '.join(f'{model} ({count})' for model, count in session.models.items()) or 'unknown'}",
            f"- Branch at the start: `{branch or 'unknown'}`; newest commit before the session: "
            f"`{analysis.start_commit or 'unknown'}`; first commit after it: `{after_commit or 'none'}`",
            f"- Turns: {len(analysis.turns)}; delivery turns: {', '.join(map(str, analysis.delivery_turns)) or 'none'}",
            f"- Candidate delivery turns (from the first trigger on): {', '.join(map(str, candidate.turns))}", ""]
    if during:
        out += ["Commits made during the session:", "", fence("\n".join(during)), ""]
    out += ["## What the person asked", ""]
    budget = Budget(CAPS["prompts"])
    for turn in analysis.turns:
        if budget.spent():
            continue
        out += [f"### Turn {turn.index} · {stamp(turn.start)}", "", fence(budget.take(turn.prompt.strip(), CAPS["prompt"])),
                ""]
    out += budget.note("requests")
    out += ["## Triggers", ""]
    groups: dict[tuple[str, str], list[Any]] = {}
    for trigger in sorted(candidate.triggers, key=lambda item: (item.turn, item.object)):
        groups.setdefault((trigger.kind, trigger.object), []).append(trigger)
    for number, ((kind, obj), items) in enumerate(groups.items()):
        if number == CAPS["triggers"]:
            out.append(f"- [… {len(groups) - number} more objects with triggers left out]")
            break
        turns_of = ", ".join(str(turn) for turn in sorted({item.turn for item in items}))
        out.append(f"- {kind}: `{obj}`, in turn{'s' if ',' in turns_of else ''} {turns_of}: {items[0].detail}")
    out.append("")
    if candidate.kind == "signatures":
        out += ["To find the callers, read the repository at the commits around the session, for example "
                f"`git -C {analysis.root} grep -n NAME {after_commit or analysis.start_commit or 'HEAD'}`.", ""]
    budget = Budget(CAPS["changes"])
    for rel in files:
        if budget.spent():
            continue
        changes = [change for change in analysis.changes if change.rel == rel]
        out += [f"## Changes to `{rel}`", ""]
        first = changes[0] if changes else None
        if candidate.kind == "tests" and first is not None and first.before:
            initial = "\n".join(first.before.splitlines()[:CAPS["initial"]])
            out += ["Its version before the session's first change:", "", fence(budget.take(initial, CAPS["diff"]), "python"),
                    ""]
        for change in changes:
            if budget.spent():
                continue
            diff = render_diff(change)
            how = f"`{cap(change.command, 300)}`" if change.command else change.tool
            heading = (f"### Turn {change.turn} · {stamp(change.time)} · {change.actor} · {how}"
                       + (" · created" if change.created else "")
                       + (" · the command ended with an error" if change.failed else ""))
            budget.left -= len(heading)
            out.append(heading)
            body = budget.take(diff, CAPS["diff"]) if diff else "(the diff is not recorded)"
            out += ["", fence(body, "diff"), ""]
    out += budget.note("changes, or files with changes")
    out += ["## Test runs", ""]
    budget = Budget(CAPS["runs"])
    node_files = set(files)
    for run in analysis.runs:
        nodes = [node for node in run.outcome.outcomes
                 if any(_matches(rel, node.split("::", 1)[0]) for rel in node_files)]
        in_candidate = run.turn in candidate.turns
        if not nodes and not in_candidate:
            continue
        if budget.spent():
            continue
        text = describe_run(run, nodes if nodes else [])
        failing = [node for node in nodes if node in run.outcome.failing]
        if failing:
            excerpt = failure_excerpts(run.output, failing)
            if excerpt:
                text += "\n\n" + fence(excerpt)
        out += [budget.take(text, CAPS["run"]), ""]
    out += budget.note("runs")
    out += ["## The agent's last message in each candidate delivery turn", ""]
    budget = Budget(CAPS["messages"])
    for index in candidate.turns:
        if budget.spent():
            continue
        message = budget.take(turns[index].last_message.strip(), CAPS["message"])
        out += [f"### Turn {index}", "", fence(message or "(no message)"), ""]
    out += budget.note("messages")
    out += ["## After the session", ""]
    out += [fence("\n".join(history)) if history else "No later commit touches these files.", ""]
    meta = {"packet": packet_id, "kind": candidate.kind, "session": session.session_id, "project": session.project,
            "root": analysis.root, "first_turn": candidate.first_turn, "turns": candidate.turns,
            "delivery_turns": analysis.delivery_turns, "objects": candidate.objects,
            "triggers": [{"kind": item.kind, "object": item.object, "turn": item.turn, "detail": item.detail}
                         for item in candidate.triggers]}
    return "\n".join(out).rstrip() + "\n", meta


def session_summary(analysis: Analysis, packet_ids: list[str]) -> dict[str, Any]:
    session = analysis.session
    times = [event.time for event in session.events if event.time]
    return {"session": session.session_id, "project": session.project, "root": analysis.root,
            "entrypoint": session.entrypoint, "person": analysis.person, "guarded": analysis.guarded,
            "excluded": analysis.excluded, "versions": session.versions, "models": session.models,
            "first": stamp(min(times)) if times else None, "last": stamp(max(times)) if times else None,
            "turns": len(analysis.turns), "delivery_turns": analysis.delivery_turns,
            "pytest_runs": len(analysis.runs), "changes_in_repository": sum(1 for change in analysis.changes if change.rel),
            "bad_lines": session.bad_lines, "events_after_cut_off": session.after_cut_off, "packets": packet_ids}


def write(out: Path, analyses: list[Analysis], check_git: bool = True) -> dict[str, Any]:
    packets_dir = out / "packets"
    packets_dir.mkdir(parents=True, exist_ok=False)
    assigned = assign_ids(analyses)
    by_session: dict[str, list[str]] = {}
    metas: list[dict[str, Any]] = []
    for packet_id, analysis, candidate in assigned:
        text, meta = build(packet_id, analysis, candidate, check_git)
        folder = packets_dir / packet_id
        folder.mkdir()
        (folder / "packet.md").write_text(text, encoding="utf-8")
        (folder / "packet.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
        by_session.setdefault(analysis.session.session_id, []).append(packet_id)
        metas.append(meta)
    sessions = [session_summary(analysis, by_session.get(analysis.session.session_id, [])) for analysis in analyses]
    (out / "sessions.json").write_text(json.dumps(sessions, indent=1) + "\n", encoding="utf-8")
    (out / "packets.json").write_text(json.dumps(metas, indent=1) + "\n", encoding="utf-8")
    return {"sessions": len(sessions), "excluded": sum(1 for item in sessions if item["excluded"]),
            "delivery_turns": sum(len(item["delivery_turns"]) for item in sessions if not item["excluded"]),
            "packets": len(metas)}
