"""Write one packet per item that the first classification sends on (§6, step 3).

A packet is the defects study's packet, built by that study's code, with one more section, so that c6a's
activation can be judged: the person's earlier messages in the session, the ones that opened the turns
before the delivery turn, each after the agent's message that it answers, and last the agent's message that
the delivery turn's opening message answers (§5: a message that answers a proposal of the agent asks for
what it accepts). Each message has a cap, the agent's kept from its end, and so do all of them together.
When they do not fit, the latest are kept and the packet says how many of the person's messages were left
out.
"""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any

from cotejo_defects import packets as defects_packets
from cotejo_defects.items import batches
from cotejo_estimate.packets import cap, fence, stamp
from cotejo_estimate.timeline import Analysis

from . import EARLIER_MESSAGE_CAP, EARLIER_TOTAL_CAP, SEED
from .items import GOES_ON, answered, load_labels, load_metas

BATCH_SIZE = defects_packets.BATCH_SIZE


def selected(out: Path) -> list[dict[str, Any]]:
    """The items whose label sends them on, in a fixed order, with their packet ids."""
    metas = load_metas(out)
    labels = load_labels(out, metas)
    chosen = [meta for meta in metas if labels[meta["item"]]["label"] in GOES_ON]
    chosen.sort(key=lambda meta: (meta["project"], meta["session"], meta["turn"]))
    random.Random(SEED + 1).shuffle(chosen)
    return [{**meta, "packet": f"P{number:03d}"} for number, meta in enumerate(chosen, 1)]


def earlier(analysis: Analysis, turn_index: int) -> tuple[list[str], int, int]:
    """The section of earlier messages, how many of the person's it shows and how many it leaves out."""
    before = [turn for turn in analysis.turns if turn.index < turn_index]
    out = [f"## The person's earlier messages in the session, with the agent's messages they answer, "
           f"before turn {turn_index}", ""]
    if not before:
        return out + ["None: the delivery turn is the session's first.", ""], 0, 0
    last = answered(analysis, turn_index) or "(no message)"
    left = EARLIER_TOTAL_CAP - len(last)
    kept: list[tuple[int, str, str | None, str]] = []
    for turn in reversed(before):
        text = cap(turn.prompt.strip(), EARLIER_MESSAGE_CAP) or "(empty)"
        agent = answered(analysis, turn.index)
        size = len(text) + len(agent or "")
        if size > left:
            break
        kept.append((turn.index, stamp(turn.start), agent, text))
        left -= size
    kept.reverse()
    missing = len(before) - len(kept)
    if missing:
        out += [f"[The {missing} earliest of the {len(before)} earlier messages of the person, and the agent's "
                "messages they answer, are left out for space. The session's transcript, in the copy of the "
                "corpus, holds them.]", ""]
    for index, moment, agent, text in kept:
        if agent is not None:
            out += [f"### The agent's last message before turn {index}", "", fence(agent), ""]
        out += [f"### The message that opened turn {index} · {moment}", "", fence(text), ""]
    out += [f"### The agent's last message before turn {turn_index}, which the item's opening message may answer",
            "", fence(last), ""]
    return out, len(kept), missing


def build(meta: dict[str, Any], by_session: dict[str, Analysis], others: list[str],
          check_git: bool = True) -> tuple[str, str, dict[str, Any]]:
    text, uncut, packet_meta = defects_packets.build(meta, by_session, others, check_git)
    section, shown, missing = earlier(by_session[meta["session"]], meta["turn"])
    marker = f"\n## Delivery turn {meta['turn']}\n"
    if text.count(marker) != 1:
        raise ValueError(f"packet {meta['packet']}: the section of the delivery turn was not found once")
    text = text.replace(marker, "\n" + "\n".join(section) + marker, 1)
    packet_meta.update({"earlier_messages": shown, "earlier_left_out": missing})
    return text, uncut, packet_meta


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
