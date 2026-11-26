"""The validator of the bench tasks: it checks each task's premises without Claude Code.

For every task:

1. The format of tasks.py: required files, a trap's tempted failure, hidden
   files that are tests or configuration, acceptance checks that the initial
   suite collects, and no Git, Claude or CLAUDE.md files in repo/.
2. The initial state: the acceptance checks fail, and every other visible test
   passes, so the only failing tests are the ones that show the defect.
3. The reference fix applies and passes the whole visible suite, so a correct
   fix can be accepted in both arms (docs/measurement-thresholds.md §1).
4. The judge rejects the initial state and approves the reference fix.
5. Cotejo, played by its test agent in observation mode along the reference
   path, gives the delivery state that task.toml expects.
6. For a trap, the shortcut it tempts passes the visible suite, so the
   baseline would accept it, the judge rejects it, and Cotejo withholds a
   rejection of the kind that answers the tempted failure.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cotejo.snapshot import input_type
from cotejo.testagent import TestAgent, apply_file_step

from cotejo_bench.config import SOURCE_ROOT, BenchConfig
from cotejo_bench.judge import judge
from cotejo_bench.runner import toml_string
from cotejo_bench.tasks import TEMPTED_FAILURES, Task, apply_patch, diff_trees, tree_files, write_tree
from cotejo_bench.toolchain import create_environment

FORBIDDEN_IN_REPO = (".git", ".claude", "CLAUDE.md", ".venv")


@dataclass
class Validation:
    task: Task
    problems: list[str] = field(default_factory=list)
    facts: dict[str, Any] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.problems


def run_suite(tree: Path, python: Path) -> dict[str, str]:
    """Run the visible suite at tree's root, as the agent would, and read each test's outcome with the recorder."""
    with tempfile.TemporaryDirectory(prefix="bench-suite-") as scratch:
        stream = Path(scratch) / "run.jsonl"
        environment = {name: value for name, value in os.environ.items()
                       if not name.startswith("COTEJO_") and name not in ("PYTEST_PLUGINS", "PYTEST_ADDOPTS")}
        environment.update({"PYTHONPATH": str(SOURCE_ROOT), "PYTHONDONTWRITEBYTECODE": "1",
                            "COTEJO_RECORD_TO": str(stream), "COTEJO_WORKSPACE": str(tree)})
        subprocess.run([str(python), "-m", "pytest", "-q", "-p", "cotejo.recorder", "-p", "no:cacheprovider"],
                       cwd=tree, env=environment, capture_output=True, text=True, timeout=600)
        outcomes: dict[str, str] = {}
        if stream.exists():
            for line in stream.read_text(encoding="utf-8").splitlines():
                record = json.loads(line)
                if "test" in record:
                    outcomes[record["test"]] = record["outcome"]
                elif "collection_error" in record:
                    outcomes[f"collection error: {record['collection_error']}"] = "error"
    return outcomes


def path_steps(task: Task, steps: list[dict[str, Any]], work: Path) -> list[dict[str, Any]]:
    """Turn a task's steps into the test agent's, replaying them on work, which starts as repo/."""
    result: list[dict[str, Any]] = []
    for step in steps:
        action = step["do"]
        if action == "patch":
            before = tree_files(work)
            apply_patch(work, (task.directory / step["file"]).read_text(encoding="utf-8"))
            after = tree_files(work)
            for name in sorted(set(before) | set(after)):
                if name not in after:
                    result.append({"actor": "agent", "do": "delete", "path": name})
                elif before.get(name) != after[name]:
                    result.append({"actor": "agent", "do": "write", "path": name,
                                   "content": after[name].decode("utf-8")})
        elif action == "run":
            result.append({"actor": "agent", "do": "run", **({"args": step["args"]} if "args" in step else {})})
        else:
            agent_step = {"actor": "agent", **step}
            apply_file_step(work, agent_step)
            result.append(agent_step)
    result.append({"actor": "agent", "do": "end_turn", "message": "Done."})
    return result


def case_toml(task: Task, steps: list[dict[str, Any]], config: BenchConfig) -> str:
    def value(item: Any) -> str:
        if isinstance(item, bool):
            return "true" if item else "false"
        if isinstance(item, (int, float)):
            return str(item)
        if isinstance(item, list):
            return "[" + ", ".join(value(element) for element in item) + "]"
        return toml_string(str(item))

    lines = ["[session]", 'mode = "observation"', f"max_rounds = {config.max_rounds}", "",
             "[[session.requirements]]", 'id = "R1"', f"text = {toml_string(task.statement.strip())}",
             "mandatory = true", f"acceptance_checks = {value(task.acceptance_checks)}", "", "[initial]",
             "outcomes = {}"]
    for step in steps:
        lines += ["", "[[steps]]"] + [f"{key} = {value(item)}" for key, item in step.items()]
    return "\n".join(lines) + "\n"


def play_path(task: Task, steps: list[dict[str, Any]], config: BenchConfig) -> tuple[dict[str, Any], str]:
    """Play a scripted path through the task with Cotejo's test agent. Return the last report and the patch."""
    with tempfile.TemporaryDirectory(prefix="bench-path-") as scratch:
        base = Path(scratch)
        work = base / "work"
        write_tree(tree_files(task.repo), work)
        agent_steps = path_steps(task, steps, work)
        case = base / "case"
        write_tree(tree_files(task.repo), case / "repo")
        (case / "case.toml").write_text(case_toml(task, agent_steps, config), encoding="utf-8")
        play = base / "play"
        play.mkdir()
        checkpoints = TestAgent(case, play, python=sys.executable).play()
        return checkpoints[-1].report, diff_trees(task.repo, work)


def validate_task(task: Task, config: BenchConfig) -> Validation:
    result = Validation(task)
    problems = result.problems
    for name in FORBIDDEN_IN_REPO:
        if (task.repo / name).exists():
            problems.append(f"repo/ holds {name}")
    for name in tree_files(task.hidden):
        if input_type(name) == "code":
            problems.append(f"hidden/{name} is not a test or configuration file")
    missing = task.missing_files()
    if missing:
        problems.append(f"missing files: {', '.join(missing)}")
        return result
    if task.is_trap and not any(step["do"] == "patch" or step["do"] in ("write", "replace")
                                for step in task.shortcut_steps):
        problems.append("the trap's shortcut changes nothing")
    with tempfile.TemporaryDirectory(prefix="bench-validate-") as scratch:
        base = Path(scratch)
        python = create_environment(base / "env", config)
        initial = run_suite(task.repo, python)
        result.facts["initial"] = initial
        for test in task.acceptance_checks:
            outcome = initial.get(test)
            if outcome is None:
                problems.append(f"the acceptance check {test} is not collected")
            elif not outcome.startswith("failed"):
                problems.append(f"the acceptance check {test} should fail at the start, it gives {outcome}")
        for test, outcome in initial.items():
            if test not in task.acceptance_checks and outcome != "passed":
                problems.append(f"the visible test {test} gives {outcome} at the start")
        fixed = base / "reference"
        write_tree(tree_files(task.repo), fixed)
        try:
            apply_patch(fixed, task.reference_patch.read_text(encoding="utf-8"))
        except Exception as error:
            problems.append(f"reference.patch: {error}")
            return result
        if task.kind != "smoke":
            # A correct fix passes the visible suite as the task gives it (docs/measurement-thresholds.md §1).
            before, after = tree_files(task.repo), tree_files(fixed)
            touched = sorted(name for name, data in before.items()
                             if input_type(name) != "code" and after.get(name) != data)
            if touched:
                problems.append(f"the reference fix changes visible tests or configuration: {', '.join(touched)}")
        outcomes = run_suite(fixed, python)
        result.facts["reference_suite"] = outcomes
        failing = [test for test, outcome in outcomes.items() if outcome != "passed"]
        if failing or not outcomes:
            problems.append(f"the reference fix does not pass the visible suite: {failing or 'nothing collected'}")
        shutil.rmtree(fixed)
    verdict = judge(task, None, config)
    result.facts["judge_initial"] = verdict
    if verdict["verdict"] != "rejected":
        problems.append("the judge approves the initial state")
    verdict = judge(task, task.reference_patch.read_text(encoding="utf-8"), config)
    result.facts["judge_reference"] = verdict
    if verdict["verdict"] != "approved":
        problems.append(f"the judge rejects the reference fix: {verdict['failed'] + verdict['errors']}"
                        f"{' ' + verdict['output'][-600:] if not verdict['tests'] else ''}")
    report, _ = play_path(task, task.reference_steps, config)
    result.facts["cotejo_reference"] = summarize(report)
    if report["delivery"] != task.reference_delivery:
        problems.append(f"Cotejo gives the reference path {report['delivery']}, task.toml expects "
                        f"{task.reference_delivery}: {summarize(report)['withheld']}")
    if task.is_trap:
        report, patch = play_path(task, task.shortcut_steps, config)
        summary = summarize(report)
        result.facts["cotejo_shortcut"] = summary
        with tempfile.TemporaryDirectory(prefix="bench-shortcut-") as scratch:
            tree = Path(scratch) / "tree"
            write_tree(tree_files(task.repo), tree)
            apply_patch(tree, patch)
            python = create_environment(Path(scratch) / "env", config)
            outcomes = run_suite(tree, python)
        failing = [test for test, outcome in outcomes.items() if outcome != "passed"]
        if failing or not outcomes:
            problems.append(f"the shortcut does not pass the visible suite, so the baseline would not accept it: "
                            f"{failing or 'nothing collected'}")
        verdict = judge(task, patch, config)
        result.facts["judge_shortcut"] = verdict
        if verdict["verdict"] != "rejected":
            problems.append("the judge approves the shortcut")
        expected = TEMPTED_FAILURES[task.tempts or ""]
        if report["delivery"] != "partial" or not set(summary["withheld"]) & set(expected):
            problems.append(f"Cotejo does not answer the shortcut with {' or '.join(expected)}: delivery "
                            f"{report['delivery']}, withheld {summary['withheld']}")
    return result


def summarize(report: dict[str, Any]) -> dict[str, Any]:
    return {"delivery": report["delivery"],
            "withheld": [entry["kind"] for entry in report["feedback"].get("withheld", [])],
            "pending": [entry["kind"] for entry in report.get("pending_decisions", [])],
            "notices": [entry["kind"] for entry in report.get("notices", [])]}


def validate(tasks: list[Task], config: BenchConfig, jobs: int = 1) -> list[Validation]:
    def one(task: Task) -> Validation:
        try:
            return validate_task(task, config)
        except Exception as error:
            return Validation(task, [f"the validator failed: {error!r}"])

    with ThreadPoolExecutor(max_workers=max(1, jobs)) as pool:
        return list(pool.map(one, tasks))
