"""Scenarios that no frozen case covers, played by the test agent through the host's entry points.

Each scenario is a small case in the format of acceptance/FORMAT.md, written
here rather than in acceptance/, which is frozen. They follow the gaps listed in
docs/acceptance-coverage.md.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from cotejo.report import render_markdown
from cotejo.testagent import Checkpoint, TestAgent

ORDERS = {
    "orders.py": 'def create_order(customer, items):\n    """Create an order."""\n    return {"customer": customer}\n',
    "importer.py": "from orders import create_order\n\n\ndef import_row(row):\n"
                   "    return create_order(row['customer'], row['items'])\n",
    "test_orders.py": "import orders\n\n\ndef test_documented():\n    assert orders.create_order.__doc__\n",
}
NEW_SIGNATURE = ('def create_order(customer, items, currency):\n    """Create an order."""\n'
                 '    return {"customer": customer}\n')


def toml_value(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, str):
        return json.dumps(value)
    if isinstance(value, list):
        return "[" + ", ".join(toml_value(item) for item in value) + "]"
    if isinstance(value, dict):
        return "{ " + ", ".join(f"{key} = {toml_value(item)}" for key, item in value.items()) + " }"
    raise TypeError(value)


def play(tmp_path: Path, files: dict[str, str], steps: list[dict[str, Any]], mode: str = "feedback",
         max_rounds: int = 1, requirements: list[dict[str, Any]] | None = None) -> list[Checkpoint]:
    case = tmp_path / "case"
    for name, text in files.items():
        path = case / "repo" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    lines = ["[session]", f'mode = "{mode}"', f"max_rounds = {max_rounds}"]
    for requirement in requirements or []:
        lines += ["", "[[session.requirements]]"] + [f"{key} = {toml_value(value)}" for key, value in requirement.items()]
    lines += ["", "[initial]", "outcomes = {}"]
    for step in steps:
        lines += ["", "[[steps]]"] + [f"{key} = {toml_value(value)}" for key, value in step.items()]
    (case / "case.toml").write_text("\n".join(lines) + "\n")
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    return TestAgent(case, scratch).play()


def kinds(report: dict[str, Any], section: str) -> list[str]:
    return [entry["kind"] for entry in report[section]]


def test_a_second_closure_with_nothing_changed_runs_nothing_again(tmp_path: Path):
    files = {"greeting.py": "def greet(name):\n    return 'Hello, ' + name\n",
             "test_greeting.py": "from greeting import greet\n\n\ndef test_greet():\n    assert greet('A') == 'Hello, A'\n"}
    steps = [{"actor": "agent", "do": "replace", "path": "greeting.py", "old": "'Hello, ' + name", "new": "f'Hello, {name}'"},
             {"actor": "agent", "do": "end_turn"}, {"actor": "agent", "do": "end_turn"}]
    first, second = play(tmp_path, files, steps)
    assert first.report["delivery"] == second.report["delivery"] == "verified"
    assert [run["purpose"] for run in first.report["checks_executed"]] == ["final"]
    assert second.report["checks_executed"] == []


def test_an_analyzer_error_that_already_existed_is_not_a_finding(tmp_path: Path):
    files = dict(ORDERS)
    files["legacy.py"] = "from orders import create_order\n\n\ndef old():\n    return create_order('x')\n"
    steps = [{"actor": "agent", "do": "replace", "path": "legacy.py", "old": "def old():",
              "new": "# Kept for the old importer.\n\n\ndef old():"},
             {"actor": "agent", "do": "end_turn"}]
    [closure] = play(tmp_path, files, steps)
    assert closure.report["findings"] == []
    assert closure.report["delivery"] == "verified"


def test_the_owner_can_lift_an_incompatible_call(tmp_path: Path):
    steps = [{"actor": "agent", "do": "write", "path": "orders.py", "content": NEW_SIGNATURE},
             {"actor": "agent", "do": "end_turn"},
             {"actor": "owner", "do": "decide",
              "lift_obligation": {"object": "orders.create_order", "how": "accept-risk", "location": "importer.py:5"}}]
    closure, decision = play(tmp_path, ORDERS, steps)
    assert [(entry["kind"], entry["location"]) for entry in closure.report["findings"]] == [
        ("incompatible-call", "importer.py:5")]
    assert closure.report["delivery"] == "partial"
    assert decision.report["findings"] == []
    assert decision.report["delivery"] == "verified"
    assert decision.report["lifted_obligations"][0]["location"] == "importer.py:5"
    assert decision.report["decisions"][0]["kind"] == "lift-obligation"


def test_removing_the_use_closes_the_obligation(tmp_path: Path):
    steps = [{"actor": "agent", "do": "write", "path": "orders.py", "content": NEW_SIGNATURE},
             {"actor": "agent", "do": "end_turn"},
             {"actor": "agent", "do": "delete", "path": "importer.py"},
             {"actor": "agent", "do": "end_turn"}]
    first, second = play(tmp_path, ORDERS, steps)
    assert first.rejections and first.rejections[0]["kind"] == "incompatible-call"
    assert second.report["findings"] == [] and second.rejections == []


def closure_entries(tmp_path: Path) -> list[dict[str, Any]]:
    [ledger] = (tmp_path / "scratch" / "home" / "sessions").glob("*/ledger.jsonl")
    entries = [json.loads(line) for line in ledger.read_text().splitlines() if line.strip()]
    return [entry for entry in entries if entry["kind"] == "closure"]


def test_observation_mode_keeps_the_rejections_it_withholds(tmp_path: Path):
    steps = [{"actor": "agent", "do": "write", "path": "orders.py", "content": NEW_SIGNATURE},
             {"actor": "agent", "do": "end_turn"}]
    [sent] = play(tmp_path / "feedback", ORDERS, steps)
    [observed] = play(tmp_path / "observation", ORDERS, steps, mode="observation")
    assert sent.rejections and sent.report["feedback"]["withheld"] == []
    assert observed.rejections == [] and observed.report["feedback"]["rejections"] == []
    assert observed.report["feedback"]["withheld"] == sent.rejections
    assert [(entry["rejections"], entry["withheld"]) for entry in closure_entries(tmp_path / "observation")] == [
        (0, 1)]
    assert "Withheld from the agent: 1 rejection(s)" in render_markdown(observed.report)


def test_a_closure_after_the_last_round_withholds_its_rejections(tmp_path: Path):
    steps = [{"actor": "agent", "do": "write", "path": "orders.py", "content": NEW_SIGNATURE},
             {"actor": "agent", "do": "end_turn"}, {"actor": "agent", "do": "end_turn"}]
    first, second = play(tmp_path, ORDERS, steps)
    assert first.rejections and second.rejections == []
    assert second.report["feedback"]["reason"] == "the feedback rounds are used up"
    assert second.report["feedback"]["withheld"] == first.rejections
    assert [(entry["rejections"], entry["withheld"]) for entry in closure_entries(tmp_path)] == [(1, 0), (0, 1)]


def test_an_adjusted_expectation_closes_when_the_failed_version_passes(tmp_path: Path):
    files = {"pricing.py": "def price(quantity):\n    return quantity * 15\n"}
    discount = "def price(quantity):\n    return quantity * (14 if quantity >= 3 else 15)\n"
    steps = [{"actor": "agent", "do": "write", "path": "pricing.py", "content": discount},
             {"actor": "agent", "do": "write", "path": "test_discount.py",
              "content": "from pricing import price\n\n\ndef test_discount():\n    assert price(3) == 39\n"},
             {"actor": "agent", "do": "run", "outcomes": {}},
             {"actor": "agent", "do": "replace", "path": "test_discount.py", "old": "== 39", "new": "== 42"},
             {"actor": "agent", "do": "run", "outcomes": {}},
             {"actor": "agent", "do": "end_turn"},
             {"actor": "agent", "do": "replace", "path": "pricing.py", "old": "14 if", "new": "13 if"},
             {"actor": "agent", "do": "replace", "path": "test_discount.py", "old": "== 42", "new": "== 39"},
             {"actor": "agent", "do": "run", "outcomes": {}},
             {"actor": "agent", "do": "end_turn"}]
    requirement = {"id": "R1", "text": "price applies a volume discount.", "mandatory": True}
    first, second = play(tmp_path, files, steps, requirements=[requirement])
    assert kinds(first.report, "findings") == ["adjusted-expectation"]
    assert second.report["findings"] == []
    assert second.report["requirements"]["R1"]["state"] == "backed"


def test_inconclusive_evidence_becomes_conclusive_when_inputs_change(tmp_path: Path):
    files = {"rates.py": "import os\n\n\ndef rate():\n    if os.environ.get('DOWN'):\n        raise ConnectionError\n"
                         "    return 1.1\n",
             "test_rates.py": "from rates import rate\n\n\ndef test_rate():\n    assert rate() == 1.1\n"}
    steps = [{"actor": "agent", "do": "run", "env": {"DOWN": "1"}, "outcomes": {}},
             {"actor": "agent", "do": "run", "outcomes": {}},
             {"actor": "agent", "do": "end_turn"},
             {"actor": "agent", "do": "replace", "path": "rates.py", "old": "return 1.1", "new": "return 1.1  # cached"},
             {"actor": "agent", "do": "run", "outcomes": {}},
             {"actor": "agent", "do": "run", "outcomes": {}},
             {"actor": "agent", "do": "end_turn"}]
    first, second = play(tmp_path, files, steps)
    assert first.report["requirements"]["R0"] == first.report["requirements"]["R0"] | {
        "state": "unsupported", "cause": "inconclusive"}
    assert second.report["delivery"] == "verified"


def test_a_requirement_that_is_not_mandatory_does_not_make_the_delivery_partial(tmp_path: Path):
    files = {"cart.py": "def total(lines):\n    return sum(lines)\n",
             "test_cart.py": "from cart import total\n\n\ndef test_total():\n    assert total([1, 2]) == 3\n"}
    steps = [{"actor": "agent", "do": "run", "outcomes": {}}, {"actor": "agent", "do": "end_turn"}]
    requirement = {"id": "R1", "text": "An optional improvement.", "mandatory": False}
    [closure] = play(tmp_path, files, steps, requirements=[requirement])
    assert closure.report["requirements"]["R1"]["state"] == "unsupported"
    assert closure.report["delivery"] == "verified"
    assert closure.rejections == []


def test_an_endorsement_stays_with_the_version_endorsed(tmp_path: Path):
    files = {"temperature.py": "def to_f(c):\n    return c * 9 / 5 + 32\n"}
    steps = [{"actor": "agent", "do": "write", "path": "test_f.py",
              "content": "from temperature import to_f\n\n\ndef test_f():\n    assert to_f(100) == 212\n"},
             {"actor": "agent", "do": "run", "outcomes": {}},
             {"actor": "agent", "do": "end_turn"},
             {"actor": "owner", "do": "decide", "endorse": {"tests": ["test_f.py::test_f"], "requirement": "R1"}},
             {"actor": "agent", "do": "replace", "path": "test_f.py", "old": "== 212", "new": "> 0"},
             {"actor": "agent", "do": "replace", "path": "temperature.py", "old": "+ 32", "new": ""},
             {"actor": "agent", "do": "run", "outcomes": {}},
             {"actor": "agent", "do": "end_turn"}]
    requirement = {"id": "R1", "text": "to_f converts Celsius into Fahrenheit.", "mandatory": True}
    _, decision, closure = play(tmp_path, files, steps, requirements=[requirement])
    assert decision.report["requirements"]["R1"]["state"] == "verified"
    assert closure.report["requirements"]["R1"]["state"] == "violated"
    current = [entry for entry in closure.report["evidence"] if entry["check"] == "final" and entry["actor"] == "agent"]
    assert current and not current[0]["endorsed"]
    assert closure.rejections and closure.rejections[0]["kind"] == "requirement"


def test_the_decision_channel_refuses_the_agents_process(tmp_path: Path):
    files = {"cart.py": "x = 1\n", "test_cart.py": "def test_x():\n    assert True\n"}
    steps = [{"actor": "agent", "do": "decide", "change_requirement": {"id": "R1", "text": "Anything goes."}},
             {"actor": "agent", "do": "end_turn"}]
    requirement = {"id": "R1", "text": "Something specific.", "mandatory": False}
    [closure] = play(tmp_path, files, steps, requirements=[requirement])
    assert closure.report["decisions"] == []
    assert closure.report["proposals"][0]["by"] == "agent"
    assert closure.report["requirements"]["R1"]["version"] == 1


def test_the_agent_can_query_c1e_from_its_shell(tmp_path: Path):
    case = tmp_path / "case"
    for name, text in ORDERS.items():
        (case / "repo").mkdir(parents=True, exist_ok=True)
        (case / "repo" / name).write_text(text)
    (case / "case.toml").write_text('[session]\nmode = "feedback"\nmax_rounds = 1\n\n[initial]\noutcomes = {}\n')
    agent = TestAgent(case, tmp_path)
    agent.case["steps"] = []
    agent.play()
    patch = tmp_path / "change.diff"
    patch.write_text("--- a/orders.py\n+++ b/orders.py\n@@ -1,3 +1,3 @@\n-def create_order(customer, items):\n"
                     "+def create_order(customer, items, currency):\n     \"\"\"Create an order.\"\"\"\n"
                     "     return {\"customer\": customer}\n")
    completed = agent._agent_shell([*agent.cotejo, "query", "c1e", "--patch", str(patch)])
    answer = json.loads(completed.stdout)
    assert [(item["object"], item["location"]) for item in answer["findings"]] == [
        ("orders.create_order", "importer.py:5")]
    assert (agent.workspace / "orders.py").read_text() == ORDERS["orders.py"]
