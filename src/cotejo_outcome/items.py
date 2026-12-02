"""The items of the first classification (docs/observed-outcome-later-sessions.md §6, steps 1 and 2).

As in the defects study: one item per delivery turn with a follow-up, built by that study's code, from the
sessions as the estimate's code reads them, leaving out the same two kinds of session. Three things differ.
The sessions are read up to this corpus's cut-off, the one that the copy recorded, not the estimate's. Each
item also shows the agent's last message before the turn, which the opening message may answer, since a
message that answers a proposal of the agent asks for what it accepts (§5). And each label also says
whether the turn's opening message asks for an observable outcome.
"""

from __future__ import annotations

import json
import random
from datetime import datetime
from pathlib import Path
from typing import Any

from cotejo_defects.items import BATCH_SIZE, GOES_ON, LABELS, Item, batches, next_session
from cotejo_defects.items import render as defects_render
from cotejo_estimate.packets import fence, session_summary
from cotejo_estimate.timeline import Analysis, Turn, analyze
from cotejo_estimate.transcript import load_session

from . import AGENT_MESSAGE_CAP, PREVIOUS_CUT_OFF, SEED
from .corpus import cut_off_of

__all__ = ["BATCH_SIZE", "GOES_ON", "LABELS", "OBSERVABLE", "Item", "answered", "check_label", "find", "load_labels",
           "load_metas", "read_corpus", "render", "tail", "write"]

OBSERVABLE = {"yes", "no", "unclear"}


def tail(text: str, limit: int) -> str:
    """The end of a message, where a proposal or a question usually is."""
    if len(text) <= limit:
        return text
    return f"[… the first {len(text) - limit} characters are left out]\n" + text[-limit:]


def answered(analysis: Analysis, turn_index: int) -> str | None:
    """The agent's last message before the turn, capped from its end; None for a session's first turn."""
    position = next(number for number, turn in enumerate(analysis.turns) if turn.index == turn_index)
    if position == 0:
        return None
    return tail(analysis.turns[position - 1].last_message.strip(), AGENT_MESSAGE_CAP) or "(no message)"


def render(item: Item) -> str:
    """The defects study's item, with the agent's message that the opening message may answer before it."""
    text = defects_render(item)
    index = item.turn.index
    marker = f"\n## The person's message that opened turn {index}\n"
    if text.count(marker) != 1:
        raise ValueError(f"item {item.item_id}: the opening message was not found once")
    message = answered(item.analysis, index)
    section = [f"## The agent's last message before turn {index}, which the opening message may answer", "",
               f"None: turn {index} is the session's first." if message is None else fence(message), ""]
    return text.replace(marker, "\n" + "\n".join(section) + marker, 1)


def read_corpus(corpus: Path, check_git: bool = True) -> list[Analysis]:
    """Every session of the copy, read up to its cut-off; each must start after the estimate's cut-off."""
    cut_off = cut_off_of(corpus)
    paths = sorted((corpus / "projects").glob("*/*.jsonl"))
    if not paths:
        raise FileNotFoundError(f"no transcripts under {corpus / 'projects'}")
    analyses = [analyze(load_session(path, cut_off), check_git=check_git) for path in paths]
    early = [analysis.session.session_id for analysis in analyses
             if (first := next((event.time for event in analysis.session.events if event.time), None)) is not None
             and first <= PREVIOUS_CUT_OFF]
    if early:
        raise ValueError("these sessions start before the estimate's cut-off, so they are not in this corpus: "
                         + ", ".join(early))
    return analyses


def find(analyses: list[Analysis]) -> list[Item]:
    """The defects study's items, with this study's seed for their ids."""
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


def check_label(meta: dict[str, Any], data: object) -> list[str]:
    """What is wrong with one item's label, as messages; empty if nothing is."""
    if not isinstance(data, dict):
        return ["the file does not hold a JSON object"]
    problems: list[str] = []
    if set(data) != {"item", "label", "observable", "reason"}:
        problems.append(f"its keys are {sorted(data)}, not item, label, observable and reason")
    if data.get("item") != meta["item"]:
        problems.append(f"it names item {data.get('item')!r}")
    if data.get("label") not in LABELS:
        problems.append(f"its label {data.get('label')!r} is not reported problem, no problem or unclear")
    if data.get("observable") not in OBSERVABLE:
        problems.append(f"its observable {data.get('observable')!r} is not yes, no or unclear")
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
    found = find(analyses)
    metas: list[dict[str, Any]] = []
    by_session: dict[str, list[str]] = {}
    for item in found:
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
    kept = [summary for summary in sessions if not summary["excluded"]]
    return {"sessions": len(sessions), "excluded": len(sessions) - len(kept),
            "delivery_turns": sum(len(summary["delivery_turns"]) for summary in kept), "items": len(metas),
            "next_session": sum(1 for meta in metas if meta["source"] == "next-session"), "batches": len(groups)}
