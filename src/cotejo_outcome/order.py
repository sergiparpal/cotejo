"""Check the second classification, then fix the order of the task owner's check and its sheet (§6, step 6).

A classification is the defects study's, with c6a among the cards and three more answers: the kind of the
observation that c6a would have made, the observation itself or why none follows from the requests, and
whether a request-blind run would have shown the defect.

Packets that the classification says hold the same defect form one group, and a group is one row, as in the
defects study: its answers are the most open ones among its packets, and it names every card that any of
them names. Its request-blind answer is yes if any of its packets says so, then unclear, then no, so that
the record never credits c6a with a catch that one of its packets gives to the request-blind run. A group is
a candidate of a card when it is an escaped defect, or unclear, beyond the baseline, or unclear on it, and
names the card. The check holds four parts:

1. c6a: every candidate of c6a, in random order;
2. card: for each card of the catalog with at least Q_THRESHOLD candidates, from the most down, its
   candidates not yet listed, in random order;
3. not-c6a: up to NOT_C6A_DRAW groups drawn at random from the escaped defects, or unclear ones, that do
   not name c6a and are not yet listed;
4. no-problem: NO_PROBLEM_DRAW items drawn at random from those that the first classification labeled no
   problem, each with its observable label.

Every draw uses the seed, so the order can be rebuilt.
"""

from __future__ import annotations

import csv
import json
import random
from pathlib import Path
from typing import Any

from cotejo_defects import catalog as cat
from cotejo_defects import order as defects_order
from cotejo_defects.order import OPEN, candidates, load_packets

from . import C6A, NO_PROBLEM_DRAW, NOT_C6A_DRAW, Q_THRESHOLD, SEED
from . import cards as known_cards
from .items import load_labels, load_metas

__all__ = ["BLIND", "BLIND_JOIN", "COLUMNS", "FIXED", "KEYS", "KINDS", "build_order", "candidates",
           "check_classification", "groups", "load_classifications", "load_packets", "write"]

NEW_KEYS = {"observation_kind", "observation", "request_blind"}
KEYS = defects_order.KEYS | NEW_KEYS
KINDS = {"command", "page", "api", "document", "external state", "none"}
BLIND = {"yes", "no", "unclear"}
BLIND_JOIN = ("yes", "unclear", "no", "n/a")  # a group's request-blind answer: the first that any packet gives
COLUMNS = ["review_id", "part", "card", "packet", "item", "group", "classified_cards", "classified_defect",
           "classified_beyond", "classified_observable", "defect", "beyond", "cards", "observable", "same_as",
           "minutes", "notes"]
FIXED = ["part", "card", "packet", "item", "group", "classified_cards", "classified_defect", "classified_beyond",
         "classified_observable"]


def check_classification(meta: dict[str, Any], data: object, cards: dict[str, cat.Card]) -> list[str]:
    """What is wrong with one packet's classification, as messages; empty if nothing is."""
    if not isinstance(data, dict):
        return ["the file does not hold a JSON object"]
    if set(data) != KEYS:
        return [f"its keys are {sorted(data)}, not {', '.join(sorted(KEYS))}"]
    problems = defects_order.check_classification(
        meta, {key: value for key, value in data.items() if key not in NEW_KEYS}, cards)
    kind, observation, blind = data["observation_kind"], data["observation"], data["request_blind"]
    if not isinstance(observation, str):
        return problems + ["observation is not a string"]
    if data["escaped_defect"] == "no":
        if kind != "n/a" or observation.strip():
            problems.append("it holds no escaped defect, but answers c6a's observation")
        if blind != "n/a":
            problems.append("it holds no escaped defect, but answers the request-blind run")
        return problems
    if kind not in KINDS:
        problems.append(f"observation_kind {kind!r} is not one of {sorted(KINDS)}")
    if not observation.strip():
        problems.append("its observation is empty")
    named = isinstance(data["cards"], list) and any(isinstance(item, dict) and item.get("id") == C6A
                                                    for item in data["cards"])
    if named and kind == "none":
        problems.append("it names c6a, but says that no observation follows from the requests")
    if blind not in BLIND:
        problems.append(f"request_blind {blind!r} is not yes, no or unclear")
    return problems


def load_classifications(out: Path, metas: list[dict[str, Any]],
                         cards: dict[str, cat.Card] | None = None) -> dict[str, dict[str, Any]]:
    cards = known_cards.load() if cards is None else cards
    found: dict[str, dict[str, Any]] = {}
    problems: list[str] = []
    for meta in metas:
        path = out / "packets" / meta["packet"] / "classification.json"
        if not path.is_file():
            problems.append(f"{meta['packet']}: no classification.json")
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except ValueError as error:
            problems.append(f"{meta['packet']}: not JSON ({error})")
            continue
        problems += [f"{meta['packet']}: {problem}" for problem in check_classification(meta, data, cards)]
        found[meta["packet"]] = data
    if problems:
        raise ValueError("the second classification is not complete or not valid:\n" + "\n".join(problems))
    return found


def groups(metas: list[dict[str, Any]], classes: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """The defects study's groups, each with the observation of the packet that names c6a, if one does, and the
    most open request-blind answer of its packets."""
    found = defects_order.groups(metas, classes)
    for group in found:
        answers = [classes[packet] for packet in group["packets"]]
        chosen = (next((data for data in answers if any(item["id"] == C6A for item in data["cards"])), None)
                  or next((data for data in answers if data["observation_kind"] not in ("none", "n/a")), None)
                  or answers[0])
        group["observation_kind"] = chosen["observation_kind"]
        group["observation"] = chosen["observation"]
        given = [data["request_blind"] for data in answers]
        group["request_blind"] = next((value for value in BLIND_JOIN if value in given), given[0])
    return found


def build_order(found: list[dict[str, Any]], labels: dict[str, dict[str, Any]]) -> list[dict[str, str]]:
    by_card = candidates(found)
    by_packet = {group["packet"]: group for group in found}
    shuffle = random.Random(SEED + 2)
    rows: list[dict[str, str]] = []
    listed: set[str] = set()

    def row(part: str, card: str, group: dict[str, Any]) -> dict[str, str]:
        return {"part": part, "card": card, "packet": group["packet"], "item": group["item"],
                "group": ";".join(group["packets"][1:]), "classified_cards": ";".join(group["cards"]),
                "classified_defect": group["escaped_defect"], "classified_beyond": group["beyond_baseline"],
                "classified_observable": ""}

    mine = sorted(by_card.get(C6A, []))
    shuffle.shuffle(mine)
    for packet in mine:
        rows.append(row("c6a", C6A, by_packet[packet]))
        listed.add(packet)
    leading = sorted((card for card, packets in by_card.items() if card != C6A and len(packets) >= Q_THRESHOLD),
                     key=lambda card: (-len(by_card[card]), card))
    for card in leading:
        mine = sorted(packet for packet in by_card[card] if packet not in listed)
        shuffle.shuffle(mine)
        for packet in mine:
            rows.append(row("card", card, by_packet[packet]))
            listed.add(packet)
    others = sorted(group["packet"] for group in found
                    if group["escaped_defect"] in OPEN and C6A not in group["cards"] and group["packet"] not in listed)
    for packet in random.Random(SEED + 3).sample(others, min(NOT_C6A_DRAW, len(others))):
        rows.append(row("not-c6a", "", by_packet[packet]))
    quiet = sorted(item for item, label in labels.items() if label["label"] == "no problem")
    for item in random.Random(SEED + 4).sample(quiet, min(NO_PROBLEM_DRAW, len(quiet))):
        rows.append({"part": "no-problem", "card": "", "packet": "", "item": item, "group": "",
                     "classified_cards": "", "classified_defect": "", "classified_beyond": "",
                     "classified_observable": labels[item]["observable"]})
    for number, entry in enumerate(rows, 1):
        entry["review_id"] = f"R{number:03d}"
        entry.update({"defect": "", "beyond": "", "cards": "", "observable": "", "same_as": "", "minutes": "",
                      "notes": ""})
    return rows


def write(out: Path) -> dict[str, Any]:
    metas = load_packets(out)
    classes = load_classifications(out, metas)
    labels = load_labels(out, load_metas(out))
    found = groups(metas, classes)
    rows = build_order(found, labels)
    review = out / "review"
    review.mkdir(exist_ok=True)
    sheet = review / "check.csv"
    if sheet.exists():
        raise FileExistsError(f"{sheet} exists: the order is fixed once, and the sheet may hold answers")
    (review / "groups.json").write_text(json.dumps(found, indent=1) + "\n", encoding="utf-8")
    (review / "order.json").write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8")
    with open(sheet, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    by_card = candidates(found)
    parts = {part: sum(1 for row in rows if row["part"] == part) for part in ("c6a", "card", "not-c6a", "no-problem")}
    return {"rows": len(rows), "parts": parts, "c6a_candidates": len(by_card.get(C6A, [])),
            "leading": {card: len(packets) for card, packets in sorted(by_card.items(), key=lambda pair: -len(pair[1]))
                        if card != C6A and len(packets) >= Q_THRESHOLD}}
