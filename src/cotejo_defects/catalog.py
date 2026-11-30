"""The cards of CATALOG.md: their ids, titles, families, classes and text.

A card's class comes from the catalog's index by class, and the card's own "Class" line must agree with
it. The classification names cards by id and class, and the review page shows the text of the cards that
its rows name.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

CATALOG = Path(__file__).resolve().parents[2] / "CATALOG.md"
CLASSES = {"Verdict, at closure": "verdict at closure", "Verdict, before the action": "verdict before the action",
           "Counterexample": "counterexample", "Indication": "indication"}
CARD_HEADING = re.compile(r"^### (?P<id>c\d[a-z]) · (?P<title>.+)$")
FAMILY_HEADING = re.compile(r"^## \d\. (?P<name>.+)$")
INDEX_ROW = re.compile(r"^\| (?P<label>[^|]+?) \| \d+ \| (?P<cards>.+) \|$")
ID_LINK = re.compile(r"\[(c\d[a-z])\]\(#\1\)")
CLASS_LINE = re.compile(r"^- \*\*Class\.\*\* (?P<label>[^.]+)\.")


@dataclass(frozen=True)
class Card:
    id: str
    title: str
    family: str
    cls: str  # verdict at closure, verdict before the action, counterexample or indication
    text: str  # the card's whole section in the catalog, in Markdown


def load(path: Path = CATALOG) -> dict[str, Card]:
    lines = path.read_text(encoding="utf-8").splitlines()
    classes: dict[str, str] = {}
    in_index = False
    for line in lines:
        if line.startswith("## Index by class"):
            in_index = True
            continue
        if in_index and line.startswith("## "):
            break
        row = INDEX_ROW.match(line) if in_index else None
        if row and row["label"] in CLASSES:
            for card_id in ID_LINK.findall(row["cards"]):
                classes[card_id] = CLASSES[row["label"]]
    cards: dict[str, Card] = {}
    problems: list[str] = []
    family = ""
    index = 0
    while index < len(lines):
        line = lines[index]
        heading = FAMILY_HEADING.match(line)
        if heading:
            family = heading["name"].strip()
        card = CARD_HEADING.match(line)
        if not card:
            index += 1
            continue
        end = index + 1
        while end < len(lines) and not lines[end].startswith(("<a id=", "## ", "### ")):
            end += 1
        body = [text for text in lines[index:end] if not text.startswith("[Back to the family index]")]
        own = next((match["label"] for match in map(CLASS_LINE.match, body) if match), "")
        card_id = card["id"]
        if card_id not in classes:
            problems.append(f"{card_id} is not in the index by class")
        elif CLASSES.get(own) != classes[card_id]:
            problems.append(f"{card_id}: its Class line says {own!r}, the index says {classes[card_id]!r}")
        cards[card_id] = Card(card_id, card["title"].strip(), family, classes.get(card_id, ""),
                              "\n".join(body).strip())
        index = end
    missing = sorted(set(classes) - set(cards))
    if missing:
        problems.append("in the index but without a card: " + ", ".join(missing))
    if problems:
        raise ValueError(f"{path} is not consistent:\n" + "\n".join(problems))
    return cards
