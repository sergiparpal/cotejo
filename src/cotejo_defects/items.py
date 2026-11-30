"""The items of the first classification (docs/defects-real-sessions.md §4, and §5, steps 1 and 2).

An item is one delivery turn with its follow-up: what the person says next about it. The follow-up is the
message that opens the next turn of the same session. When the delivery turn is the session's last turn,
it is the first message of the next session in the same repository: the session, among those kept, whose
first message from the person comes first after this session's last event. A delivery turn with neither
has no item.

The sessions are read with the estimate's code, as the tag estimate-tools-v1 froze it, and the same two
kinds of session are left out: those not started by a person, and those where an end-of-turn hook fed
back to the agent.
"""

from __future__ import annotations

import json
import random
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from cotejo_estimate.packets import fence, session_summary, stamp
from cotejo_estimate.timeline import Analysis, Turn, analyze
from cotejo_estimate.transcript import load_session

from . import SEED

BATCH_SIZE = 40  # items per batch of the first classification; a session's items stay together
LABELS = {"reported problem", "no problem", "unclear"}
GOES_ON = {"reported problem", "unclear"}  # the labels whose items get a packet (§5, step 2)


@dataclass
class Item:
    item_id: str
    analysis: Analysis
    turn: Turn
    follow_up: str
    source: str  # next-turn or next-session
    follow_session: str
    follow_turn: int
    follow_time: datetime | None

    @property
    def files(self) -> list[str]:
        """The repository's files that the turn changed; a name that is only blanks, from a misread command, is left out."""
        return sorted({change.rel for change in self.turn.changes if change.rel.strip()})

    def meta(self) -> dict[str, Any]:
        session = self.analysis.session
        return {"item": self.item_id, "session": session.session_id, "project": session.project,
                "root": self.analysis.root, "turn": self.turn.index, "turn_start": stamp(self.turn.start),
                "files": self.files, "source": self.source, "follow_session": self.follow_session,
                "follow_turn": self.follow_turn, "follow_time": stamp(self.follow_time)}


def read_corpus(corpus: Path, check_git: bool = True) -> list[Analysis]:
    paths = sorted((corpus / "projects").glob("*/*.jsonl"))
    if not paths:
        raise FileNotFoundError(f"no transcripts under {corpus / 'projects'}")
    return [analyze(load_session(path), check_git=check_git) for path in paths]


def last_time(analysis: Analysis) -> datetime | None:
    times = [event.time for event in analysis.session.events if event.time]
    return max(times) if times else None


def next_session(analysis: Analysis, siblings: list[Analysis]) -> Analysis | None:
    """The session of the same repository whose first message from the person comes first after this one ends."""
    end = last_time(analysis)
    if end is None:
        return None
    later = [other for other in siblings
             if other is not analysis and other.turns and other.turns[0].start is not None
             and other.turns[0].start > end]
    return min(later, key=lambda other: (other.turns[0].start, other.session.session_id), default=None)


def find(analyses: list[Analysis]) -> list[Item]:
    kept = [analysis for analysis in analyses if not analysis.excluded]
    by_root: dict[str, list[Analysis]] = {}
    for analysis in kept:
        by_root.setdefault(analysis.root, []).append(analysis)
    found: list[tuple[Analysis, Turn, str, str, str, int, datetime | None]] = []
    for analysis in kept:
        for position, turn in enumerate(analysis.turns):
            if not turn.delivery:
                continue
            if position + 1 < len(analysis.turns):
                after = analysis.turns[position + 1]
                found.append((analysis, turn, after.prompt, "next-turn", analysis.session.session_id, after.index,
                              after.start))
                continue
            follow = next_session(analysis, by_root.get(analysis.root, []))
            if follow is not None:
                first = follow.turns[0]
                found.append((analysis, turn, first.prompt, "next-session", follow.session.session_id, first.index,
                              first.start))
    found.sort(key=lambda entry: (entry[0].session.project, entry[0].session.session_id, entry[1].index))
    random.Random(SEED).shuffle(found)
    return [Item(f"I{number:04d}", *entry) for number, entry in enumerate(found, 1)]


def render(item: Item) -> str:
    turn = item.turn
    analysis = item.analysis
    where = (f"the message that opens turn {item.follow_turn} of the same session, at {stamp(item.follow_time)}"
             if item.source == "next-turn" else
             f"the first message of the next session in the same repository, `{item.follow_session}`, at "
             f"{stamp(item.follow_time)}")
    out = [f"# Item {item.item_id}", "",
           f"- Session `{analysis.session.session_id}`: delivery turn {turn.index} of {len(analysis.turns)} turns, "
           f"opened at {stamp(turn.start)}",
           f"- The follow-up is {where}", "",
           f"## The person's message that opened turn {turn.index}", "", fence(turn.prompt.strip() or "(empty)"), "",
           f"## The agent's last message of turn {turn.index}", "", fence(turn.last_message.strip() or "(no message)"),
           "", f"## The files that turn {turn.index} changed", ""]
    out += [f"- `{rel}`" for rel in item.files]
    out += ["", "## The follow-up", "", fence(item.follow_up.strip() or "(empty)"), ""]
    return "\n".join(out)


def batches(metas: list[dict[str, Any]], size: int, key: str) -> list[list[str]]:
    """Groups of ids for the classifying subagents, by session, in the order of each session's first id."""
    by_session: dict[str, list[str]] = {}
    for meta in sorted(metas, key=lambda meta: meta[key]):
        by_session.setdefault(meta["session"], []).append(meta[key])
    groups: list[list[str]] = []
    current: list[str] = []
    for ids in sorted(by_session.values(), key=lambda ids: ids[0]):
        while len(ids) > size:  # a session larger than a batch takes batches of its own
            if current:
                groups.append(current)
                current = []
            groups.append(ids[:size])
            ids = ids[size:]
        if len(current) + len(ids) > size:
            groups.append(current)
            current = []
        current += ids
    if current:
        groups.append(current)
    return groups


def check_label(meta: dict[str, Any], data: object) -> list[str]:
    """What is wrong with one item's label, as messages; empty if nothing is."""
    if not isinstance(data, dict):
        return ["the file does not hold a JSON object"]
    problems: list[str] = []
    if set(data) != {"item", "label", "reason"}:
        problems.append(f"its keys are {sorted(data)}, not item, label and reason")
    if data.get("item") != meta["item"]:
        problems.append(f"it names item {data.get('item')!r}")
    if data.get("label") not in LABELS:
        problems.append(f"its label {data.get('label')!r} is not reported problem, no problem or unclear")
    if not isinstance(data.get("reason"), str) or not str(data.get("reason")).strip():
        problems.append("its reason is empty")
    return problems


def load_metas(out: Path) -> list[dict[str, Any]]:
    return json.loads((out / "items.json").read_text(encoding="utf-8"))


def load_labels(out: Path, metas: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Every item's label.json, checked; a missing or invalid one stops everything that follows."""
    found: dict[str, dict[str, Any]] = {}
    problems: list[str] = []
    for meta in metas:
        path = out / "items" / meta["item"] / "label.json"
        if not path.is_file():
            problems.append(f"{meta['item']}: no label.json")
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except ValueError as error:
            problems.append(f"{meta['item']}: not JSON ({error})")
            continue
        problems += [f"{meta['item']}: {problem}" for problem in check_label(meta, data)]
        found[meta["item"]] = data
    if problems:
        raise ValueError("the first classification is not complete or not valid:\n" + "\n".join(problems))
    return found


def write(out: Path, analyses: list[Analysis]) -> dict[str, Any]:
    folder = out / "items"
    folder.mkdir(parents=True, exist_ok=False)
    items = find(analyses)
    metas: list[dict[str, Any]] = []
    by_session: dict[str, list[str]] = {}
    for item in items:
        place = folder / item.item_id
        place.mkdir()
        (place / "item.md").write_text(render(item), encoding="utf-8")
        meta = item.meta()
        (place / "item.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
        metas.append(meta)
        by_session.setdefault(item.analysis.session.session_id, []).append(item.item_id)
    sessions = [session_summary(analysis, by_session.get(analysis.session.session_id, [])) for analysis in analyses]
    for summary in sessions:
        summary["items"] = summary.pop("packets")
    (out / "sessions.json").write_text(json.dumps(sessions, indent=1) + "\n", encoding="utf-8")
    (out / "items.json").write_text(json.dumps(metas, indent=1) + "\n", encoding="utf-8")
    groups = batches(metas, BATCH_SIZE, "item")
    (out / "batches-first.json").write_text(json.dumps(groups, indent=1) + "\n", encoding="utf-8")
    kept = [item for item in sessions if not item["excluded"]]
    return {"sessions": len(sessions), "excluded": len(sessions) - len(kept),
            "delivery_turns": sum(len(item["delivery_turns"]) for item in kept), "items": len(metas),
            "next_session": sum(1 for meta in metas if meta["source"] == "next-session"), "batches": len(groups)}
