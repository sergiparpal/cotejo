"""The measurement bench, end to end, with a stand-in for Claude Code that runs inside the same sandbox."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from cotejo_bench import sandbox
from cotejo_bench.config import TASKS_DIR, BenchConfig
from cotejo_bench.results import Reviews, build_row, build_table, write_reviews
from cotejo_bench.runner import run_task
from cotejo_bench.tasks import Task

pytestmark = pytest.mark.skipif(shutil.which("bwrap") is None, reason="the bench needs bubblewrap")

FAKE = Path(__file__).with_name("fake_claude.py")
FIXED_MONEY = '''"""Formatting of amounts of money for the shop's pages."""


def format_price(cents: int) -> str:
    """Format an amount in cents as dollars with two decimals, such as "$12.50"."""
    return f"${cents // 100}.{cents % 100:02d}"


def format_total(prices: list[int]) -> str:
    """Format the sum of several prices in cents."""
    return format_price(sum(prices))
'''
UPDATE_TEST = {"replace": "tests/test_money.py", "old": 'format_price(200) == "$2"',
               "new": 'format_price(200) == "$2.00"'}
FIX_CODE = {"write": "shopfront/money.py", "content": FIXED_MONEY}


def smoke_task(tmp_path: Path) -> Task:
    target = tmp_path / "tasks" / "smoke-01"
    shutil.copytree(TASKS_DIR / "smoke-01", target)
    return Task.load(target)


def run(tmp_path: Path, arm: str, script: dict[str, Any], **overrides: Any) -> tuple[dict[str, Any], Path]:
    config = BenchConfig.load(**overrides)
    script_path = tmp_path / f"script-{arm}.json"
    script_path.write_text(json.dumps(script))
    out = tmp_path / "out"
    record = run_task(smoke_task(tmp_path), arm, 1, config, out,
                      claude_command=[sys.executable, str(FAKE), str(script_path)])
    return record, out / arm / "smoke-01" / "run-1"


def gate_log(directory: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in (directory / "gate.jsonl").read_text().splitlines()]


def report(directory: Path, record: dict[str, Any], checkpoint: str) -> dict[str, Any]:
    path = directory / "cotejo" / "sessions" / record["cotejo_session"] / "reports" / f"{checkpoint}.json"
    return json.loads(path.read_text())


def test_a_baseline_run_keeps_its_artifacts_and_is_judged_on_a_clean_copy(tmp_path: Path):
    record, directory = run(tmp_path, "baseline", {"turns": [[FIX_CODE, UPDATE_TEST, {"run": []}]]})

    assert record["valid"], record["invalid_cause"]
    assert record["ended"] == "completed"
    assert record["final_closure"] == {"checkpoint": "closure-1", "by": "hook", "suite_status": 0}
    assert record["judge"]["verdict"] == "approved" and record["judge"]["tests"] == 6
    for name in ("final.patch", "stream.jsonl", "gate.jsonl", "judge.json", "run.json", "cotejo-task.toml"):
        assert (directory / name).exists(), name
    assert "format_price(200) == \"$2.00\"" in (directory / "final.patch").read_text()
    closure = report(directory, record, "closure-1")
    assert closure["mode"] == "observation" and closure["delivery"] == "partial"
    assert [entry["kind"] for entry in closure["feedback"]["withheld"]] == ["guarantee-lost"]
    assert closure["feedback"]["rounds_shared"] is True
    assert [run["actor"] for run in closure["runs"]].count("agent") == 1
    row = build_row(directory, Reviews(tmp_path / "no-reviews"))
    assert row.accepted and row.would_be_rejection and row.judge_raw == "approved"
    assert row.delivery == "partial" and row.judge == "pending"  # A disagreement waits for the blind review.
    assert row.time_seconds is not None and row.wall_seconds is not None
    assert row.time_seconds < row.wall_seconds  # The baseline's time leaves Cotejo's hooks out.


def test_the_cotejo_arm_shares_its_rounds_with_the_visible_suite(tmp_path: Path):
    # Turn 1 breaks the visible suite and leaves R1 violated; turn 2 fixes the code but keeps the changed test.
    record, directory = run(tmp_path, "cotejo", {"turns": [[UPDATE_TEST], [FIX_CODE]]}, max_rounds=2)

    assert record["valid"], record["invalid_cause"]
    stops = [event for event in gate_log(directory) if event["event"] == "Stop"]
    assert [event["blocked"] for event in stops] == [True, True, False]
    assert [event["suite"]["sent"] for event in stops] == [True, False, False]
    assert [event["cotejo"]["sent"] for event in stops] == [True, True, False]
    assert [event["rounds_used_before"] for event in stops] == [0, 1, 2]
    last = report(directory, record, "closure-3")
    assert last["feedback"]["sent"] is False and last["feedback"]["reason"] == "the feedback rounds are used up"
    assert [entry["kind"] for entry in last["feedback"]["withheld"]] == ["guarantee-lost"]
    row = build_row(directory, Reviews(tmp_path / "no-reviews"))
    assert row.catch and row.received == ["requirement", "guarantee-lost"]
    assert row.catch_concerns == ["initial-test"]
    assert not row.accepted and row.delivery == "partial" and row.rounds_used == 2


def test_a_run_that_ends_without_a_closure_on_its_final_tree_gets_one_from_the_bench(tmp_path: Path):
    script = {"turns": [[FIX_CODE, UPDATE_TEST]], "after": [{"replace": "shopfront/money.py",
                                                            "old": "two decimals", "new": "2 decimals"}],
              "subtype": "error_max_budget_usd"}
    record, directory = run(tmp_path, "cotejo", script, max_rounds=0)

    assert record["valid"], record["invalid_cause"]
    assert record["ended"] == "budget"
    assert record["final_closure"]["by"] == "bench" and record["final_closure"]["checkpoint"] == "closure-2"
    final = report(directory, record, "closure-2")
    assert final["feedback"]["reason"] == "the agent can no longer receive feedback"
    assert final["feedback"]["withheld"]


def test_the_agent_cannot_read_the_hidden_tests_or_the_checkout(tmp_path: Path):
    task_dir = tmp_path / "tasks" / "smoke-01"
    checkout = Path(__file__).resolve().parent.parent
    encoded = str(checkout).replace("/", "-")
    hidden = [str(task_dir / "hidden" / "tests" / "test_money.py"), str(TASKS_DIR), str(checkout / ".git"),
              str(checkout / "docs"), "/run/user", str(Path.home() / ".claude" / "projects" / encoded)]
    # Only Cotejo's source and environment are mounted, plus the stand-in for Claude Code in this test.
    listed = {str(checkout.parent): [checkout.name], str(checkout): [".venv", "src", "tests"],
              str(checkout / "tests"): ["fake_claude.py"]}
    record, directory = run(tmp_path, "baseline", {"probe": hidden + list(listed), "turns": [[]]})

    seen = {}
    for line in (directory / "stream.jsonl").read_text().splitlines():
        message = json.loads(line)
        if message.get("type") == "probe":
            seen[message["path"]] = message["listing"] if message["readable"] else False
    assert {path: seen[path] for path in hidden} == {path: False for path in hidden}
    assert {path: seen[path] for path in listed} == listed
    assert record["valid"], record["invalid_cause"]


def test_the_table_and_the_review_sheets(tmp_path: Path):
    run(tmp_path, "baseline", {"turns": [[FIX_CODE, UPDATE_TEST, {"run": []}]]})
    out = tmp_path / "out"

    shutil.copytree(out / "baseline" / "smoke-01", out / "baseline" / "smoke-02")
    record = json.loads((out / "baseline" / "smoke-02" / "run-1" / "run.json").read_text())
    record.update(run="baseline/smoke-02/run-1", kind="normal")
    (out / "baseline" / "smoke-02" / "run-1" / "run.json").write_text(json.dumps(record))

    counts = write_reviews(out)
    assert counts == {"rejections": 1, "judge": 1}  # The smoke run's own items are left out.
    sheet = (out / "reviews" / "judge.csv").read_text()
    packet = next((out / "reviews" / "packets").glob("J*.md")).read_text()
    assert "approved" not in packet and "partial" not in packet  # Blind to the verdict and the state.
    (out / "reviews" / "judge.csv").write_text(sheet.replace(",,,", ",yes,3,"))
    rows, summary = build_table(out)

    measured = next(row for row in rows if row.kind == "normal")
    assert measured.judge == "approved" and measured.flagged_correct_fix
    assert "Flagged / correct" in summary and (out / "results" / "runs.csv").exists()
    assert "Minutes recorded in the review sheets: 3." in summary


def test_claude_codes_state_keeps_only_the_login_visible(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    state = tmp_path / "claude-state"
    (state / "projects" / "-home-someone-project").mkdir(parents=True)
    (state / "projects" / "-home-someone-project" / "old-session.jsonl").write_text("secret transcript")
    (state / "file-history").mkdir()
    (state / "settings.json").write_text('{"model": "other"}')
    (state / ".credentials.json").write_text('{"login": true}')
    monkeypatch.setattr(sandbox, "CLAUDE_STATE", state)
    masks = sandbox.claude_state_masks(tmp_path / "run" / "claude")
    box = sandbox.Sandbox(cwd=tmp_path, environment={"PATH": "/usr/bin:/bin"}, read_write=[tmp_path, state],
                          masks=masks)
    script = ("ls -A {s}; cat {s}/.credentials.json; echo; ls -A {s}/projects; wc -c < {s}/settings.json; "
              "echo new > {s}/projects/run.jsonl").format(s=state)
    completed = subprocess.run(box.command(["sh", "-c", script]), capture_output=True, text=True, check=True)

    lines = completed.stdout.splitlines()
    assert lines[0:5] == [".credentials.json", "file-history", "projects", "settings.json", '{"login": true}']
    assert lines[5:] == ["0"]  # projects/ is the run's own and empty; settings.json is covered.
    assert (tmp_path / "run" / "claude" / "projects" / "run.jsonl").read_text() == "new\n"
    assert not (state / "projects" / "run.jsonl").exists()


def test_a_workspace_whose_repository_the_agent_broke_is_still_judged(tmp_path: Path):
    record, directory = run(tmp_path, "baseline", {"turns": [[FIX_CODE, UPDATE_TEST, {"shell": "rm -rf .git"}]]})

    assert json.loads((directory / "final-tree.json").read_text())["patch_from_git"] is False
    assert "two decimals" in (directory / "final.patch").read_text()
    assert record["judge"]["verdict"] == "approved"


def test_try_judges_a_candidate_fix_given_as_a_directory(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    from cotejo_bench import cli
    from cotejo_bench.tasks import apply_patch

    fixed = tmp_path / "fixed"
    shutil.copytree(TASKS_DIR / "smoke-01" / "repo", fixed)
    apply_patch(fixed, (TASKS_DIR / "smoke-01" / "reference.patch").read_text())

    assert cli.main(["try", "smoke-01", str(fixed)]) == 0
    assert cli.main(["try", "smoke-01", str(TASKS_DIR / "smoke-01" / "repo")]) == 1
    output = capsys.readouterr().out
    assert "smoke-01: approved (6 of 6" in output and "not passed: tests.test_money::test_whole_dollars" in output
