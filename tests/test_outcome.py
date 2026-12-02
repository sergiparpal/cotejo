"""Tests of the study of card c6a on later real sessions (docs/observed-outcome-later-sessions.md), on synthetic data."""

from __future__ import annotations

import csv
import json
import re
import shutil
import stat
import subprocess
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest

from cotejo_outcome import (C6A, CORPUS_SIZE, DATE_LIMIT, NO_PROBLEM_DRAW, PREVIOUS_CUT_OFF, Q_THRESHOLD, cards, cli,
                            corpus, items, order, packets, prompts, review, table)

ROOT = "/repo"
START = datetime(2026, 12, 5, 10, 0, tzinfo=timezone.utc)
CUT_OFF = START + timedelta(days=30)
CODE_V1 = "def total(items):\n    return sum(items)\n"
PASSED_RUN = "============================== 2 passed in 0.04s ===============================\n"
REPOSITORY = Path(__file__).resolve().parents[1]


class Transcript:
    """A synthetic Claude Code transcript, written as the host writes it."""

    def __init__(self, start: datetime = START, entrypoint: str = "claude-desktop", cwd: str = ROOT) -> None:
        self.events: list[dict[str, Any]] = []
        self.start = start
        self.minute = 0
        self.ids = 0
        self.entrypoint = entrypoint
        self.cwd = cwd

    def _base(self, kind: str) -> dict[str, Any]:
        self.minute += 1
        moment = self.start + timedelta(minutes=self.minute)
        return {"type": kind, "timestamp": moment.isoformat().replace("+00:00", "Z"), "cwd": self.cwd,
                "gitBranch": "main", "entrypoint": self.entrypoint, "version": "2.1.340", "sessionId": "s"}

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
        self.tool("Edit", {"file_path": f"{self.cwd}/{rel}", "old_string": old, "new_string": new},
                  {"filePath": f"{self.cwd}/{rel}", "oldString": old, "newString": new, "originalFile": before,
                   "structuredPatch": [], "userModified": False, "replaceAll": False})

    def bash(self, command: str, stdout: str = "") -> None:
        self.tool("Bash", {"command": command}, {"stdout": stdout, "stderr": "", "interrupted": False}, stdout)

    def text(self) -> str:
        return "".join(json.dumps(event) + "\n" for event in self.events)

    def save(self, folder: Path, name: str) -> Path:
        path = folder / "projects" / "-repo" / f"{name}.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.text(), encoding="utf-8")
        return path


def delivery(transcript: Transcript, request: str, line: str) -> None:
    transcript.prompt(request)
    transcript.edit("calc.py", CODE_V1, "    return sum(items)\n", f"    return sum(items)  # {line}\n")
    transcript.bash("uv run pytest -q", PASSED_RUN)
    transcript.say(f"Done: {line}.")


def record_cut_off(folder: Path, moment: datetime = CUT_OFF) -> None:
    """What the copy writes next to the corpus, reduced to what the later steps read."""
    (folder.parent / "corpus.json").write_text(json.dumps({"cut_off": moment.isoformat()}), encoding="utf-8")


def corpus_of(tmp_path: Path, turns: int = 2, next_session: bool = True, sdk: bool = True) -> Path:
    """Session a: `turns` delivery turns. Session b, later: one delivery turn. An sdk session: left out."""
    folder = tmp_path / "target" / "corpus"
    first = Transcript()
    for number in range(1, turns + 1):
        delivery(first, f"request {number}" if number == 1 else f"follow-up {number}: the total fails", f"change {number}")
    first.save(folder, "a")
    if next_session:
        second = Transcript(START + timedelta(days=1))
        delivery(second, "the total is still wrong since yesterday", "change in b")
        second.save(folder, "b")
    if sdk:
        script = Transcript(START + timedelta(hours=5), entrypoint="sdk-cli")
        delivery(script, "a scripted run", "scripted")
        script.save(folder, "c")
    record_cut_off(folder)
    return folder


def run_items(folder: Path, out: Path) -> list[dict[str, Any]]:
    assert cli.main(["items", str(folder), str(out), "--no-git"]) == 0
    return items.load_metas(out)


def label_all(out: Path, choose: dict[str, str] | None = None, default: str = "reported problem",
              observable: str = "yes") -> None:
    for meta in items.load_metas(out):
        label = (choose or {}).get(meta["item"], default)
        (out / "items" / meta["item"] / "label.json").write_text(json.dumps(
            {"item": meta["item"], "label": label, "observable": observable, "reason": "synthetic"}), encoding="utf-8")


def classify(packet: str, defect: str = "yes", beyond: str = "yes", named: list[str] | None = None,
             same_as: str = "", kind: str = "command", blind: str = "no") -> dict[str, Any]:
    if defect == "no":
        return {"packet": packet, "escaped_defect": "no", "same_as": "", "description": "", "declared": "n/a",
                "beyond_baseline": "n/a", "stronger_baseline": "n/a", "request_blind": "n/a",
                "observation_kind": "n/a", "observation": "", "cards": [], "reason": "a new request"}
    known = cards.load()
    return {"packet": packet, "escaped_defect": defect, "same_as": same_as,
            "description": "a total was wrong and the tests passed", "declared": "no", "beyond_baseline": beyond,
            "stronger_baseline": "neither" if beyond == "yes" else "unclear", "request_blind": blind,
            "observation_kind": kind,
            "observation": "run the total command on the example of the request" if kind != "none" else
                           "the request names nothing observable",
            "cards": [{"id": card, "class": known[card].cls, "activation": "at closure", "evidence": "the request"}
                      for card in named or []],
            "reason": "the next turn fixed it"}


def write_classifications(out: Path, chosen: dict[str, dict[str, Any]]) -> None:
    for packet, data in chosen.items():
        (out / "packets" / packet / "classification.json").write_text(json.dumps(data), encoding="utf-8")


def pipeline(tmp_path: Path, turns: int, quiet: int = 0) -> tuple[Path, list[dict[str, Any]]]:
    """A run whose session a has `turns + quiet` delivery turns: items up to turn `turns` are sent on, later ones
    are labeled no problem, and the last turn, with no follow-up, has no item."""
    folder = corpus_of(tmp_path, turns=turns + quiet, next_session=False, sdk=False)
    out = tmp_path / "run"
    metas = run_items(folder, out)
    turn_of = {meta["item"]: meta["turn"] for meta in metas}
    label_all(out, {item: "no problem" for item, turn in turn_of.items() if turn > turns})
    assert cli.main(["packets", str(folder), str(out), "--no-git"]) == 0
    return out, sorted(order.load_packets(out), key=lambda meta: meta["turn"])


# The earlier studies' code and the cards


def test_the_earlier_studies_code_is_unchanged() -> None:
    git = shutil.which("git")
    tags = subprocess.run([git or "git", "-C", str(REPOSITORY), "tag", "--list"], capture_output=True, text=True,
                          check=False).stdout.split() if git else []
    if not {"estimate-tools-v1", "defects-tools-v1"} <= set(tags):
        pytest.skip("the tags of the earlier studies' tools are not in this clone")
    for tag, folder in (("estimate-tools-v1", "src/cotejo_estimate"), ("defects-tools-v1", "src/cotejo_defects")):
        done = subprocess.run([git or "git", "-C", str(REPOSITORY), "diff", "--quiet", tag, "--", folder], check=False)
        assert done.returncode == 0, f"{folder} differs from {tag}"


def test_cards_hold_the_catalog_and_c6a_as_a_counterexample(tmp_path: Path) -> None:
    known = cards.load()
    assert len(known) == 61 and known[C6A].cls == "counterexample" and known[C6A].family == cards.FAMILY
    assert known[C6A].title == "Observe the requested outcome"
    assert known[C6A].text.startswith("### c6a · Observe the requested outcome") and "The nearest cards" in known[C6A].text
    wrong = tmp_path / "doc.md"
    wrong.write_text(cards.DOCUMENT.read_text(encoding="utf-8").replace(
        "- **Class.** Counterexample.", "- **Class.** Indication."), encoding="utf-8")
    with pytest.raises(ValueError, match="not Counterexample"):
        cards.load(wrong)


# Counting and copying the corpus


def test_project_folders_and_the_repositories_file(tmp_path: Path) -> None:
    assert corpus.project_folder("/home/x/code/a.b_c-d") == "-home-x-code-a-b-c-d"
    good = tmp_path / "good.tsv"
    good.write_text("letter\troot\nA\t/work/alpha/\nF\t/work/new\n", encoding="utf-8")
    assert corpus.read_repositories(good) == {"A": "/work/alpha", "F": "/work/new"}
    bad = tmp_path / "bad.tsv"
    bad.write_text("letter\troot\nA\t/work/alpha\nA\t/work/beta\nb\twork\n", encoding="utf-8")
    with pytest.raises(ValueError) as caught:
        corpus.read_repositories(bad)
    assert "line 3: letter A or its root is repeated" in str(caught.value)
    assert "line 4: a letter from A to Z and an absolute root are needed" in str(caught.value)


def fake_host(tmp_path: Path) -> tuple[Path, Path, Path, Path]:
    """A host folder with five sessions of /work/alpha and one of /work/beta, the file history and the files."""
    projects, history = tmp_path / "host" / "projects", tmp_path / "host" / "file-history"
    alpha, beta = projects / corpus.project_folder("/work/alpha"), projects / corpus.project_folder("/work/beta")
    later = PREVIOUS_CUT_OFF + timedelta(hours=2)  # after the estimate's cut-off and before any copy runs
    for name, start, cwd, folder in (("old", PREVIOUS_CUT_OFF - timedelta(days=3), "/work/alpha", alpha),
                                     ("copied", PREVIOUS_CUT_OFF - timedelta(days=1), "/work/alpha", alpha),
                                     ("new", later, "/work/alpha", alpha),
                                     ("future", datetime.now(timezone.utc) + timedelta(days=400), "/work/alpha", alpha),
                                     ("other", later, "/work/beta", beta)):
        transcript = Transcript(start, cwd=cwd)
        delivery(transcript, f"request of {name}", name)
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{name}.jsonl").write_text(transcript.text(), encoding="utf-8")
    (alpha / "new" / "subagents").mkdir(parents=True)
    (alpha / "new" / "subagents" / "agent-1.jsonl").write_text("{}\n", encoding="utf-8")
    (history / "new").mkdir(parents=True)
    (history / "new" / "abc@v1").write_text("old content\n", encoding="utf-8")
    repositories = tmp_path / "repositories.tsv"
    repositories.write_text("letter\troot\nA\t/work/alpha\n", encoding="utf-8")
    manifest = tmp_path / "estimate-manifest.sha256"
    manifest.write_text(f"{'0' * 64}  file-history/copied/x@v1\n{'1' * 64}  projects/-work-alpha/copied.jsonl\n"
                        f"{'2' * 64}  projects/-work-alpha/copied/subagents/agent-9.jsonl\n", encoding="utf-8")
    return projects, history, repositories, manifest


def test_the_count_reads_only_names_and_closes_at_the_size_or_the_date(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    projects, _, repositories, manifest = fake_host(tmp_path)
    in_estimate = corpus.estimate_sessions(manifest)
    assert in_estimate == {"copied"}
    found = corpus.count(projects, corpus.read_repositories(repositories), in_estimate, date(2026, 12, 20))
    assert found["by_letter"] == {"A": 3} and found["total"] == 3 and not found["closes"]
    assert found["corpus_size"] == CORPUS_SIZE
    late = corpus.count(projects, corpus.read_repositories(repositories), in_estimate, DATE_LIMIT)
    assert late["closes"] and late["reason"] == "the date limit has come"
    monkeypatch.setattr(corpus, "CORPUS_SIZE", 3)
    assert corpus.count(projects, corpus.read_repositories(repositories), in_estimate, date(2026, 12, 20))["reason"] == \
        "the count reached the corpus size"
    assert cli.main(["count", str(projects), str(repositories), str(manifest), "--today", "2026-12-20"]) == 0
    printed = capsys.readouterr().out
    assert "A 3" in printed and "request of" not in printed


def test_the_copy_keeps_later_sessions_of_the_roots_once(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    projects, history, repositories, manifest = fake_host(tmp_path)
    target = tmp_path / "private" / "observed-outcome"
    assert cli.main(["copy", str(projects), str(history), str(repositories), str(manifest), str(target)]) == 0
    printed = capsys.readouterr().out
    assert "total 1" in printed and "request of" not in printed
    summary = json.loads((target / "corpus.json").read_text(encoding="utf-8"))
    assert summary["sessions"] == 1 and summary["files"] == 3 and summary["skipped"] == {
        "other root": 1, "in the estimate's copy": 1, "started before the estimate's cut-off": 1,
        "started after this cut-off": 1, "no first timestamp": 0}
    listed = [line.split("  ", 1)[1] for line in (target / "manifest.sha256").read_text(encoding="utf-8").splitlines()]
    assert listed == ["file-history/new/abc@v1", "projects/-work-alpha/new.jsonl",
                      "projects/-work-alpha/new/subagents/agent-1.jsonl"]
    copied = target / "corpus" / "projects" / "-work-alpha" / "new.jsonl"
    assert stat.S_IMODE(copied.stat().st_mode) == 0o400 and stat.S_IMODE(target.stat().st_mode) == 0o700
    rows = list(csv.DictReader((target / "sessions.tsv").read_text(encoding="utf-8").splitlines(), delimiter="\t"))
    assert [(row["letter"], row["session"], row["subfolder"], row["file_history"]) for row in rows] == [
        ("A", "new", "yes", "yes")]
    assert corpus.cut_off_of(target / "corpus") == datetime.fromisoformat(summary["cut_off"])
    assert cli.main(["copy", str(projects), str(history), str(repositories), str(manifest), str(target)]) == 1


# Items


def test_items_read_up_to_the_recorded_cut_off(tmp_path: Path) -> None:
    folder = tmp_path / "target" / "corpus"
    session = Transcript()
    for number in range(1, 4):
        delivery(session, f"request {number}", f"change {number}")
    session.save(folder, "a")
    record_cut_off(folder, START + timedelta(minutes=7, seconds=30))  # inside turn 2, before its edit
    metas = run_items(folder, tmp_path / "run")
    assert [(meta["turn"], meta["source"]) for meta in metas] == [(1, "next-turn")]
    summary = json.loads((tmp_path / "run" / "sessions.json").read_text(encoding="utf-8"))
    assert summary[0]["events_after_cut_off"] == 11


def test_items_refuse_a_session_that_starts_before_the_estimates_cut_off(tmp_path: Path) -> None:
    folder = tmp_path / "target" / "corpus"
    early = Transcript(PREVIOUS_CUT_OFF - timedelta(hours=1))
    delivery(early, "an earlier request", "early")
    early.save(folder, "early")
    record_cut_off(folder)
    with pytest.raises(ValueError, match="early"):
        items.read_corpus(folder, check_git=False)
    (folder.parent / "corpus.json").unlink()
    with pytest.raises(FileNotFoundError, match="corpus.json"):
        items.read_corpus(folder, check_git=False)


def test_items_leave_out_scripted_sessions_and_keep_their_ids(tmp_path: Path) -> None:
    folder = corpus_of(tmp_path, turns=6)
    first = run_items(folder, tmp_path / "one")
    second = run_items(folder, tmp_path / "two")
    assert [(meta["item"], meta["session"], meta["turn"]) for meta in first] == \
           [(meta["item"], meta["session"], meta["turn"]) for meta in second]
    assert {meta["session"] for meta in first} == {"a"}
    sessions = json.loads((tmp_path / "one" / "sessions.json").read_text(encoding="utf-8"))
    assert {item["session"]: item["excluded"] for item in sessions}["c"] == "not started by a person"


def test_items_show_the_agent_message_that_the_opening_message_answers(tmp_path: Path) -> None:
    metas = run_items(corpus_of(tmp_path, turns=3, next_session=False, sdk=False), tmp_path / "run")
    by_turn = {meta["turn"]: meta["item"] for meta in metas}
    first = (tmp_path / "run" / "items" / by_turn[1] / "item.md").read_text(encoding="utf-8")
    second = (tmp_path / "run" / "items" / by_turn[2] / "item.md").read_text(encoding="utf-8")
    assert "## The agent's last message before turn 1, which the opening message may answer" in first
    assert "None: turn 1 is the session's first." in first
    heading = "## The agent's last message before turn 2, which the opening message may answer"
    assert heading in second and second.index(heading) < second.index("## The person's message that opened turn 2")
    assert second.index("Done: change 1.") < second.index("follow-up 2: the total fails")
    assert items.tail("abcdef", 4) == "[… the first 2 characters are left out]\ncdef" and items.tail("abc", 4) == "abc"


def test_labels_need_the_observable_answer(tmp_path: Path) -> None:
    meta = {"item": "I0001"}
    good = {"item": "I0001", "label": "no problem", "observable": "unclear", "reason": "a new request"}
    assert items.check_label(meta, good) == []
    assert items.check_label(meta, {**good, "observable": "maybe"}) == [
        "its observable 'maybe' is not yes, no or unclear"]
    old = {key: value for key, value in good.items() if key != "observable"}
    assert items.check_label(meta, old)[0].startswith("its keys are")
    run_items(corpus_of(tmp_path), tmp_path / "run")
    with pytest.raises(ValueError, match="no label.json"):
        items.load_labels(tmp_path / "run", items.load_metas(tmp_path / "run"))


# Prompts


def test_both_prompts_quote_the_definitions_and_not_the_rules() -> None:
    first, second = prompts.render_first(), prompts.render_second()
    for text in (first, second):
        assert "## 4. Definitions" in text and "**Escaped defect.**" in text and "## 5. Definitions" in text
        assert "**c6a would have caught it**" in text and "**Observable outcome.**" in text
        assert "## 6." not in text and "## 7." not in text and "Favorable" not in text
    assert '"observable": "yes | no | unclear"' in first and "### c6a" not in first
    assert "read with the agent's last message before the turn" in first and "**A request.**" in first
    assert "### c6a · Observe the requested outcome" in second and '"observation_kind"' in second
    assert "with the proposals of the agent that they accept" in second
    assert "read each of the person's messages in the packet with the\n    agent's message before it" in second
    assert str(cards.DOCUMENT.parent) in second and "DOCS_PATH" not in second
    assert "with the files that Git ignores as the session left\n    them" in second
    assert str(cards.catalog.CATALOG) in second and "CATALOG_PATH" not in second
    for text in (first, second):  # §5 defines the request-blind run since the second amendment
        assert "**A request-blind run.**" in text and "**A request-blind run would have shown it**" in text
    assert '"request_blind": "yes | no | unclear | n/a"' in second and "request_blind" not in first
    assert "- **A request-blind run.** Say in `request_blind`" in second
    assert "in `request_blind` and in\n`observation_kind`" in second


# Packets


def test_packets_hold_the_earlier_messages_of_the_session(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    folder = tmp_path / "target" / "corpus"
    session = Transcript()
    session.prompt("please plan a json option for the report command")
    session.say("Here is a plan.")
    session.prompt("now a second note about the plan")
    session.say("Noted.")
    delivery(session, "add the json option to the report command", "json option")
    delivery(session, "the json option still prints the table", "fix")
    session.save(folder, "a")
    record_cut_off(folder)
    out = tmp_path / "run"
    metas = run_items(folder, out)
    assert [meta["turn"] for meta in metas] == [3]
    label_all(out)
    assert cli.main(["packets", str(folder), str(out), "--no-git"]) == 0
    chosen = order.load_packets(out)
    assert [meta["packet"] for meta in chosen] == ["P001"] and chosen[0]["earlier_messages"] == 2
    text = (out / "packets" / "P001" / "packet.md").read_text(encoding="utf-8")
    earlier = text.index("## The person's earlier messages in the session, with the agent's messages they answer, "
                         "before turn 3")
    assert earlier < text.index("## Delivery turn 3") and text.index("## The item") < earlier
    order_of = [text.index(part, earlier) for part in (
        "please plan a json option", "### The agent's last message before turn 2", "Here is a plan.",
        "now a second note", "### The agent's last message before turn 3, which the item's opening message may answer",
        "Noted.", "## Delivery turn 3")]
    assert order_of == sorted(order_of)
    assert (out / "second-prompt.md").read_text(encoding="utf-8") == prompts.render_second()
    shutil.rmtree(out / "packets")
    monkeypatch.setattr(packets, "EARLIER_TOTAL_CAP", 60)  # the last agent message and one pair fit
    assert cli.main(["packets", str(folder), str(out), "--no-git"]) == 0
    text = (out / "packets" / "P001" / "packet.md").read_text(encoding="utf-8")
    assert "[The 1 earliest of the 2 earlier messages of the person, and the agent's messages they answer, are " \
           "left out for space." in text
    assert "please plan a json option" not in text.split("## The person's earlier messages", 1)[1].split(
        "## Delivery turn 3", 1)[0]
    assert "now a second note" in text and "Here is a plan." in text and "Noted." in text


def test_packets_need_every_label(tmp_path: Path) -> None:
    folder = corpus_of(tmp_path)
    out = tmp_path / "run"
    run_items(folder, out)
    assert cli.main(["packets", str(folder), str(out), "--no-git"]) == 1
    assert not (out / "packets").exists()


# The second classification and the order


def test_classifications_need_c6a_observation() -> None:
    meta = {"packet": "P001", "other_packets": ["P002 (delivery turn 4)"]}
    known = cards.load()
    assert order.check_classification(meta, classify("P001", named=[C6A, "c2k"]), known) == []
    assert order.check_classification(meta, classify("P001", defect="no"), known) == []
    assert order.check_classification(meta, classify("P001", kind="none"), known) == []
    assert order.check_classification(meta, classify("P001", named=[C6A], kind="none"), known) == [
        "it names c6a, but says that no observation follows from the requests"]
    wrong = classify("P001", named=[C6A])
    wrong["cards"][0]["class"] = "verdict at closure"
    assert order.check_classification(meta, wrong, known) == [
        "card 1: c6a is a counterexample, not a 'verdict at closure'"]
    odd = classify("P001")
    odd["observation_kind"] = "log"
    odd["observation"] = " "
    assert order.check_classification(meta, odd, known) == [
        "observation_kind 'log' is not one of ['api', 'command', 'document', 'external state', 'none', 'page']",
        "its observation is empty"]
    quiet = classify("P001", defect="no")
    quiet["observation"] = "run it"
    assert order.check_classification(meta, quiet, known) == ["it holds no escaped defect, but answers c6a's observation"]
    old = classify("P001")
    del old["observation_kind"]
    assert order.check_classification(meta, old, known)[0].startswith("its keys are")


def test_classifications_need_the_request_blind_answer() -> None:
    meta = {"packet": "P001", "other_packets": []}
    known = cards.load()
    for blind in ("yes", "no", "unclear"):
        assert order.check_classification(meta, classify("P001", named=[C6A], blind=blind), known) == []
    for blind in ("maybe", "n/a"):
        assert order.check_classification(meta, classify("P001", blind=blind), known) == [
            f"request_blind {blind!r} is not yes, no or unclear"]
    quiet = classify("P001", defect="no")
    quiet["request_blind"] = "no"
    assert order.check_classification(meta, quiet, known) == [
        "it holds no escaped defect, but answers the request-blind run"]
    before = classify("P001")  # a classification written with the tools of outcome-tools-v1
    del before["request_blind"]
    assert order.check_classification(meta, before, known)[0].startswith("its keys are")


def test_a_group_is_request_blind_if_any_of_its_packets_is() -> None:
    metas = [{"packet": f"P00{number}", "turn": number, "item": f"I000{number}", "session": "a"}
             for number in range(1, 7)]
    classes = {"P001": classify("P001", blind="no"), "P002": classify("P002", blind="yes", same_as="P001"),
               "P003": classify("P003", blind="no"), "P004": classify("P004", blind="unclear", same_as="P003"),
               "P005": classify("P005", blind="no"), "P006": classify("P006", defect="no")}
    found = {group["packet"]: group for group in order.groups(metas, classes)}
    assert {packet: group["request_blind"] for packet, group in found.items()} == {
        "P001": "yes", "P003": "unclear", "P005": "no", "P006": "n/a"}
    assert found["P001"]["packets"] == ["P001", "P002"] and found["P003"]["packets"] == ["P003", "P004"]


def test_the_order_leads_with_c6a_then_cards_then_draws(tmp_path: Path) -> None:
    out, chosen = pipeline(tmp_path, turns=26, quiet=NO_PROBLEM_DRAW + 4)
    ids = [meta["packet"] for meta in chosen]
    decided: dict[str, dict[str, Any]] = {}
    for number, packet in enumerate(ids):
        if number < 12:  # 12 packets name c6a; the 12th is the same defect as the 11th
            decided[packet] = classify(packet, named=[C6A, "c3f"] if number < 3 else [C6A],
                                       same_as=ids[10] if number == 11 else "")
        elif number < 21:  # 9 more name c3f alone, so c3f has 12 candidates
            decided[packet] = classify(packet, named=["c3f"])
        elif number < 23:  # neither c6a nor a card
            decided[packet] = classify(packet, kind="none")
        elif number == 23:
            decided[packet] = classify(packet, beyond="no", named=[C6A])  # not a candidate, and it names c6a
        else:
            decided[packet] = classify(packet, defect="no")
    write_classifications(out, decided)
    assert cli.main(["order", str(out)]) == 0
    rows = json.loads((out / "review" / "order.json").read_text(encoding="utf-8"))
    assert Counter(row["part"] for row in rows) == {"c6a": 11, "card": 9, "not-c6a": 2, "no-problem": NO_PROBLEM_DRAW}
    assert [row["part"] for row in rows][:11] == ["c6a"] * 11 and {row["card"] for row in rows[11:20]} == {"c3f"}
    joined = next(row for row in rows if row["packet"] == ids[10])
    assert joined["group"] == ids[11] and ids[11] not in {row["packet"] for row in rows}
    quiet = [row for row in rows if row["part"] == "no-problem"]
    assert {row["classified_observable"] for row in quiet} == {"yes"} and all(row["packet"] == "" for row in quiet)
    with pytest.raises(FileExistsError):
        order.write(out)
    metas = order.load_packets(out)
    rebuilt = order.build_order(order.groups(metas, order.load_classifications(out, metas)),
                                items.load_labels(out, items.load_metas(out)))
    assert [row["packet"] or row["item"] for row in rebuilt] == [row["packet"] or row["item"] for row in rows]
    groups = json.loads((out / "review" / "groups.json").read_text(encoding="utf-8"))
    assert {group["observation_kind"] for group in groups if C6A in group["cards"]} == {"command"}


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


def twelve_candidates(tmp_path: Path, also: str = "") -> tuple[Path, list[dict[str, Any]]]:
    """Twelve packets naming c6a, and `also` if given: a session of 13 delivery turns, the last without a follow-up."""
    out, chosen = pipeline(tmp_path, turns=13)
    assert len(chosen) == 12
    named = [C6A] + ([also] if also else [])
    write_classifications(out, {meta["packet"]: classify(meta["packet"], named=named) for meta in chosen})
    assert cli.main(["order", str(out)]) == 0
    return out, json.loads((out / "review" / "order.json").read_text(encoding="utf-8"))


def test_ten_confirmed_defects_of_c6a_are_favorable(tmp_path: Path) -> None:
    out, rows = twelve_candidates(tmp_path)
    answers = {row["review_id"]: {"defect": "yes", "beyond": "yes", "cards": C6A, "minutes": "2,5"} for row in rows[:10]}
    fill(out, answers)
    result = table.write(out, letters_file(tmp_path))
    assert result["outcome"] == "favorable" and result["q"] == {C6A: 10} and result["minutes"] == 25.0
    assert result["c6a"] == {"candidates": 12, "q": 10, "unchecked": 2, "q_undeclared": 10, "rows_answered": 10,
                             "kinds": {"command": 10}, "request_blind": {"no": 10}}
    assert result["request_blind_of_escaped"] == {"no": 12}
    assert (out / "results" / "table.md").read_text(encoding="utf-8").startswith("# Card c6a on later real sessions")


def test_only_c6a_decides_the_outcome(tmp_path: Path) -> None:
    out, rows = twelve_candidates(tmp_path, also="c3f")
    answers = {row["review_id"]: {"defect": "yes", "beyond": "yes", "cards": "c3f"} for row in rows[:10]}
    answers.update({row["review_id"]: {"defect": "no"} for row in rows[10:]})
    fill(out, answers)
    result = table.compute(out, table.read_letters(letters_file(tmp_path)))
    assert result["q"] == {"c3f": 10} and result["c6a"]["q"] == 0 and result["outcome"] == "unfavorable"
    assert result["catalog_cards"]["c3f"] == {"class": "counterexample", "family": "Diagnosis and experiments",
                                              "candidates": 12, "q": 10}
    assert result["repositories"]["A"]["outcome_without"] == "unfavorable"


def test_same_defects_count_once_and_an_open_c6a_is_inconclusive(tmp_path: Path) -> None:
    out, rows = twelve_candidates(tmp_path)
    answers = {row["review_id"]: {"defect": "yes", "beyond": "yes", "cards": C6A} for row in rows[:10]}
    answers[rows[9]["review_id"]]["same_as"] = rows[8]["review_id"]
    fill(out, answers)
    result = table.compute(out, table.read_letters(letters_file(tmp_path)))
    assert result["q"] == {C6A: 9} and result["open"] == {C6A: 2} and result["outcome"] == "inconclusive"
    assert result["c6a"]["kinds"] == {"command": 9}


def test_the_table_reports_the_request_blind_run(tmp_path: Path) -> None:
    out, chosen = pipeline(tmp_path, turns=13)
    blinds = ["yes"] * 4 + ["unclear"] + ["no"] * 7
    write_classifications(out, {meta["packet"]: classify(meta["packet"], named=[C6A], blind=blind)
                                for meta, blind in zip(chosen, blinds)})
    assert cli.main(["order", str(out)]) == 0
    rows = json.loads((out / "review" / "order.json").read_text(encoding="utf-8"))
    blind_of = {group["packet"]: group["request_blind"]
                for group in json.loads((out / "review" / "groups.json").read_text(encoding="utf-8"))}
    answers = {row["review_id"]: {"defect": "yes", "beyond": "yes", "cards": C6A} for row in rows[:10]}
    joined = next(index for index in range(9) if blind_of[rows[index]["packet"]] != blind_of[rows[9]["packet"]])
    answers[rows[9]["review_id"]]["same_as"] = rows[joined]["review_id"]  # the task owner joins two answers
    assert [row["part"] for row in rows] == ["c6a"] * 12  # every item went on, so no item is drawn
    fill(out, answers)
    result = table.write(out, letters_file(tmp_path))
    expected: Counter[str] = Counter()
    for index in range(9):
        given = {blind_of[rows[index]["packet"]]} | ({blind_of[rows[9]["packet"]]} if index == joined else set())
        expected[next(value for value in ("yes", "unclear", "no") if value in given)] += 1
    assert result["c6a"]["q"] == 9 and result["c6a"]["request_blind"] == dict(sorted(expected.items()))
    assert sum(result["c6a"]["request_blind"].values()) == result["c6a"]["q"]
    assert result["request_blind_of_escaped"] == {"no": 7, "unclear": 1, "yes": 4}
    assert {entry["request_blind"] for entry in result["descriptions"]} == {"yes", "unclear", "no"}
    text = (out / "results" / "table.md").read_text(encoding="utf-8")
    assert "Whether a request-blind run would also have shown each defect that c6a catches" in text
    assert "- A request-blind run would have shown, of the escaped defects, from the classification: no 7, " \
           "unclear 1, yes 4" in text
    assert "; request-blind run: unclear)" in text


def test_a_catch_found_only_in_a_drawn_item_is_not_classified(tmp_path: Path) -> None:
    out, rows = pipeline(tmp_path, turns=2, quiet=3)
    write_classifications(out, {meta["packet"]: classify(meta["packet"], named=[C6A], blind="yes") for meta in rows})
    assert cli.main(["order", str(out)]) == 0
    order_rows = json.loads((out / "review" / "order.json").read_text(encoding="utf-8"))
    first = next(row["review_id"] for row in order_rows if row["part"] == "c6a")
    drawn = next(row["review_id"] for row in order_rows if row["part"] == "no-problem")
    fill(out, {first: {"defect": "yes", "beyond": "yes", "cards": C6A},
               drawn: {"defect": "yes", "beyond": "yes", "cards": C6A, "observable": "yes"}})
    result = table.compute(out, table.read_letters(letters_file(tmp_path)))
    assert result["c6a"]["q"] == 2 and result["c6a"]["request_blind"] == {"not classified": 1, "yes": 1}


def test_the_sheet_is_read_strictly(tmp_path: Path) -> None:
    out, rows = pipeline(tmp_path, turns=2, quiet=3)
    write_classifications(out, {meta["packet"]: classify(meta["packet"], named=[C6A]) for meta in rows})
    assert cli.main(["order", str(out)]) == 0
    order_rows = json.loads((out / "review" / "order.json").read_text(encoding="utf-8"))
    first = next(row["review_id"] for row in order_rows if row["part"] == "c6a")
    quiet = [row["review_id"] for row in order_rows if row["part"] == "no-problem"]
    fill(out, {first: {"defect": "yes", "beyond": "yes", "cards": "c6a;c9z", "observable": "yes"},
               quiet[0]: {"defect": "no"}, quiet[1]: {"defect": "no", "observable": "maybe", "minutes": "two"}})
    with pytest.raises(ValueError) as caught:
        table.compute(out, {})
    message = str(caught.value)
    for expected in ("only a no-problem row answers observable", "c9z is not a card",
                     "a no-problem row needs an answer in observable", "observable 'maybe'", "minutes 'two'"):
        assert expected in message
    sheet = out / "review" / "check.csv"
    sheet.write_text(sheet.read_text(encoding="utf-8").replace(",", ";"), encoding="utf-8")
    with pytest.raises(ValueError, match="separated by ';'"):
        table.compute(out, {})


def test_the_owners_observable_answers_are_compared(tmp_path: Path) -> None:
    out, rows = pipeline(tmp_path, turns=2, quiet=3)
    write_classifications(out, {meta["packet"]: classify(meta["packet"], defect="no") for meta in rows})
    assert cli.main(["order", str(out)]) == 0
    order_rows = json.loads((out / "review" / "order.json").read_text(encoding="utf-8"))
    quiet = [row["review_id"] for row in order_rows if row["part"] == "no-problem"]
    fill(out, {quiet[0]: {"defect": "no", "observable": "yes"}, quiet[1]: {"defect": "no", "observable": "no"}})
    result = table.compute(out, table.read_letters(letters_file(tmp_path)))
    assert result["observable_checked"] == {"rows": 2, "agree": 1}
    assert result["items_by_observable"] == {"yes": 4, "no": 0, "unclear": 0}  # the fifth turn has no follow-up
    assert result["outcome"] == "unfavorable" and result["c6a"]["candidates"] == 0


# The review page


def test_the_review_page_holds_every_row_the_document_and_the_card(tmp_path: Path) -> None:
    out, rows = twelve_candidates(tmp_path, also="c3f")
    page = review.write(out).read_text(encoding="utf-8")
    for row in rows:
        assert f'id="{row["review_id"]}"' in page
    assert "How to check" in page and "Reopening: a card that observes the requested outcome" in page
    assert "c6a · Observe the requested outcome" in page and "c3f · Compare cases outside the requested change" in page
    assert page.count('data-card="c6a"') == len(rows) and "c6a&#x27;s observation" not in page
    assert "<b>c6a's observation</b> (command)" in page
    assert 'const LEADING = ["c6a"]' in page and f"const THRESHOLD = {Q_THRESHOLD}" in page
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed: the page's scripts are not compiled")
    for number, script in enumerate(re.findall(r"<script>(.*?)</script>", page, re.S)):
        path = tmp_path / f"script-{number}.js"
        path.write_text(script, encoding="utf-8")
        assert subprocess.run([node, "--check", str(path)], capture_output=True, check=False).returncode == 0


def test_the_page_counts_c6a_and_needs_the_observable_answer(tmp_path: Path) -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")
    blank = {column: "" for column in order.COLUMNS}
    rows = [{**blank, "review_id": f"R00{number}", "part": "c6a", "card": C6A, "classified_cards": C6A,
             "classified_defect": "yes", "classified_beyond": "yes"} for number in range(1, 5)]
    rows.append({**blank, "review_id": "R005", "part": "no-problem", "item": "I0001", "classified_observable": "no"})
    answers = {"R001": {"defect": "yes", "beyond": "yes", "cards": C6A, "minutes": "1,5"},
               "R002": {"defect": "yes", "beyond": "yes", "cards": C6A, "same_as": "R001"},
               "R003": {"defect": "no", "notes": 'two "quoted"\nlines'},
               "R005": {"defect": "no"}}
    script = (f"const ROWS = {json.dumps(rows)}; const COLUMNS = {json.dumps(order.COLUMNS)}; const CAP = 180;"
              f"const THRESHOLD = 3; const LEADING = ['c6a']; const PAGE_ID = 'test';"
              "const localStorage = {getItem() { return null; }, setItem() {}};"
              "const elements = {};"
              "const document = {getElementById(id) { return elements[id] || (elements[id] = "
              "{textContent: '', classList: {toggle() {}}}); }};"
              + review.LOGIC + f"state = {json.dumps(answers)}; refresh();"
              "const before = elements['status-rows'].textContent;"
              "state.R005.observable = 'no'; refresh();"
              "console.log(JSON.stringify({before, rows: elements['status-rows'].textContent,"
              " cards: elements['status-cards'].textContent, csv: buildCsv()}));")
    path = tmp_path / "logic.js"
    path.write_text(script, encoding="utf-8")
    done = subprocess.run([node, str(path)], capture_output=True, text=True, check=True)
    result = json.loads(done.stdout)
    assert result["before"] == "3 of 5 rows answered · 1.5 of 180 minutes"
    assert result["rows"] == "4 of 5 rows answered · 1.5 of 180 minutes"
    assert result["cards"] == "c6a: 1 confirmed, 1 to check (cannot reach 3)"
    sheet = list(csv.DictReader(result["csv"].splitlines(keepends=True)))
    assert [row["defect"] for row in sheet] == ["yes", "yes", "no", "", "no"]
    assert sheet[4]["observable"] == "no" and sheet[2]["notes"] == 'two "quoted"\nlines'
