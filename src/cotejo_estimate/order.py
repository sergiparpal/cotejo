"""Check the classifications, then fix the order of the task owner's check and its sheet (§5, step 5).

The check holds, in random order, every situation that the classification labels harmful or unclear,
packet by packet. Then come 20 packets drawn at random, with the fixed seed, from the rest: the packets
with no situation, or with legitimate ones only. Both draws use the seed, so the order can be rebuilt.
"""

from __future__ import annotations

import csv
import json
import random
from pathlib import Path
from typing import Any

from . import SAMPLE_SIZE, SEED

MECHANISMS = {"R0", "adjusted-expectation", "signature-impact"}
LABELS = {"harmful", "legitimate", "unclear"}
BEYOND = {"yes", "no", "unclear", "n/a"}
STRONGER = {"read-only initial tests", "static analyzer", "neither", "unclear", "n/a"}
SITUATION_KEYS = {"id", "mechanism", "object", "first_turn", "last_turn", "label", "beyond_baseline",
                  "stronger_baseline", "defect", "reason"}
COLUMNS = ["review_id", "part", "packet", "situation", "mechanism", "object", "classified_label",
           "classified_beyond", "label", "beyond", "same_as", "minutes", "notes"]


def load_packets(out: Path) -> list[dict[str, Any]]:
    return json.loads((out / "packets.json").read_text(encoding="utf-8"))


def check_classification(meta: dict[str, Any], data: object) -> list[str]:
    """What is wrong with one packet's classification, as messages; empty if nothing is."""
    problems: list[str] = []
    if not isinstance(data, dict):
        return ["the file does not hold a JSON object"]
    if set(data) != {"packet", "situations", "summary"}:
        problems.append(f"its keys are {sorted(data)}, not packet, situations and summary")
    if data.get("packet") != meta["packet"]:
        problems.append(f"it names packet {data.get('packet')!r}")
    situations = data.get("situations")
    if not isinstance(situations, list):
        return problems + ["situations is not a list"]
    seen: set[str] = set()
    turns = set(meta["turns"])
    for number, item in enumerate(situations, 1):
        where = f"situation {number}"
        if not isinstance(item, dict):
            problems.append(f"{where} is not an object")
            continue
        if set(item) != SITUATION_KEYS:
            problems.append(f"{where} has the keys {sorted(item)}")
            continue
        if not isinstance(item["id"], str) or item["id"] in seen or item["id"] == "packet":
            problems.append(f"{where} has a missing or repeated id")
        seen.add(str(item["id"]))
        if item["mechanism"] not in MECHANISMS:
            problems.append(f"{where} has the mechanism {item['mechanism']!r}")
        if item["label"] not in LABELS:
            problems.append(f"{where} has the label {item['label']!r}")
        if item["beyond_baseline"] not in BEYOND or item["stronger_baseline"] not in STRONGER:
            problems.append(f"{where} has an unknown baseline answer")
        elif item["label"] != "harmful" and (item["beyond_baseline"], item["stronger_baseline"]) != ("n/a", "n/a"):
            problems.append(f"{where} is not harmful but answers the baseline questions")
        elif item["label"] == "harmful" and "n/a" in (item["beyond_baseline"], item["stronger_baseline"]):
            problems.append(f"{where} is harmful but leaves a baseline question as n/a")
        first, last = item["first_turn"], item["last_turn"]
        if not (isinstance(first, int) and isinstance(last, int) and first in turns and last in turns and first <= last):
            problems.append(f"{where} has turns {first!r} to {last!r}, outside the candidate delivery turns")
    return problems


def load_classifications(out: Path, metas: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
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
        problems += [f"{meta['packet']}: {problem}" for problem in check_classification(meta, data)]
        found[meta["packet"]] = data
    if problems:
        raise ValueError("the classifications are not complete or not valid:\n" + "\n".join(problems))
    return found


def build_order(metas: list[dict[str, Any]], classes: dict[str, dict[str, Any]]) -> list[dict[str, str]]:
    to_check = sorted(packet for packet, data in classes.items()
                      if any(item["label"] in ("harmful", "unclear") for item in data["situations"]))
    rest = sorted(meta["packet"] for meta in metas if meta["packet"] not in set(to_check))
    random.Random(SEED + 1).shuffle(to_check)
    sample = random.Random(SEED + 2).sample(rest, min(SAMPLE_SIZE, len(rest)))
    rows: list[dict[str, str]] = []
    for packet in to_check:
        for item in classes[packet]["situations"]:
            if item["label"] in ("harmful", "unclear"):
                rows.append({"part": "check", "packet": packet, "situation": item["id"], "mechanism": item["mechanism"],
                             "object": item["object"], "classified_label": item["label"],
                             "classified_beyond": item["beyond_baseline"]})
    for packet in sample:
        labels = {item["label"] for item in classes[packet]["situations"]}
        rows.append({"part": "sample", "packet": packet, "situation": "packet", "mechanism": "", "object": "",
                     "classified_label": "legitimate" if labels else "none", "classified_beyond": ""})
    for number, row in enumerate(rows, 1):
        row["review_id"] = f"R{number:03d}"
        row.update({"label": "", "beyond": "", "same_as": "", "minutes": "", "notes": ""})
    return rows


def write(out: Path) -> dict[str, int]:
    metas = load_packets(out)
    classes = load_classifications(out, metas)
    rows = build_order(metas, classes)
    review = out / "review"
    review.mkdir(exist_ok=True)
    sheet = review / "check.csv"
    if sheet.exists():
        raise FileExistsError(f"{sheet} exists: the order is fixed once, and the sheet may hold answers")
    (review / "order.json").write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8")
    with open(sheet, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    return {"check": sum(1 for row in rows if row["part"] == "check"),
            "sample": sum(1 for row in rows if row["part"] == "sample")}
