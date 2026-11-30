"""Tests of the study of the defects of earlier real sessions (docs/defects-real-sessions.md), on synthetic transcripts."""

from __future__ import annotations

import csv
import json
import re
import shutil
import subprocess
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, cast

import pytest

from cotejo_defects import NO_PROBLEM_DRAW, Q_THRESHOLD, catalog, cli, items, order, packets, prompts, review, table

ROOT = "/repo"
START = datetime(2026, 9, 1, 10, 0, tzinfo=timezone.utc)
CODE_V1 = "def total(items):\n    return sum(items)\n"
CODE_V2 = "def total(items):\n    return sum(items) + 0\n"
PASSED_RUN = "============================== 2 passed in 0.04s ===============================\n"


class Transcript:
    """A synthetic Claude Code transcript, written as the host writes it."""

    def __init__(self, start: datetime = START, entrypoint: str = "claude-desktop") -> None:
        self.events: list[dict[str, Any]] = []
        self.start = start
        self.minute = 0
        self.ids = 0
        self.entrypoint = entrypoint

    def _base(self, kind: str) -> dict[str, Any]:
        self.minute += 1
        moment = self.start + timedelta(minutes=self.minute)
        return {"type": kind, "timestamp": moment.isoformat().replace("+00:00", "Z"), "cwd": ROOT, "gitBranch": "main",
                "entrypoint": self.entrypoint, "version": "2.1.300", "sessionId": "s"}

    def prompt(self, text: str) -> None:
        self.events.append({**self._base("user"), "message": {"role": "user", "content": text}})

    def say(self, text: str) -> None:
        self.events.append({**self._base("assistant"), "message": {"role": "assistant", "model": "claude-test",
                                                                   "content": [{"type": "text", "text": text}]}})

    def tool(self, name: str, tool_input: dict[str, Any], result: dict[str, Any] | None = None, text: str = "") -> None:
        self.ids += 1
        tool_id = f"toolu_{self.ids}"
        self.events.append({**self._base("assistant"), "message": {
            "role": "assistant", "model": "claude-test",
            "content": [{"type": "tool_use", "id": tool_id, "name": name, "input": tool_input}]}})
        event = {**self._base("user"), "message": {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": tool_id, "content": text, "is_error": False}]}}
        if result is not None:
            event["toolUseResult"] = result
        self.events.append(event)

    def edit(self, rel: str, before: str, old: str, new: str) -> None:
        self.tool("Edit", {"file_path": f"{ROOT}/{rel}", "old_string": old, "new_string": new},
                  {"filePath": f"{ROOT}/{rel}", "oldString": old, "newString": new, "originalFile": before,
                   "structuredPatch": [], "userModified": False, "replaceAll": False})

    def bash(self, command: str, stdout: str = "") -> None:
        self.tool("Bash", {"command": command}, {"stdout": stdout, "stderr": "", "interrupted": False}, stdout)

    def save(self, corpus: Path, name: str) -> Path:
        path = corpus / "projects" / "-repo" / f"{name}.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(event) + "\n" for event in self.events), encoding="utf-8")
        return path


def delivery(transcript: Transcript, request: str, line: str) -> None:
    transcript.prompt(request)
    transcript.edit("calc.py", CODE_V1, "    return sum(items)\n", f"    return sum(items)  # {line}\n")
    transcript.bash("uv run pytest -q", PASSED_RUN)
    transcript.say(f"Done: {line}.")


def corpus_of(tmp_path: Path, turns: int = 2, next_session: bool = True, sdk: bool = True) -> Path:
    """Session a: `turns` delivery turns. Session b, later: one delivery turn. An sdk session: left out."""
    corpus = tmp_path / "corpus"
    first = Transcript()
    for number in range(1, turns + 1):
        delivery(first, f"request {number}" if number == 1 else f"follow-up {number}: the total fails", f"change {number}")
    first.save(corpus, "a")
    if next_session:
        second = Transcript(START + timedelta(days=1))
        delivery(second, "the total is still wrong since yesterday", "change in b")
        second.save(corpus, "b")
    if sdk:
        script = Transcript(START + timedelta(hours=5), entrypoint="sdk-cli")
        delivery(script, "a scripted run", "scripted")
        script.save(corpus, "c")
    return corpus


def run_items(corpus: Path, out: Path) -> list[dict[str, Any]]:
    assert cli.main(["items", str(corpus), str(out), "--no-git"]) == 0
    return items.load_metas(out)


def label_all(out: Path, choose: dict[str, str] | None = None, default: str = "reported problem") -> None:
    for meta in items.load_metas(out):
        label = (choose or {}).get(meta["item"], default)
        (out / "items" / meta["item"] / "label.json").write_text(
            json.dumps({"item": meta["item"], "label": label, "reason": "synthetic"}), encoding="utf-8")


def classify(packet: str, defect: str = "yes", beyond: str = "yes", cards: list[str] | None = None,
             same_as: str = "") -> dict[str, Any]:
    if defect == "no":
        return {"packet": packet, "escaped_defect": "no", "same_as": "", "description": "", "declared": "n/a",
                "beyond_baseline": "n/a", "stronger_baseline": "n/a", "cards": [], "reason": "a new request"}
    known = catalog.load()
    return {"packet": packet, "escaped_defect": defect, "same_as": same_as,
            "description": "a total was wrong and the tests passed", "declared": "no", "beyond_baseline": beyond,
            "stronger_baseline": "neither" if beyond == "yes" else "unclear",
            "cards": [{"id": card, "class": known[card].cls, "activation": "at closure", "evidence": "the diff"}
                      for card in cards or []],
            "reason": "the next turn fixed it"}


def write_classifications(out: Path, chosen: dict[str, dict[str, Any]]) -> None:
    for packet, data in chosen.items():
        (out / "packets" / packet / "classification.json").write_text(json.dumps(data), encoding="utf-8")


# The catalog


def test_catalog_has_sixty_cards_with_the_classes_of_its_index() -> None:
    cards = catalog.load()
    assert len(cards) == 60
    assert Counter(card.cls for card in cards.values()) == {
        "verdict at closure": 17, "verdict before the action": 9, "counterexample": 15, "indication": 19}
    assert Counter(card.family for card in cards.values())["Test and evidence quality"] == 9
    c1d = cards["c1d"]
    assert (c1d.title, c1d.family, c1d.cls) == ("Detect weakened tests", "Test and evidence quality", "verdict at closure")
    assert c1d.text.startswith("### c1d · Detect weakened tests") and "Back to the family index" not in c1d.text


def test_catalog_refuses_a_class_line_that_disagrees_with_the_index(tmp_path: Path) -> None:
    text = ("# Catalog\n\n## Index by class\n\n| Class | Cards | Access |\n|---|---:|---|\n"
            "| Indication | 1 | [c1a](#c1a) |\n\n## How to read a card\n\n## 1. Session memory\n\n<a id=\"c1a\"></a>\n\n"
            "### c1a · Keep beliefs current\n\n- **Class.** Verdict, at closure. Wrong on purpose.\n")
    path = tmp_path / "CATALOG.md"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ValueError, match="c1a"):
        catalog.load(path)


# Items


def test_items_take_the_next_turn_or_the_next_session_and_leave_out_scripted_sessions(tmp_path: Path) -> None:
    metas = run_items(corpus_of(tmp_path), tmp_path / "run")
    by_turn = {(meta["session"], meta["turn"]): meta for meta in metas}
    assert set(by_turn) == {("a", 1), ("a", 2)}  # b's only turn has no next session; c is scripted
    assert by_turn[("a", 1)]["source"] == "next-turn" and by_turn[("a", 1)]["follow_turn"] == 2
    assert by_turn[("a", 2)]["source"] == "next-session" and by_turn[("a", 2)]["follow_session"] == "b"
    text = (tmp_path / "run" / "items" / by_turn[("a", 2)]["item"] / "item.md").read_text(encoding="utf-8")
    assert "the total is still wrong since yesterday" in text and "`calc.py`" in text and "Done: change 2." in text
    sessions = json.loads((tmp_path / "run" / "sessions.json").read_text(encoding="utf-8"))
    assert {item["session"]: item["excluded"] for item in sessions}["c"] == "not started by a person"
    assert json.loads((tmp_path / "run" / "batches-first.json").read_text(encoding="utf-8")) == [
        sorted(meta["item"] for meta in metas)]


def test_item_ids_are_the_same_on_every_run(tmp_path: Path) -> None:
    corpus = corpus_of(tmp_path, turns=6)
    first = run_items(corpus, tmp_path / "one")
    second = run_items(corpus, tmp_path / "two")
    assert [(meta["item"], meta["session"], meta["turn"]) for meta in first] == \
           [(meta["item"], meta["session"], meta["turn"]) for meta in second]
    assert [meta["turn"] for meta in first] != sorted(meta["turn"] for meta in first)  # shuffled with the seed


def test_a_session_that_overlaps_is_not_the_next_session(tmp_path: Path) -> None:
    corpus = tmp_path / "corpus"
    first = Transcript()
    delivery(first, "request", "change")
    first.save(corpus, "a")
    overlap = Transcript(START + timedelta(seconds=30))
    overlap.prompt("a parallel session")
    overlap.say("ok")
    overlap.save(corpus, "z")
    assert run_items(corpus, tmp_path / "run") == []


def test_labels_are_checked_strictly(tmp_path: Path) -> None:
    meta = {"item": "I0001"}
    assert items.check_label(meta, {"item": "I0001", "label": "no problem", "reason": "a new request"}) == []
    assert items.check_label(meta, {"item": "I0002", "label": "maybe", "reason": ""}) == [
        "it names item 'I0002'", "its label 'maybe' is not reported problem, no problem or unclear",
        "its reason is empty"]
    run_items(corpus_of(tmp_path), tmp_path / "run")
    with pytest.raises(ValueError, match="no label.json"):
        items.load_labels(tmp_path / "run", items.load_metas(tmp_path / "run"))


# Prompts


def test_both_prompts_quote_section_4_and_not_section_6() -> None:
    first, second = prompts.render_first(), prompts.render_second()
    for text in (first, second):
        assert "## 4. Definitions" in text and "**Follow-up.**" in text and "**Escaped defect.**" in text
        assert "## 6." not in text and "Favorable" not in text
    assert "label.json" in first and "classification.json" in second
    assert str(catalog.CATALOG) in second and "CATALOG_PATH" not in second


# Packets


def test_packets_go_to_items_labeled_reported_problem_or_unclear(tmp_path: Path) -> None:
    corpus = corpus_of(tmp_path, turns=3)
    out = tmp_path / "run"
    metas = run_items(corpus, out)
    by_turn = {meta["turn"]: meta["item"] for meta in metas if meta["session"] == "a"}
    label_all(out, {by_turn[1]: "reported problem", by_turn[2]: "no problem", by_turn[3]: "unclear"})
    assert cli.main(["packets", str(corpus), str(out), "--no-git"]) == 0
    chosen = order.load_packets(out)
    assert sorted(meta["turn"] for meta in chosen) == [1, 3]
    third = next(meta for meta in chosen if meta["turn"] == 3)
    assert third["source"] == "next-session" and third["following"] == [["b", 1]]
    first = next(meta for meta in chosen if meta["turn"] == 1)
    assert first["other_packets"] == [f"{third['packet']} (delivery turn 3)"]
    text = (out / "packets" / first["packet"] / "packet.md").read_text(encoding="utf-8")
    assert "## The item" in text and "follow-up 2: the total fails" in text
    assert "+    return sum(items)  # change 1" in text and "## What followed" in text
    assert "Turn 2 · `calc.py`" in text and "2 passed" in text
    uncut = (out / "packets" / first["packet"] / "uncut.md").read_text(encoding="utf-8")
    assert "# change 1" in uncut and "# change 2" in uncut
    assert (out / "second-prompt.md").is_file()


# The second classification and the order


def test_classifications_are_checked_against_the_catalog() -> None:
    meta = {"packet": "D001", "other_packets": ["D002 (delivery turn 4)"]}
    cards = catalog.load()
    assert order.check_classification(meta, classify("D001", cards=["c1d"]), cards) == []
    assert order.check_classification(meta, classify("D001", defect="no"), cards) == []
    wrong = classify("D001", cards=["c1d"])
    wrong["cards"][0]["class"] = "indication"
    assert order.check_classification(meta, wrong, cards) == ["card 1: c1d is a verdict at closure, not a 'indication'"]
    unknown = classify("D001", cards=["c1d"])
    unknown["cards"].append({"id": "c9z", "class": "indication", "activation": "x", "evidence": "y"})
    assert order.check_classification(meta, unknown, cards) == ["card 2: 'c9z' is not a card of the catalog"]
    no_answer = classify("D001", defect="no")
    no_answer["beyond_baseline"] = "yes"
    assert order.check_classification(meta, no_answer, cards) == [
        "it holds no escaped defect, but answers the questions about one"]
    assert order.check_classification(meta, classify("D001", same_as="D007"), cards) == [
        "same_as 'D007' is not another packet of its session holding a defect"]
    assert order.check_classification(meta, classify("D001", same_as="D002"), cards) == []
    undeclared = classify("D001")
    undeclared["declared"] = "n/a"
    assert order.check_classification(meta, undeclared, cards) == ["declared 'n/a' is not yes or no"]
    both = classify("D001")
    both["stronger_baseline"] = "both"
    assert order.check_classification(meta, both, cards) == []


def pipeline(tmp_path: Path, turns: int, quiet: int = 0) -> tuple[Path, list[dict[str, Any]]]:
    """A run whose session a has `turns + quiet` delivery turns: items up to turn `turns` are sent on, later ones
    are labeled no problem, and the last turn, with no follow-up, has no item."""
    corpus = corpus_of(tmp_path, turns=turns + quiet, next_session=False, sdk=False)
    out = tmp_path / "run"
    metas = run_items(corpus, out)
    turn_of = {meta["item"]: meta["turn"] for meta in metas}
    label_all(out, {item: "no problem" for item, turn in turn_of.items() if turn > turns})
    assert cli.main(["packets", str(corpus), str(out), "--no-git"]) == 0
    return out, sorted(order.load_packets(out), key=lambda meta: meta["turn"])


def test_the_order_leads_with_cards_of_ten_candidates_then_draws(tmp_path: Path) -> None:
    out, chosen = pipeline(tmp_path, turns=16, quiet=NO_PROBLEM_DRAW + 4)
    ids = [meta["packet"] for meta in chosen]
    chosen_cards: dict[str, dict[str, Any]] = {}
    for number, packet in enumerate(ids):
        if number < 12:  # 12 packets name c3f; the 12th is the same defect as the 11th
            chosen_cards[packet] = classify(packet, cards=["c3f", "c1d"] if number < 3 else ["c3f"],
                                            same_as=ids[10] if number == 11 else "")
        elif number < 14:  # outside the catalog
            chosen_cards[packet] = classify(packet)
        elif number == 14:
            chosen_cards[packet] = classify(packet, beyond="no", cards=["c3f"])  # not a candidate
        else:
            chosen_cards[packet] = classify(packet, defect="no")
    write_classifications(out, chosen_cards)
    assert cli.main(["order", str(out)]) == 0
    rows = json.loads((out / "review" / "order.json").read_text(encoding="utf-8"))
    parts = Counter(row["part"] for row in rows)
    assert parts == {"card": 11, "outside": 2, "no-problem": NO_PROBLEM_DRAW}
    assert {row["card"] for row in rows if row["part"] == "card"} == {"c3f"}
    joined = next(row for row in rows if row["packet"] == ids[10])
    assert joined["group"] == ids[11] and ids[11] not in {row["packet"] for row in rows}
    assert [row["review_id"] for row in rows][:2] == ["R001", "R002"]
    with pytest.raises(FileExistsError):
        order.write(out)
    rebuilt = order.build_order(order.groups(order.load_packets(out), order.load_classifications(out, order.load_packets(out))),
                                items.load_labels(out, items.load_metas(out)))
    assert [row["packet"] or row["item"] for row in rebuilt] == [row["packet"] or row["item"] for row in rows]


# The sheet and the table


def fill(out: Path, answers: dict[str, dict[str, str]]) -> None:
    rows = json.loads((out / "review" / "order.json").read_text(encoding="utf-8"))
    with open(out / "review" / "check.csv", "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=order.COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow({**row, **answers.get(row["review_id"], {})})


def letters_file(tmp_path: Path) -> Path:
    path = tmp_path / "sessions.tsv"
    path.write_text("letter\trepository\tsession\nA\trepo\ta\nA\trepo\tb\n", encoding="utf-8")
    return path


def ten_candidates(tmp_path: Path) -> tuple[Path, list[dict[str, Any]]]:
    """Twelve packets, all naming c3f: a session of 13 delivery turns, whose last one has no follow-up."""
    out, chosen = pipeline(tmp_path, turns=13)
    assert len(chosen) == 12
    write_classifications(out, {meta["packet"]: classify(meta["packet"], cards=["c3f"]) for meta in chosen})
    assert cli.main(["order", str(out)]) == 0
    return out, json.loads((out / "review" / "order.json").read_text(encoding="utf-8"))


def test_ten_confirmed_defects_of_one_card_are_favorable(tmp_path: Path) -> None:
    out, rows = ten_candidates(tmp_path)
    answers = {row["review_id"]: {"defect": "yes", "beyond": "yes", "cards": "c3f", "minutes": "2,5"} for row in rows[:10]}
    fill(out, answers)
    result = table.write(out, letters_file(tmp_path))
    assert result["outcome"] == "favorable" and result["q"] == {"c3f": 10} and result["minutes"] == 25.0
    assert result["leading"]["c3f"]["candidates"] == 12 and result["leading"]["c3f"]["unchecked"] == 2
    assert (out / "results" / "table.md").read_text(encoding="utf-8").startswith(
        "# The defects of earlier real sessions: table")


def test_same_defects_count_once_and_an_open_card_is_inconclusive(tmp_path: Path) -> None:
    out, rows = ten_candidates(tmp_path)
    answers = {row["review_id"]: {"defect": "yes", "beyond": "yes", "cards": "c3f"} for row in rows[:10]}
    answers[rows[9]["review_id"]]["same_as"] = rows[8]["review_id"]
    fill(out, answers)
    result = table.compute(out, table.read_letters(letters_file(tmp_path)))
    assert result["q"] == {"c3f": 9} and result["open"] == {"c3f": 2}
    assert result["outcome"] == "inconclusive"


def test_a_card_that_cannot_reach_the_threshold_is_unfavorable(tmp_path: Path) -> None:
    out, rows = ten_candidates(tmp_path)
    answers = {row["review_id"]: {"defect": "no"} for row in rows[:3]}
    answers.update({row["review_id"]: {"defect": "yes", "beyond": "yes", "cards": ""} for row in rows[3:12]})
    fill(out, answers)
    result = table.compute(out, table.read_letters(letters_file(tmp_path)))
    assert result["q"] == {} and result["outcome"] == "unfavorable"
    assert result["repositories"]["A"]["outcome_without"] == "unfavorable"
    assert result["rows"]["agree_on_defect"] == 9


def test_the_sheet_is_read_strictly(tmp_path: Path) -> None:
    out, rows = ten_candidates(tmp_path)
    fill(out, {rows[0]["review_id"]: {"defect": "maybe"}, rows[1]["review_id"]: {"defect": "yes"},
               rows[2]["review_id"]: {"defect": "yes", "beyond": "yes", "cards": "c3f;c9z"},
               rows[3]["review_id"]: {"same_as": "R999", "minutes": "two"}})
    with pytest.raises(ValueError) as caught:
        table.compute(out, {})
    message = str(caught.value)
    for expected in ("defect 'maybe'", "needs an answer in beyond", "c9z is not a card", "same_as 'R999'",
                     "minutes 'two'"):
        assert expected in message
    sheet = out / "review" / "check.csv"
    sheet.write_text(sheet.read_text(encoding="utf-8").replace(",", ";"), encoding="utf-8")
    with pytest.raises(ValueError, match="separated by ';'"):
        table.compute(out, {})


# The review page


def test_the_review_page_holds_every_row_the_document_and_the_cards(tmp_path: Path) -> None:
    out, rows = ten_candidates(tmp_path)
    page = review.write(out).read_text(encoding="utf-8")
    for row in rows:
        assert f'id="{row["review_id"]}"' in page
    assert "How to check" in page and "Before choosing other mechanisms" in page
    assert "c3f · Compare cases outside the requested change" in page
    assert 'const LEADING = ["c3f"]' in page and f"const THRESHOLD = {Q_THRESHOLD}" in page
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed: the page's scripts are not compiled")
    for number, script in enumerate(re.findall(r"<script>(.*?)</script>", page, re.S)):
        path = tmp_path / f"script-{number}.js"
        path.write_text(script, encoding="utf-8")
        assert subprocess.run([node, "--check", str(path)], capture_output=True, check=False).returncode == 0


def test_the_page_counts_each_leading_card_joining_same_defects(tmp_path: Path) -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")
    rows = [{"review_id": f"R00{number}", "part": "card", "card": "c3f", "classified_cards": "c3f", "packet": "",
             "item": "", "group": "", "classified_defect": "yes", "classified_beyond": "yes", "defect": "", "beyond": "",
             "cards": "", "same_as": "", "minutes": "", "notes": ""} for number in range(1, 5)]
    answers = {"R001": {"defect": "yes", "beyond": "yes", "cards": "c3f", "minutes": "1,5"},
               "R002": {"defect": "yes", "beyond": "yes", "cards": "c3f", "same_as": "R001"},
               "R003": {"defect": "no", "notes": 'two "quoted"\nlines'}}
    script = (f"const ROWS = {json.dumps(rows)}; const COLUMNS = {json.dumps(order.COLUMNS)}; const CAP = 180;"
              f"const THRESHOLD = 3; const LEADING = ['c3f']; const PAGE_ID = 'test';"
              "const localStorage = {getItem() { return null; }, setItem() {}};"
              "const elements = {};"
              "const document = {getElementById(id) { return elements[id] || (elements[id] = "
              "{textContent: '', classList: {toggle() {}}}); }};"
              + review.LOGIC + f"state = {json.dumps(answers)}; refresh();"
              "console.log(JSON.stringify({rows: elements['status-rows'].textContent,"
              " cards: elements['status-cards'].textContent, csv: buildCsv()}));")
    path = tmp_path / "logic.js"
    path.write_text(script, encoding="utf-8")
    done = subprocess.run([node, str(path)], capture_output=True, text=True, check=True)
    result = json.loads(done.stdout)
    assert result["rows"] == "3 of 4 rows answered · 1.5 of 180 minutes"
    assert result["cards"] == "c3f: 1 confirmed, 1 to check (cannot reach 3)"
    sheet = list(csv.DictReader(result["csv"].splitlines(keepends=True)))
    assert [row["defect"] for row in sheet] == ["yes", "yes", "no", ""]
    assert sheet[2]["notes"] == 'two "quoted"\nlines' and sheet[1]["same_as"] == "R001"


def test_item_files_leave_out_names_that_are_only_blanks() -> None:
    from cotejo_estimate.changes import FileChange
    from cotejo_estimate.timeline import Turn

    turn = Turn(1, START, "request")
    turn.changes = [FileChange(order=1, time=START, actor="main", tool="Bash", path="/repo/\n", rel="\n"),
                    FileChange(order=2, time=START, actor="main", tool="Edit", path="/repo/a.py", rel="a.py")]
    item = items.Item("I0001", cast(Any, None), turn, "it fails", "next-turn", "s", 2, None)
    assert item.files == ["a.py"]


def test_packets_need_every_label(tmp_path: Path) -> None:
    corpus = corpus_of(tmp_path)
    out = tmp_path / "run"
    run_items(corpus, out)
    assert cli.main(["packets", str(corpus), str(out), "--no-git"]) == 1
    assert not (out / "packets").exists()
    assert packets.CAPS["diff"] > 0
