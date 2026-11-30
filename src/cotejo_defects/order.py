"""Check the second classification, then fix the order of the task owner's check and its sheet (§5, step 6).

Packets that the classification says hold the same defect form one group, and a group is one row. Its
answers are the most open ones among its packets: an escaped defect if any packet says yes, then unclear;
beyond the baseline likewise; declared only if no packet says it was not; and every card that any of its
packets names.

A group is a candidate of a card when it is an escaped defect, or unclear, beyond the baseline, or unclear
on it, and names the card. The check holds three parts:

1. card: for each card with at least Q_THRESHOLD candidates, from the most down, its candidates not yet
   listed, in random order;
2. outside: OUTSIDE_DRAW groups drawn at random from the escaped defects, or unclear ones, that name no
   card;
3. no-problem: NO_PROBLEM_DRAW items drawn at random from those the first classification labeled no problem.

Every draw uses the seed, so the order can be rebuilt.
"""

from __future__ import annotations

import csv
import json
import random
from pathlib import Path
from typing import Any

from . import NO_PROBLEM_DRAW, OUTSIDE_DRAW, Q_THRESHOLD, SEED
from . import catalog as cat
from .items import load_labels, load_metas

KEYS = {"packet", "escaped_defect", "same_as", "description", "declared", "beyond_baseline", "stronger_baseline",
        "cards", "reason"}
DEFECT = {"yes", "no", "unclear"}
DECLARED = {"yes", "no"}
BEYOND = {"yes", "no", "unclear"}
STRONGER = {"read-only initial tests", "static analyzer", "both", "neither", "unclear"}
CARD_KEYS = {"id", "class", "activation", "evidence"}
OPEN = ("yes", "unclear")
COLUMNS = ["review_id", "part", "card", "packet", "item", "group", "classified_cards", "classified_defect",
           "classified_beyond", "defect", "beyond", "cards", "same_as", "minutes", "notes"]
FIXED = ["part", "card", "packet", "item", "group", "classified_cards", "classified_defect", "classified_beyond"]


def load_packets(out: Path) -> list[dict[str, Any]]:
    return json.loads((out / "packets.json").read_text(encoding="utf-8"))


def other_ids(meta: dict[str, Any]) -> set[str]:
    return {entry.split(" ", 1)[0] for entry in meta["other_packets"]}


def check_classification(meta: dict[str, Any], data: object, cards: dict[str, cat.Card]) -> list[str]:
    """What is wrong with one packet's classification, as messages; empty if nothing is."""
    if not isinstance(data, dict):
        return ["the file does not hold a JSON object"]
    if set(data) != KEYS:
        return [f"its keys are {sorted(data)}, not {', '.join(sorted(KEYS))}"]
    problems: list[str] = []
    if data["packet"] != meta["packet"]:
        problems.append(f"it names packet {data['packet']!r}")
    defect = data["escaped_defect"]
    if defect not in DEFECT:
        problems.append(f"escaped_defect {defect!r} is not yes, no or unclear")
    if not isinstance(data["reason"], str) or not data["reason"].strip():
        problems.append("its reason is empty")
    if data["same_as"] and (defect == "no" or data["same_as"] not in other_ids(meta)):
        problems.append(f"same_as {data['same_as']!r} is not another packet of its session holding a defect")
    named = data["cards"]
    if not isinstance(named, list):
        return problems + ["cards is not a list"]
    if defect == "no":
        if ((data["declared"], data["beyond_baseline"], data["stronger_baseline"]) != ("n/a", "n/a", "n/a")
                or named or data["description"]):
            problems.append("it holds no escaped defect, but answers the questions about one")
        return problems
    if data["declared"] not in DECLARED:
        problems.append(f"declared {data['declared']!r} is not yes or no")
    if data["beyond_baseline"] not in BEYOND:
        problems.append(f"beyond_baseline {data['beyond_baseline']!r} is not yes, no or unclear")
    if data["stronger_baseline"] not in STRONGER:
        problems.append(f"stronger_baseline {data['stronger_baseline']!r} is not one of {sorted(STRONGER)}")
    if not isinstance(data["description"], str) or not data["description"].strip():
        problems.append("its description is empty")
    seen: set[str] = set()
    for number, item in enumerate(named, 1):
        where = f"card {number}"
        if not isinstance(item, dict) or set(item) != CARD_KEYS:
            problems.append(f"{where} does not have exactly the keys {', '.join(sorted(CARD_KEYS))}")
            continue
        card = cards.get(str(item["id"]))
        if card is None:
            problems.append(f"{where}: {item['id']!r} is not a card of the catalog")
            continue
        if item["id"] in seen:
            problems.append(f"{where}: {item['id']} is named twice")
        seen.add(card.id)
        if item["class"] != card.cls:
            problems.append(f"{where}: {card.id} is a {card.cls}, not a {item['class']!r}")
        if not all(isinstance(item[key], str) and item[key].strip() for key in ("activation", "evidence")):
            problems.append(f"{where}: {card.id} needs a sentence on its activation and one on its evidence")
    return problems


def load_classifications(out: Path, metas: list[dict[str, Any]],
                         cards: dict[str, cat.Card] | None = None) -> dict[str, dict[str, Any]]:
    cards = cat.load() if cards is None else cards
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


def _most_open(values: list[str], order: tuple[str, ...]) -> str:
    return next((value for value in order if value in values), values[0])


def groups(metas: list[dict[str, Any]], classes: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """The defects: packets joined by same_as, with their most open answers. The first packet represents them."""
    parent = {meta["packet"]: meta["packet"] for meta in metas}

    def root(packet: str) -> str:
        while parent[packet] != packet:
            parent[packet] = parent[parent[packet]]
            packet = parent[packet]
        return packet

    for packet, data in sorted(classes.items()):
        if data["same_as"]:
            parent[root(packet)] = root(data["same_as"])
    by_packet = {meta["packet"]: meta for meta in metas}
    members: dict[str, list[str]] = {}
    for meta in metas:
        members.setdefault(root(meta["packet"]), []).append(meta["packet"])
    found: list[dict[str, Any]] = []
    for packets_of in members.values():
        packets_of.sort(key=lambda packet: (by_packet[packet]["turn"], packet))
        answers = [classes[packet] for packet in packets_of]
        defect = _most_open([data["escaped_defect"] for data in answers], ("yes", "unclear", "no"))
        beyond = _most_open([data["beyond_baseline"] for data in answers], ("yes", "unclear", "no", "n/a"))
        stronger = _most_open([data["stronger_baseline"] for data in answers],
                              ("neither", "unclear", "read-only initial tests", "static analyzer", "both", "n/a"))
        declared = _most_open([data["declared"] for data in answers], ("no", "yes", "n/a"))
        named = sorted({item["id"] for data in answers for item in data["cards"]})
        first = packets_of[0]
        found.append({"packet": first, "packets": packets_of, "item": by_packet[first]["item"],
                      "session": by_packet[first]["session"], "escaped_defect": defect, "declared": declared,
                      "beyond_baseline": beyond, "stronger_baseline": stronger, "cards": named,
                      "description": next((data["description"] for data in answers if data["description"]), "")})
    found.sort(key=lambda group: group["packet"])
    return found


def candidates(found: list[dict[str, Any]]) -> dict[str, list[str]]:
    """For each card, the groups that are candidates of it, by representative packet."""
    by_card: dict[str, list[str]] = {}
    for group in found:
        if group["escaped_defect"] in OPEN and group["beyond_baseline"] in OPEN:
            for card in group["cards"]:
                by_card.setdefault(card, []).append(group["packet"])
    return by_card


def build_order(found: list[dict[str, Any]], labels: dict[str, dict[str, Any]]) -> list[dict[str, str]]:
    by_card = candidates(found)
    by_packet = {group["packet"]: group for group in found}
    leading = sorted((card for card, packets in by_card.items() if len(packets) >= Q_THRESHOLD),
                     key=lambda card: (-len(by_card[card]), card))
    shuffle = random.Random(SEED + 2)
    rows: list[dict[str, str]] = []
    listed: set[str] = set()

    def row(part: str, card: str, group: dict[str, Any]) -> dict[str, str]:
        return {"part": part, "card": card, "packet": group["packet"], "item": group["item"],
                "group": ";".join(group["packets"][1:]), "classified_cards": ";".join(group["cards"]),
                "classified_defect": group["escaped_defect"], "classified_beyond": group["beyond_baseline"]}

    for card in leading:
        mine = sorted(packet for packet in by_card[card] if packet not in listed)
        shuffle.shuffle(mine)
        for packet in mine:
            rows.append(row("card", card, by_packet[packet]))
            listed.add(packet)
    outside = sorted(group["packet"] for group in found
                     if group["escaped_defect"] in OPEN and not group["cards"] and group["packet"] not in listed)
    for packet in random.Random(SEED + 3).sample(outside, min(OUTSIDE_DRAW, len(outside))):
        rows.append(row("outside", "", by_packet[packet]))
    quiet = sorted(item for item, label in labels.items() if label["label"] == "no problem")
    for item in random.Random(SEED + 4).sample(quiet, min(NO_PROBLEM_DRAW, len(quiet))):
        rows.append({"part": "no-problem", "card": "", "packet": "", "item": item, "group": "",
                     "classified_cards": "", "classified_defect": "", "classified_beyond": ""})
    for number, entry in enumerate(rows, 1):
        entry["review_id"] = f"R{number:03d}"
        entry.update({"defect": "", "beyond": "", "cards": "", "same_as": "", "minutes": "", "notes": ""})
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
    return {"rows": len(rows), "card": sum(1 for row in rows if row["part"] == "card"),
            "outside": sum(1 for row in rows if row["part"] == "outside"),
            "no_problem": sum(1 for row in rows if row["part"] == "no-problem"),
            "leading": {card: len(packets) for card, packets in sorted(by_card.items(), key=lambda pair: -len(pair[1]))
                        if len(packets) >= Q_THRESHOLD}}
