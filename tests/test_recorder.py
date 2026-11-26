"""The passive recorder sees pytest runs without changing them or the repository (SPEC.md §3)."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from cotejo.checks import SOURCE_DIR, load_runs
from cotejo.recorder import classify_arguments
from cotejo.store import Store

REPO = {
    "cart.py": "def count_items(cart):\n    return len(cart)\n",
    "test_cart.py": "from cart import count_items\n\n\ndef test_count():\n    assert count_items([('a', 10)]) == 10\n\n\n"
                    "def test_empty():\n    assert count_items([]) == 0\n",
}


def make_repo(root: Path) -> Path:
    root.mkdir()
    for name, text in REPO.items():
        (root / name).write_text(text)
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "add", "-A"], cwd=root, check=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init"], cwd=root, check=True)
    return root


def run_recorded(workspace: Path, session: Path, *args: str, cwd: Path | None = None) -> int:
    environment = {name: value for name, value in os.environ.items() if not name.startswith("COTEJO_")}
    environment.update({
        "COTEJO_SESSION_DIR": str(session), "COTEJO_WORKSPACE": str(workspace),
        "PYTEST_PLUGINS": "cotejo.recorder", "PYTHONPATH": str(SOURCE_DIR), "PYTHONDONTWRITEBYTECODE": "1",
    })
    environment.pop("PYTEST_ADDOPTS", None)
    return subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *args],
                          cwd=cwd or workspace, env=environment, capture_output=True).returncode


def test_classify_arguments():
    assert classify_arguments([]) == {"positional": [], "selection": [], "configuration": []}
    assert classify_arguments(["-q", "-x", "--tb=short", "-p", "no:cacheprovider"])["configuration"] == []
    assert classify_arguments(["-k", "count", "test_cart.py"]) == {
        "positional": ["test_cart.py"], "selection": ["-k"], "configuration": []}
    assert classify_arguments(["-mslow"])["selection"] == ["-m"]
    assert classify_arguments(["-o", "addopts=", "--runxfail"])["configuration"] == ["-o", "addopts=", "--runxfail"]
    assert classify_arguments(["--override-ini=xfail_strict=true"])["configuration"] == [
        "--override-ini", "xfail_strict=true"]


def test_a_run_is_recorded_with_outcomes_failure_lines_and_test_copies(tmp_path: Path):
    workspace = make_repo(tmp_path / "repo")
    session = tmp_path / "session"
    assert run_recorded(workspace, session) == 1
    [run] = load_runs(Store(session))
    assert run.actor == "agent" and run.selection == "default" and run.finished
    assert run.outcomes == {"test_cart.py::test_count": "failed:assertion", "test_cart.py::test_empty": "passed"}
    assert run.failures["test_cart.py::test_count"]["line"] == 5
    assert Store(session).has_blob(run.files["test_cart.py"])
    status = subprocess.run(["git", "status", "--porcelain", "--ignored"], cwd=workspace, capture_output=True,
                            text=True).stdout
    assert status == ""


def test_narrowed_runs_say_nothing_about_tests_they_did_not_collect(tmp_path: Path):
    workspace = make_repo(tmp_path / "repo")
    session = tmp_path / "session"
    run_recorded(workspace, session, "-k", "empty")
    (workspace / "sub").mkdir()
    run_recorded(workspace, session, str(workspace / "test_cart.py"), cwd=workspace / "sub")
    first, second = load_runs(Store(session))
    assert first.selection == "selective"
    assert first.result("test_cart.py::test_count") is None
    assert second.selection == "selective"
    assert second.outcomes["test_cart.py::test_empty"] == "passed"


def test_runs_outside_the_workspace_are_not_recorded(tmp_path: Path):
    workspace = make_repo(tmp_path / "repo")
    other = make_repo(tmp_path / "other")
    session = tmp_path / "session"
    environment_workspace = workspace
    run_recorded(environment_workspace, session, cwd=other)
    assert load_runs(Store(session)) == []
