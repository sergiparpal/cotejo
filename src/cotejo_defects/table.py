"""The rules of §6 and the figures that §6 reports, from the task owner's sheet and the classifications.

The sheet is read strictly: an unknown answer or card, a number that is not one, a changed fixed column, a
missing or repeated row, or a sheet that is not comma-separated UTF-8 stops the table and names the rows at
fault.

Q counts, for each card, the defects that the task owner confirms as escaped and beyond the baseline and
for which they confirm the card. Rows that the task owner joins with same_as are one defect. A card can
still reach the threshold while its confirmed defects and its candidates not yet checked add up to it.
"""

from __future__ import annotations

import csv
import io
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from . import Q_THRESHOLD, TIME_CAP_MINUTES
from . import catalog as cat
from .items import load_labels, load_metas
from .order import COLUMNS, FIXED, candidates, load_packets

ANSWERS = {"", "yes", "no", "unclear"}


def read_sheet(path: Path, order: list[dict[str, str]], cards: dict[str, cat.Card]) -> list[dict[str, str]]:
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise ValueError(f"{path} is not UTF-8: {error}") from None
    rows = list(csv.reader(io.StringIO(text, newline="")))
    if not rows or rows[0] != COLUMNS:
        raise ValueError(f"{path}: the header must be {','.join(COLUMNS)}; a sheet separated by ';' is refused")
    expected = {row["review_id"]: row for row in order}
    problems: list[str] = []
    found: dict[str, dict[str, str]] = {}
    for line, values in enumerate(rows[1:], 2):
        if not values:
            continue
        if len(values) != len(COLUMNS):
            problems.append(f"line {line}: {len(values)} cells, not {len(COLUMNS)}")
            continue
        row = dict(zip(COLUMNS, values))
        rid = row["review_id"]
        if rid not in expected or rid in found:
            problems.append(f"line {line}: unknown or repeated review_id {rid!r}")
            continue
        if any(row[key] != expected[rid][key] for key in FIXED):
            problems.append(f"line {line}: a fixed column differs from the order")
        for key in ("defect", "beyond"):
            if row[key] not in ANSWERS:
                problems.append(f"line {line}: {key} {row[key]!r} is not yes, no or unclear")
        if row["defect"] == "yes" and not row["beyond"]:
            problems.append(f"line {line}: an escaped defect needs an answer in beyond")
        named = [card.strip() for card in row["cards"].split(";") if card.strip()]
        unknown = [card for card in named if card not in cards]
        if unknown:
            problems.append(f"line {line}: {', '.join(unknown)} {'is' if len(unknown) == 1 else 'are'} not a card")
        row["cards"] = ";".join(sorted(set(named)))
        if row["same_as"] and (row["same_as"] not in expected or row["same_as"] == rid):
            problems.append(f"line {line}: same_as {row['same_as']!r} is not another review_id")
        minutes = row["minutes"].replace(",", ".")
        if minutes:
            try:
                float(minutes)
            except ValueError:
                problems.append(f"line {line}: minutes {row['minutes']!r} is not a number")
        row["minutes"] = minutes
        found[rid] = row
    missing = sorted(set(expected) - set(found))
    if missing:
        problems.append("rows missing: " + ", ".join(missing))
    if problems:
        raise ValueError(f"{path} cannot be read as it is:\n" + "\n".join(problems))
    return [found[row["review_id"]] for row in order]


def confirmed(rows: list[dict[str, str]], keep: Callable[[dict[str, str]], bool] = lambda row: True) -> dict[str, int]:
    """Q of each card: the defects confirmed escaped and beyond the baseline, joining same_as, with the card confirmed."""
    parent = {row["review_id"]: row["review_id"] for row in rows}

    def root(item: str) -> str:
        while parent[item] != item:
            parent[item] = parent[parent[item]]
            item = parent[item]
        return item

    for row in rows:
        if row["same_as"]:
            parent[root(row["review_id"])] = root(row["same_as"])
    by_defect: dict[str, set[str]] = {}
    for row in rows:
        if row["defect"] == "yes" and row["beyond"] == "yes" and keep(row):
            by_defect.setdefault(root(row["review_id"]), set()).update(card for card in row["cards"].split(";") if card)
    q: dict[str, int] = {}
    for named in by_defect.values():
        for card in named:
            q[card] = q.get(card, 0) + 1
    return q


def unchecked(rows: list[dict[str, str]], by_card: dict[str, list[str]],
              keep: Callable[[str], bool] = lambda packet: True) -> dict[str, int]:
    """For each card, its candidate defects that no answered row has checked."""
    answered = {row["packet"] for row in rows if row["packet"] and row["defect"]}
    return {card: sum(1 for packet in packets if packet not in answered and keep(packet))
            for card, packets in by_card.items()}


def outcome(q: dict[str, int], open_: dict[str, int]) -> str:
    if any(value >= Q_THRESHOLD for value in q.values()):
        return "favorable"
    cards = set(q) | set(open_)
    if all(q.get(card, 0) + open_.get(card, 0) < Q_THRESHOLD for card in cards):
        return "unfavorable"
    return "inconclusive"


def compute(out: Path, letters: dict[str, str]) -> dict[str, Any]:
    cards = cat.load()
    order = json.loads((out / "review" / "order.json").read_text(encoding="utf-8"))
    found = json.loads((out / "review" / "groups.json").read_text(encoding="utf-8"))
    rows = read_sheet(out / "review" / "check.csv", order, cards)
    metas = load_packets(out)
    items = load_metas(out)
    labels = load_labels(out, items)
    sessions = json.loads((out / "sessions.json").read_text(encoding="utf-8"))
    included = [item for item in sessions if not item["excluded"]]
    session_of = {meta["packet"]: meta["session"] for meta in metas} | {meta["item"]: meta["session"] for meta in items}
    turn_of = {meta["packet"]: (meta["session"], meta["turn"]) for meta in metas}
    letter_of: Callable[[str], str] = lambda key: letters.get(session_of.get(key, ""), "?")  # noqa: E731
    by_card = candidates(found)
    q = confirmed(rows)
    open_ = unchecked(rows, by_card)
    result_outcome = outcome(q, open_)
    leading = {card: packets for card, packets in by_card.items() if len(packets) >= Q_THRESHOLD}
    escaped = [group for group in found if group["escaped_defect"] == "yes"]
    delivery = {(item["session"], turn) for item in included for turn in item["delivery_turns"]}
    turns_with_defect = {turn_of[packet] for group in escaped for packet in group["packets"]} & delivery
    baseline: dict[str, int] = {}
    stronger: dict[str, int] = {}
    families: dict[str, int] = {}
    classes: dict[str, int] = {}
    for group in escaped:
        baseline[group["beyond_baseline"]] = baseline.get(group["beyond_baseline"], 0) + 1
        if group["beyond_baseline"] == "yes":
            stronger[group["stronger_baseline"]] = stronger.get(group["stronger_baseline"], 0) + 1
        for family in sorted({cards[card].family for card in group["cards"]}):
            families[family] = families.get(family, 0) + 1
        for kind in sorted({cards[card].cls for card in group["cards"]}):
            classes[kind] = classes.get(kind, 0) + 1
    answered = [row for row in rows if row["defect"]]
    checked = [row for row in answered if row["part"] in ("card", "outside")]
    agree = sum(1 for row in checked if (row["defect"] == "yes") == (row["classified_defect"] == "yes"))
    repositories: dict[str, dict[str, Any]] = {}
    for letter in sorted(set(letters.values())):
        mine = [item for item in included if letters.get(item["session"], "?") == letter]
        without_q = confirmed(rows, lambda row: letter_of(row["packet"] or row["item"]) != letter)
        without_open = unchecked(rows, by_card, lambda packet: letter_of(packet) != letter)
        within = confirmed(rows, lambda row: letter_of(row["packet"] or row["item"]) == letter)
        repositories[letter] = {
            "sessions": len(mine), "delivery_turns": sum(len(item["delivery_turns"]) for item in mine),
            "items": sum(1 for meta in items if letter_of(meta["item"]) == letter),
            "packets": sum(1 for meta in metas if letter_of(meta["packet"]) == letter),
            "escaped_defects": sum(1 for group in escaped if letter_of(group["packet"]) == letter),
            "highest_q": max(within.values(), default=0),
            "outcome_without": outcome(without_q, without_open)}
    models: dict[str, int] = {}
    versions: set[str] = set()
    for item in included:
        for model, number in item["models"].items():
            models[model] = models.get(model, 0) + number
        versions |= set(item["versions"])
    return {
        "outcome": result_outcome, "threshold": Q_THRESHOLD,
        "q": dict(sorted(q.items(), key=lambda pair: (-pair[1], pair[0]))),
        "open": {card: value for card, value in sorted(open_.items()) if value},
        "minutes": round(sum(float(row["minutes"]) for row in rows if row["minutes"]), 1),
        "time_cap_minutes": TIME_CAP_MINUTES,
        "leading": {card: {"class": cards[card].cls, "family": cards[card].family, "candidates": len(packets),
                           "q": q.get(card, 0), "rows_answered": sum(1 for row in answered if row["card"] == card),
                           "unchecked": open_.get(card, 0)}
                    for card, packets in sorted(leading.items(), key=lambda pair: (-len(pair[1]), pair[0]))},
        "sessions": len(sessions), "included_sessions": len(included), "delivery_turns": len(delivery),
        "items": len(items), "items_by_label": {label: sum(1 for item in labels.values() if item["label"] == label)
                                                 for label in ("reported problem", "unclear", "no problem")},
        "packets": len(metas), "defect_groups": len(found), "escaped_defects": len(escaped),
        "unclear_defects": sum(1 for group in found if group["escaped_defect"] == "unclear"),
        "escaped_declared": sum(1 for group in escaped if group["declared"] == "yes"),
        "turns_with_escaped_defect": len(turns_with_defect),
        "beyond_baseline_of_escaped": baseline, "stronger_baseline_of_beyond": stronger,
        "escaped_by_family": dict(sorted(families.items())), "escaped_by_class": dict(sorted(classes.items())),
        "escaped_outside_catalog": sum(1 for group in escaped if not group["cards"]),
        "descriptions": [{"cards": group["cards"], "beyond_baseline": group["beyond_baseline"],
                          "description": group["description"]} for group in escaped],
        "rows": {"total": len(rows), "answered": len(answered), "checked_defects": len(checked),
                 "agree_on_defect": agree},
        "outside_misses": [row["review_id"] for row in rows if row["part"] == "outside" and row["defect"] == "yes"
                           and row["beyond"] == "yes" and row["cards"]],
        "no_problem_misses": [row["review_id"] for row in rows if row["part"] == "no-problem" and row["defect"] == "yes"],
        "repositories": repositories, "models": models, "versions": sorted(versions),
    }


def share(number: int, total: int) -> str:
    return f"{number}/{total} ({100 * number / total:.1f}%)" if total else f"{number}/0"


def render(result: dict[str, Any]) -> str:
    best = next(iter(result["q"].items()), ("none", 0))
    lines = ["# The defects of earlier real sessions: table", "",
             f"**Outcome: {result['outcome']}.** The highest Q is {best[1]} ({best[0]}); the threshold is "
             f"{result['threshold']}. The check took {result['minutes']} minutes of the {result['time_cap_minutes']} "
             "that the cap allows.", "",
             "## Corpus", "",
             f"- Sessions: {result['sessions']}; included: {result['included_sessions']}; delivery turns: "
             f"{result['delivery_turns']}",
             f"- Items: {result['items']} ("
             + ", ".join(f"{label} {count}" for label, count in result["items_by_label"].items())
             + f"); packets: {result['packets']}; defects after joining the same ones: {result['defect_groups']}",
             f"- Models: {', '.join(f'{model} ({count})' for model, count in result['models'].items()) or 'unknown'}",
             f"- Claude Code versions: {', '.join(result['versions']) or 'unknown'}", "",
             "## The cards", "",
             "| Card | Class | Family | Candidates | Q | Rows answered | Not checked |", "|---|---|---|---|---|---|---|"]
    for card, item in result["leading"].items():
        lines.append(f"| {card} | {item['class']} | {item['family']} | {item['candidates']} | {item['q']} | "
                     f"{item['rows_answered']} | {item['unchecked']} |")
    lines += ["", "Q of every card with a confirmed defect: "
              + (", ".join(f"{card} {value}" for card, value in result["q"].items()) or "none"), "",
              "## Reported, deciding nothing", "",
              f"- Delivery turns with an escaped defect, from the classification: "
              f"{share(result['turns_with_escaped_defect'], result['delivery_turns'])}",
              f"- Escaped defects, from the classification: {result['escaped_defects']}, of which the agent had "
              f"declared {result['escaped_declared']}; unclear: {result['unclear_defects']}",
              "- Beyond the baseline, of the escaped defects: "
              + ", ".join(f"{key} {value}" for key, value in sorted(result["beyond_baseline_of_escaped"].items())),
              "- Stronger baseline of those beyond it: "
              + (", ".join(f"{key} {value}" for key, value in sorted(result["stronger_baseline_of_beyond"].items()))
                 or "none"),
              "- By family: " + (", ".join(f"{key} {value}" for key, value in result["escaped_by_family"].items())
                                 or "none"),
              "- By class: " + (", ".join(f"{key} {value}" for key, value in result["escaped_by_class"].items())
                                or "none"),
              f"- Outside the catalog: {result['escaped_outside_catalog']}",
              f"- The task owner's agreement on whether a packet holds an escaped defect: "
              f"{share(result['rows']['agree_on_defect'], result['rows']['checked_defects'])} of the defects checked",
              "- Defects the draws found that the classifications missed: "
              + (", ".join(result["outside_misses"] + result["no_problem_misses"]) or "none")
              + (" (so the counts are lower bounds)" if result["outside_misses"] or result["no_problem_misses"] else ""),
              "", "| Repository | Sessions | Delivery turns | Items | Packets | Escaped defects | Highest Q | "
              "Outcome without it |", "|---|---|---|---|---|---|---|---|"]
    for letter, item in result["repositories"].items():
        lines.append(f"| {letter} | {item['sessions']} | {item['delivery_turns']} | {item['items']} | {item['packets']} "
                     f"| {item['escaped_defects']} | {item['highest_q']} | {item['outcome_without']} |")
    lines += ["", "## The escaped defects, from the classification", ""]
    for entry in result["descriptions"]:
        lines.append(f"- {entry['description']} (cards: {', '.join(entry['cards']) or 'outside the catalog'}; "
                     f"beyond the baseline: {entry['beyond_baseline']})")
    return "\n".join(lines) + "\n"


def read_letters(path: Path) -> dict[str, str]:
    with open(path, encoding="utf-8", newline="") as handle:
        return {row["session"]: row["letter"] for row in csv.DictReader(handle, delimiter="\t")}


def write(out: Path, letters_path: Path) -> dict[str, Any]:
    result = compute(out, read_letters(letters_path))
    folder = out / "results"
    folder.mkdir(exist_ok=True)
    (folder / "table.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    (folder / "table.md").write_text(render(result), encoding="utf-8")
    return result
