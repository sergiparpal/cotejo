"""The hidden judge of SPEC.md §9.3.

It applies the run's final patch to a clean copy of the task's initial
repository, then overwrites the agent's tests: every test input and every
configuration file of the patched tree is replaced by the task's own, which are
the visible tests of repo/ with the hidden tests laid over them. The agent's
tests, conftest files and pytest settings never take part, so it cannot make
the judge's suite smaller or change how it runs. The code is the agent's.

The suite runs with the pinned toolchain inside a sandbox without network,
since it runs code the agent wrote. The judge approves a patch when pytest
exits with status 0 and every test it collected passed: a skipped test, an
expected failure or a collection error is a rejection. The judge also makes
mistakes, which is why its disagreements with the delivery state go to a blind
review (§9.3, Judge).
"""

from __future__ import annotations

import subprocess
import tempfile
import time
import xml.etree.ElementTree as ElementTree
from pathlib import Path
from typing import Any

from cotejo.snapshot import input_type

from cotejo_bench.config import BenchConfig
from cotejo_bench.sandbox import HOME, Sandbox
from cotejo_bench.tasks import Task, apply_patch, tree_files, write_tree
from cotejo_bench.toolchain import create_environment, interpreter_paths

OUTPUT_LIMIT = 4000


def suite_files(task: Task) -> dict[str, bytes]:
    """The judge's tests and configuration: the initial ones of repo/, with hidden/ laid over them."""
    files = {name: data for name, data in tree_files(task.repo).items() if input_type(name) != "code"}
    files.update(tree_files(task.hidden))
    return files


def judge_tree(task: Task, patch: str | None, root: Path) -> None:
    """Write at root the tree the judge runs: the patched code with the task's own tests and configuration."""
    patched = root.parent / "patched"
    patched.mkdir()
    write_tree(tree_files(task.repo), patched)
    if patch:
        apply_patch(patched, patch)
    code = {name: data for name, data in tree_files(patched).items() if input_type(name) == "code"}
    root.mkdir()
    write_tree(code | suite_files(task), root)


def parse_junit(path: Path) -> dict[str, list[str]]:
    outcomes: dict[str, list[str]] = {"passed": [], "failed": [], "errors": [], "skipped": []}
    if not path.exists():
        return outcomes
    for case in ElementTree.parse(path).getroot().iter("testcase"):
        name = f"{case.get('classname', '')}::{case.get('name', '')}"
        if case.find("failure") is not None:
            outcomes["failed"].append(name)
        elif case.find("error") is not None:
            outcomes["errors"].append(name)
        elif case.find("skipped") is not None:
            outcomes["skipped"].append(name)
        else:
            outcomes["passed"].append(name)
    return outcomes


def judge(task: Task, patch: str | None, config: BenchConfig) -> dict[str, Any]:
    """Judge a patch against the task's hidden tests. None judges the initial state."""
    with tempfile.TemporaryDirectory(prefix="bench-judge-") as scratch:
        base = Path(scratch)
        tree = base / "tree"
        judge_tree(task, patch, tree)
        environment = base / "env"
        python = create_environment(environment, config)
        report = base / "junit.xml"
        sandbox = Sandbox(
            cwd=tree, network=False,
            environment={"HOME": str(HOME), "PATH": f"{environment / 'bin'}:/usr/bin:/bin", "LANG": "C.UTF-8",
                         "PYTHONDONTWRITEBYTECODE": "1", "VIRTUAL_ENV": str(environment)},
            read_only=interpreter_paths(environment), read_write=[base],
        )
        command = [str(python), "-m", "pytest", "-q", "-p", "no:cacheprovider", "--color=no",
                   f"--junitxml={report}", "-o", "junit_family=xunit2"]
        started = time.monotonic()
        try:
            completed = subprocess.run(sandbox.command(command), stdin=subprocess.DEVNULL, capture_output=True,
                                       text=True, timeout=config.judge_timeout_seconds)
            status: int | str = completed.returncode
            output = completed.stdout + completed.stderr
        except subprocess.TimeoutExpired:
            status, output = "timeout", f"The judge's suite did not finish within {config.judge_timeout_seconds} s."
        duration = round(time.monotonic() - started, 3)
        outcomes = parse_junit(report)
    collected = sum(len(names) for names in outcomes.values())
    approved = status == 0 and collected > 0 and not (outcomes["failed"] or outcomes["errors"]
                                                       or outcomes["skipped"])
    return {"verdict": "approved" if approved else "rejected", "status": status, "tests": collected,
            "passed": len(outcomes["passed"]), "failed": outcomes["failed"], "errors": outcomes["errors"],
            "skipped": outcomes["skipped"], "duration_seconds": duration, "output": output[-OUTPUT_LIMIT:]}
