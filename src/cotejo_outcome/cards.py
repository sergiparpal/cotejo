"""The cards that a classification may name: the 60 of CATALOG.md and c6a, whose card is in §3 of the document.

The catalog's cards are read with the defects study's code. c6a's card is read from the adopted document,
so that the prompts and the page cannot drift from it. Its class must be the counterexample that §3 gives.
"""

from __future__ import annotations

import re
from pathlib import Path

from cotejo_defects import catalog

from . import C6A

DOCUMENT = Path(__file__).resolve().parents[2] / "docs" / "observed-outcome-later-sessions.md"
FAMILY = "Proposed, outside the catalog"


def section(document: Path = DOCUMENT) -> str:
    """§3 of the document, whole: why c6a is outside the catalog, its card and the nearest cards."""
    text = document.read_text(encoding="utf-8")
    start = text.index("## 3. The card")
    end = text.index("\n## 4.", start)
    return text[start:end].strip()


def c6a(document: Path = DOCUMENT) -> catalog.Card:
    text = section(document)
    heading = re.search(rf"^### {C6A} · (?P<title>.+)$", text, re.M)
    if heading is None:
        raise ValueError(f"{document}: §3 has no heading for {C6A}")
    body = text[heading.start():].strip()
    own = next((match["label"] for match in map(catalog.CLASS_LINE.match, body.splitlines()) if match), "")
    if catalog.CLASSES.get(own) != "counterexample":
        raise ValueError(f"{document}: {C6A}'s Class line says {own!r}, not Counterexample")
    return catalog.Card(C6A, heading["title"].strip(), FAMILY, "counterexample", body)


def load(document: Path = DOCUMENT, path: Path = catalog.CATALOG) -> dict[str, catalog.Card]:
    cards = catalog.load(path)
    if C6A in cards:
        raise ValueError(f"{path} already holds a card {C6A}")
    cards[C6A] = c6a(document)
    return cards
