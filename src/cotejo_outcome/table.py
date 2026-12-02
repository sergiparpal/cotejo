"""The rules of §7 and the figures that §7 reports, from the task owner's sheet and the classifications.

The sheet is read strictly, as in the defects study, with one more answer: the observable label of the
no-problem rows. Q counts, for each card, the defects that the task owner confirms as escaped and beyond the
baseline and for which they confirm the card; rows that the task owner joins with same_as are one defect.
The outcome depends on c6a alone: favorable once its Q reaches Q_THRESHOLD, unfavorable when its Q and its
candidates not yet checked cannot reach it, and inconclusive otherwise.

It also reports, from the classification and deciding nothing, what a request-blind run would have shown:
of the escaped defects, and of c6a's confirmed catches, each catch counted once as Q counts it, with the
most open answer of its rows. A catch whose rows hold no packet, as a drawn item has none, is not
classified.
"""

from __future__ import annotations

import csv
import io
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from cotejo_defects import catalog as cat
from cotejo_defects.table import confirmed, read_letters, share, unchecked

from . import C6A, Q_THRESHOLD, TIME_CAP_MINUTES
from . import cards as known_cards
from .items import load_labels, load_metas
from .order import COLUMNS, FIXED, candidates, load_packets

__all__ = ["ANSWERS", "compute", "confirmed", "outcome", "read_letters", "read_sheet", "render", "unchecked", "write"]

ANSWERS = {"", "yes", "no", "unclear"}
CATCH_BLIND = ("yes", "unclear", "no")  # a catch's request-blind answer: the first that any of its rows gives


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
        for key in ("defect", "beyond", "observable"):
            if row[key] not in ANSWERS:
                problems.append(f"line {line}: {key} {row[key]!r} is not yes, no or unclear")
        if row["defect"] == "yes" and not row["beyond"]:
            problems.append(f"line {line}: an escaped defect needs an answer in beyond")
        if row["part"] == "no-problem" and row["defect"] and not row["observable"]:
            problems.append(f"line {line}: a no-problem row needs an answer in observable")
        if row["part"] != "no-problem" and row["observable"]:
            problems.append(f"line {line}: only a no-problem row answers observable")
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


def outcome(q: dict[str, int], open_: dict[str, int]) -> str:
    """The rules of §7, which look only at c6a."""
    if q.get(C6A, 0) >= Q_THRESHOLD:
        return "favorable"
    if q.get(C6A, 0) + open_.get(C6A, 0) < Q_THRESHOLD:
        return "unfavorable"
    return "inconclusive"


def roots(rows: list[dict[str, str]]) -> dict[str, str]:
    """Each row's defect: rows joined by same_as share the root."""
    parent = {row["review_id"]: row["review_id"] for row in rows}

    def root(item: str) -> str:
        while parent[item] != item:
            parent[item] = parent[parent[item]]
            item = parent[item]
        return item

    for row in rows:
        if row["same_as"]:
            parent[root(row["review_id"])] = root(row["same_as"])
    return {rid: root(rid) for rid in parent}


def compute(out: Path, letters: dict[str, str]) -> dict[str, Any]:
    cards = known_cards.load()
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
    by_group = {group["packet"]: group for group in found}
    by_card = candidates(found)
    q = confirmed(rows)
    open_ = unchecked(rows, by_card)
    result_outcome = outcome(q, open_)
    undeclared = confirmed(rows, lambda row: bool(row["packet"]) and by_group[row["packet"]]["declared"] == "no")
    defect_of = roots(rows)
    kinds: dict[str, int] = {}
    counted: set[str] = set()
    blind_of_catch: dict[str, set[str]] = {}
    for row in rows:
        catch = row["defect"] == "yes" and row["beyond"] == "yes" and C6A in row["cards"].split(";")
        if catch:
            blind_of_catch.setdefault(defect_of[row["review_id"]], set()).add(
                by_group[row["packet"]]["request_blind"] if row["packet"] else "")
        if catch and row["packet"] and defect_of[row["review_id"]] not in counted:
            counted.add(defect_of[row["review_id"]])
            kind = by_group[row["packet"]]["observation_kind"]
            kinds[kind] = kinds.get(kind, 0) + 1
    catches_blind: dict[str, int] = {}
    for given in blind_of_catch.values():
        joined = next((value for value in CATCH_BLIND if value in given), "not classified")
        catches_blind[joined] = catches_blind.get(joined, 0) + 1
    escaped = [group for group in found if group["escaped_defect"] == "yes"]
    blind_of_escaped: dict[str, int] = {}
    for group in escaped:
        blind_of_escaped[group["request_blind"]] = blind_of_escaped.get(group["request_blind"], 0) + 1
    delivery = {(item["session"], turn) for item in included for turn in item["delivery_turns"]}
    turns_with_defect = {turn_of[packet] for group in escaped for packet in group["packets"]} & delivery
    baseline: dict[str, int] = {}
    stronger: dict[str, int] = {}
    for group in escaped:
        baseline[group["beyond_baseline"]] = baseline.get(group["beyond_baseline"], 0) + 1
        if group["beyond_baseline"] == "yes":
            stronger[group["stronger_baseline"]] = stronger.get(group["stronger_baseline"], 0) + 1
    answered = [row for row in rows if row["defect"]]
    checked = [row for row in answered if row["part"] in ("c6a", "card", "not-c6a")]
    agree = sum(1 for row in checked if (row["defect"] == "yes") == (row["classified_defect"] == "yes"))
    looked = [row for row in rows if row["part"] == "no-problem" and row["observable"]]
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
            "c6a_q": within.get(C6A, 0), "outcome_without": outcome(without_q, without_open)}
    models: dict[str, int] = {}
    versions: set[str] = set()
    for item in included:
        for model, number in item["models"].items():
            models[model] = models.get(model, 0) + number
        versions |= set(item["versions"])
    catalog_cards = {card: {"class": cards[card].cls, "family": cards[card].family,
                            "candidates": len(by_card.get(card, [])), "q": q.get(card, 0)}
                     for card in sorted(set(by_card) | set(q)) if card != C6A}
    return {
        "outcome": result_outcome, "threshold": Q_THRESHOLD,
        "c6a": {"candidates": len(by_card.get(C6A, [])), "q": q.get(C6A, 0), "unchecked": open_.get(C6A, 0),
                "q_undeclared": undeclared.get(C6A, 0),
                "rows_answered": sum(1 for row in answered if row["part"] == "c6a"),
                "kinds": dict(sorted(kinds.items())), "request_blind": dict(sorted(catches_blind.items()))},
        "q": dict(sorted(q.items(), key=lambda pair: (-pair[1], pair[0]))),
        "open": {card: value for card, value in sorted(open_.items()) if value},
        "catalog_cards": catalog_cards,
        "leading": [card for card, item in catalog_cards.items() if item["candidates"] >= Q_THRESHOLD],
        "minutes": round(sum(float(row["minutes"]) for row in rows if row["minutes"]), 1),
        "time_cap_minutes": TIME_CAP_MINUTES,
        "sessions": len(sessions), "included_sessions": len(included), "delivery_turns": len(delivery),
        "items": len(items), "items_by_label": {label: sum(1 for item in labels.values() if item["label"] == label)
                                                 for label in ("reported problem", "unclear", "no problem")},
        "items_by_observable": {value: sum(1 for item in labels.values() if item["observable"] == value)
                                for value in ("yes", "no", "unclear")},
        "observable_checked": {"rows": len(looked),
                               "agree": sum(1 for row in looked if row["observable"] == row["classified_observable"])},
        "packets": len(metas), "defect_groups": len(found), "escaped_defects": len(escaped),
        "unclear_defects": sum(1 for group in found if group["escaped_defect"] == "unclear"),
        "escaped_declared": sum(1 for group in escaped if group["declared"] == "yes"),
        "escaped_named_c6a": sum(1 for group in escaped if C6A in group["cards"]),
        "turns_with_escaped_defect": len(turns_with_defect),
        "beyond_baseline_of_escaped": baseline, "stronger_baseline_of_beyond": stronger,
        "request_blind_of_escaped": dict(sorted(blind_of_escaped.items())),
        "descriptions": [{"cards": group["cards"], "beyond_baseline": group["beyond_baseline"],
                          "declared": group["declared"], "observation_kind": group["observation_kind"],
                          "request_blind": group["request_blind"], "description": group["description"]}
                         for group in escaped],
        "rows": {"total": len(rows), "answered": len(answered), "checked_defects": len(checked),
                 "agree_on_defect": agree},
        "c6a_misses": [row["review_id"] for row in rows if row["part"] == "not-c6a" and row["defect"] == "yes"
                       and row["beyond"] == "yes" and C6A in row["cards"].split(";")],
        "no_problem_misses": [row["review_id"] for row in rows if row["part"] == "no-problem" and row["defect"] == "yes"],
        "repositories": repositories, "models": models, "versions": sorted(versions),
    }


def render(result: dict[str, Any]) -> str:
    c6a = result["c6a"]
    lines = ["# Card c6a on later real sessions: table", "",
             f"**Outcome: {result['outcome']}.** c6a's Q is {c6a['q']}; the threshold is {result['threshold']}. "
             f"The check took {result['minutes']} minutes of the {result['time_cap_minutes']} that the cap allows.", "",
             "## Corpus", "",
             f"- Sessions: {result['sessions']}; included: {result['included_sessions']}; delivery turns: "
             f"{result['delivery_turns']}",
             f"- Items: {result['items']} ("
             + ", ".join(f"{label} {count}" for label, count in result["items_by_label"].items())
             + f"); packets: {result['packets']}; defects after joining the same ones: {result['defect_groups']}",
             f"- Models: {', '.join(f'{model} ({count})' for model, count in result['models'].items()) or 'unknown'}",
             f"- Claude Code versions: {', '.join(result['versions']) or 'unknown'}", "",
             "## c6a", "",
             "| Candidates | Q | Q among undeclared defects | Rows answered | Not checked |", "|---|---|---|---|---|",
             f"| {c6a['candidates']} | {c6a['q']} | {c6a['q_undeclared']} | {c6a['rows_answered']} | {c6a['unchecked']} |",
             "", "The kind of observation behind each defect that c6a catches: "
             + (", ".join(f"{kind} {count}" for kind, count in c6a["kinds"].items()) or "none"), "",
             "Whether a request-blind run would also have shown each defect that c6a catches, from the "
             "classification: "
             + (", ".join(f"{key} {count}" for key, count in c6a["request_blind"].items()) or "none")
             + ". Those it would not have shown are what c6a adds over a check that needs no request.", "",
             "## Reported, deciding nothing", "",
             f"- Delivery turns with an escaped defect, from the classification: "
             f"{share(result['turns_with_escaped_defect'], result['delivery_turns'])}",
             f"- Escaped defects, from the classification: {result['escaped_defects']}, of which the agent had "
             f"declared {result['escaped_declared']} and the classification names c6a for "
             f"{result['escaped_named_c6a']}; unclear: {result['unclear_defects']}",
             "- Items whose opening message asks for an observable outcome, from the first classification: "
             + ", ".join(f"{key} {value}" for key, value in result["items_by_observable"].items())
             + f"; the task owner agrees on {result['observable_checked']['agree']} of the "
             f"{result['observable_checked']['rows']} they checked",
             "- Beyond the baseline, of the escaped defects: "
             + (", ".join(f"{key} {value}" for key, value in sorted(result["beyond_baseline_of_escaped"].items()))
                or "none"),
             "- Stronger baseline of those beyond it: "
             + (", ".join(f"{key} {value}" for key, value in sorted(result["stronger_baseline_of_beyond"].items()))
                or "none"),
             "- A request-blind run would have shown, of the escaped defects, from the classification: "
             + (", ".join(f"{key} {value}" for key, value in result["request_blind_of_escaped"].items()) or "none"),
             "- Cards of the catalog that the classification names: "
             + (", ".join(f"{card} ({item['class']}) candidates {item['candidates']}, Q {item['q']}"
                          for card, item in result["catalog_cards"].items()) or "none"),
             f"- The task owner's agreement on whether a packet holds an escaped defect: "
             f"{share(result['rows']['agree_on_defect'], result['rows']['checked_defects'])} of the defects checked",
             "- Defects the draws found that the classifications missed: "
             + (", ".join(result["c6a_misses"] + result["no_problem_misses"]) or "none")
             + (" (so the counts are lower bounds)" if result["c6a_misses"] or result["no_problem_misses"] else ""),
             "", "| Repository | Sessions | Delivery turns | Items | Packets | Escaped defects | c6a's Q | "
             "Outcome without it |", "|---|---|---|---|---|---|---|---|"]
    for letter, item in result["repositories"].items():
        lines.append(f"| {letter} | {item['sessions']} | {item['delivery_turns']} | {item['items']} | {item['packets']} "
                     f"| {item['escaped_defects']} | {item['c6a_q']} | {item['outcome_without']} |")
    lines += ["", "## The escaped defects, from the classification", ""]
    for entry in result["descriptions"]:
        lines.append(f"- {entry['description']} (cards: {', '.join(entry['cards']) or 'none'}; observation: "
                     f"{entry['observation_kind']}; declared: {entry['declared']}; beyond the baseline: "
                     f"{entry['beyond_baseline']}; request-blind run: {entry['request_blind']})")
    return "\n".join(lines) + "\n"


def write(out: Path, letters_path: Path) -> dict[str, Any]:
    result = compute(out, read_letters(letters_path))
    folder = out / "results"
    folder.mkdir(exist_ok=True)
    (folder / "table.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    (folder / "table.md").write_text(render(result), encoding="utf-8")
    return result
