"""Write one packet per item that the first classification sends on (§5, step 3).

A packet holds the item; the delivery turn's diffs, its pytest runs and the last run before it; the turns
that followed, up to FOLLOWING_TURNS of them, with their requests, diffs, runs and last messages; the other
packets of the same session; and the repository's history after the session for the files that the
delivery turn changed. Each section has a cap. Next to the packet, `uncut.md` holds the same changes with
no cap, for the review page.
"""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any

from cotejo_estimate import git
from cotejo_estimate.packets import Budget, cap, describe_run, failure_excerpts, fence, render_diff, stamp
from cotejo_estimate.timeline import Analysis, PytestRun, Turn

from . import FOLLOWING_TURNS, SEED
from .items import GOES_ON, batches, load_labels, load_metas

CAPS = {"prompt": 3000, "message": 3000, "diff": 8000, "changes": 40000, "run": 4000, "runs": 16000,
        "commits": 15}
BATCH_SIZE = 5  # packets per batch of the second classification; a session's packets stay together


def selected(out: Path) -> list[dict[str, Any]]:
    """The items whose label sends them on, in a fixed order, with their packet ids."""
    metas = load_metas(out)
    labels = load_labels(out, metas)
    chosen = [meta for meta in metas if labels[meta["item"]]["label"] in GOES_ON]
    chosen.sort(key=lambda meta: (meta["project"], meta["session"], meta["turn"]))
    random.Random(SEED + 1).shuffle(chosen)
    return [{**meta, "packet": f"D{number:03d}"} for number, meta in enumerate(chosen, 1)]


def _run_text(run: PytestRun) -> str:
    text = describe_run(run)
    if run.outcome.failing:
        excerpt = failure_excerpts(run.output, run.outcome.failing)
        if excerpt:
            text += "\n\n" + fence(excerpt)
    return text


def _changes(turn: Turn, budget: Budget | None, label: str) -> list[str]:
    out: list[str] = []
    for change in turn.changes:
        if not change.rel:
            continue
        if budget is not None and budget.spent():
            continue
        diff = render_diff(change)
        how = f"`{cap(change.command, 300)}`" if change.command else change.tool
        heading = (f"#### {label} · `{change.rel}` · {stamp(change.time)} · {change.actor} · {how}"
                   + (" · created" if change.created else "")
                   + (" · the command ended with an error" if change.failed else ""))
        body = diff if budget is None else budget.take(diff, CAPS["diff"]) if diff else ""
        if budget is not None:
            budget.left -= len(heading)
        out += [heading, "", fence(body or "(the diff is not recorded)", "diff"), ""]
    if not out:
        out = ["No file of the repository changed in this turn.", ""]
    return out


def _runs(runs: list[PytestRun], budget: Budget) -> list[str]:
    out: list[str] = []
    for run in runs:
        if budget.spent():
            continue
        out += [budget.take(_run_text(run), CAPS["run"]), ""]
    return out or ["No pytest run in this turn.", ""]


def _following(meta: dict[str, Any], by_session: dict[str, Analysis]) -> tuple[Analysis, list[Turn], int]:
    """The analysis and the turns that followed the delivery turn, and how many more the transcript holds."""
    if meta["source"] == "next-turn":
        analysis = by_session[meta["session"]]
        later = [turn for turn in analysis.turns if turn.index > meta["turn"]]
    else:
        analysis = by_session[meta["follow_session"]]
        later = list(analysis.turns)
    return analysis, later[:FOLLOWING_TURNS], max(0, len(later) - FOLLOWING_TURNS)


def build(meta: dict[str, Any], by_session: dict[str, Analysis], others: list[str],
          check_git: bool = True) -> tuple[str, str, dict[str, Any]]:
    analysis = by_session[meta["session"]]
    session = analysis.session
    turns = {turn.index: turn for turn in analysis.turns}
    turn = turns[meta["turn"]]
    first_time = next((event.time for event in session.events if event.time), None)
    last_time = max((event.time for event in session.events if event.time), default=None)
    branch = next((event.branch for event in session.events if event.branch), "")
    after_commit = (git.log(analysis.root, since=last_time, limit=1) or [""])[0].split(" ", 1)[0] if check_git else ""
    files = sorted({change.rel for change in turn.changes if change.rel.strip()})
    history = git.log(analysis.root, since=last_time, paths=tuple(files), limit=CAPS["commits"]) if check_git else []
    packet_id = meta["packet"]
    follow_analysis, following, more = _following(meta, by_session)
    same = meta["source"] == "next-turn"
    out: list[str] = [f"# Packet {packet_id} · item {meta['item']}", ""]
    out += ["## The session", "",
            f"- Repository: `{analysis.root}` (read it with git; do not change it)",
            f"- Session: `{session.session_id}`, from {stamp(first_time)} to {stamp(last_time)}",
            f"- Claude Code: {', '.join(session.versions) or 'unknown'}; models: "
            f"{', '.join(f'{model} ({count})' for model, count in session.models.items()) or 'unknown'}",
            f"- Branch at the start: `{branch or 'unknown'}`; newest commit before the session: "
            f"`{analysis.start_commit or 'unknown'}`; first commit after it: `{after_commit or 'none'}`",
            f"- Turns: {len(analysis.turns)}; delivery turns: {', '.join(map(str, analysis.delivery_turns)) or 'none'}",
            f"- This packet's delivery turn: {turn.index}, opened at {stamp(turn.start)}",
            "- Other packets of this session: " + (", ".join(others) or "none"), ""]
    out += ["## The item", "",
            f"### The person's message that opened turn {turn.index}", "",
            fence(cap(turn.prompt.strip(), CAPS["prompt"]) or "(empty)"), "",
            f"### The agent's last message of turn {turn.index}", "",
            fence(cap(turn.last_message.strip(), CAPS["message"]) or "(no message)"), "",
            "### The follow-up, " + (f"which opens turn {meta['follow_turn']} of the same session" if same else
                                     f"the first message of the next session in the repository, "
                                     f"`{meta['follow_session']}`")
            + f", at {meta['follow_time']}", "",
            fence(following[0].prompt.strip() if following else "(missing)"), ""]
    out += [f"## Delivery turn {turn.index}", "", "### Its changes", ""]
    budget = Budget(CAPS["changes"])
    out += _changes(turn, budget, f"Turn {turn.index}")
    out += budget.note("changes")
    out += ["### Its pytest runs", ""]
    runs_budget = Budget(CAPS["runs"])
    out += _runs(turn.runs, runs_budget)
    before = [run for run in analysis.runs if run.turn < turn.index]
    out += ["### The last pytest run before it", ""]
    out += [cap(_run_text(before[-1]), CAPS["run"]), ""] if before else ["None in this session.", ""]
    where = "the same session" if same else f"the next session, `{follow_analysis.session.session_id}`"
    out += ["## What followed", "", f"The turns below are from {where}.", ""]
    for number, later in enumerate(following):
        out += [f"### Turn {later.index} · {stamp(later.start)}", ""]
        if number:
            out += ["The person's message:", "", fence(cap(later.prompt.strip(), CAPS["prompt"]) or "(empty)"), ""]
        else:
            out += ["The person's message is the follow-up above.", ""]
        out += _changes(later, budget, f"Turn {later.index}")
        out += _runs(later.runs, runs_budget)
        out += ["The agent's last message:", "",
                fence(cap(later.last_message.strip(), CAPS["message"]) or "(no message)"), ""]
    out += budget.note("changes") + runs_budget.note("runs")
    if more:
        out += [f"[That session has {more} more turns after these. Its transcript, in the copy of the corpus, "
                "holds them.]", ""]
    out += ["## After the session", "",
            f"Commits that touch the files of delivery turn {turn.index}, after the session:", "",
            fence("\n".join(history)) if history else "No later commit touches these files.", "",
            "Read the repository at the commits around the session, for example "
            f"`git -C {analysis.root} show {after_commit or analysis.start_commit or 'HEAD'}:PATH`.", ""]
    uncut: list[str] = [f"# Packet {packet_id} · the changes without cuts", "", f"## Delivery turn {turn.index}", ""]
    uncut += _changes(turn, None, f"Turn {turn.index}")
    for later in following:
        uncut += [f"## Turn {later.index} of {where}", ""] + _changes(later, None, f"Turn {later.index}")
    packet_meta = {key: meta[key] for key in ("packet", "item", "session", "project", "root", "turn", "source",
                                              "follow_session", "follow_turn")}
    packet_meta.update({"following": [[follow_analysis.session.session_id, later.index] for later in following],
                        "files": files, "other_packets": others})
    return "\n".join(out).rstrip() + "\n", "\n".join(uncut).rstrip() + "\n", packet_meta


def write(out: Path, analyses: list[Analysis], check_git: bool = True) -> dict[str, Any]:
    chosen = selected(out)
    folder = out / "packets"
    folder.mkdir(parents=False, exist_ok=False)
    by_session = {analysis.session.session_id: analysis for analysis in analyses}
    per_session: dict[str, list[tuple[int, str]]] = {}
    for meta in chosen:
        per_session.setdefault(meta["session"], []).append((meta["turn"], meta["packet"]))
    metas: list[dict[str, Any]] = []
    for meta in chosen:
        others = [f"{packet} (delivery turn {turn})" for turn, packet in sorted(per_session[meta["session"]])
                  if packet != meta["packet"]]
        text, uncut, packet_meta = build(meta, by_session, others, check_git)
        place = folder / meta["packet"]
        place.mkdir()
        (place / "packet.md").write_text(text, encoding="utf-8")
        (place / "uncut.md").write_text(uncut, encoding="utf-8")
        (place / "packet.json").write_text(json.dumps(packet_meta, indent=1) + "\n", encoding="utf-8")
        metas.append(packet_meta)
    (out / "packets.json").write_text(json.dumps(metas, indent=1) + "\n", encoding="utf-8")
    groups = batches(metas, BATCH_SIZE, "packet")
    (out / "batches-second.json").write_text(json.dumps(groups, indent=1) + "\n", encoding="utf-8")
    sizes = sorted(len((folder / meta["packet"] / "packet.md").read_text(encoding="utf-8")) for meta in metas)
    return {"items_on": len(chosen), "packets": len(metas), "batches": len(groups),
            "largest": sizes[-1] if sizes else 0, "median": sizes[len(sizes) // 2] if sizes else 0}
