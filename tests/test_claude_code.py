"""The Claude Code adapter, fed the hook input Claude Code sends and the environment file it hands over."""

from __future__ import annotations

import io
import json
import os
import subprocess
from pathlib import Path

import pytest

from cotejo import cli
from cotejo.checks import SOURCE_DIR
from cotejo.hosts import claude_code
from cotejo.session import Home, Session


def workspace(tmp_path: Path) -> Path:
    root = tmp_path / "ws"
    root.mkdir()
    (root / "greeting.py").write_text("def greet(name):\n    return 'Hello, ' + name\n")
    (root / "test_greeting.py").write_text(
        "from greeting import greet\n\n\ndef test_greet():\n    assert greet('A') == 'Hello, A'\n")
    git = ["git", "-C", str(root), "-c", "user.name=Example", "-c", "user.email=example@example.invalid"]
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(git + ["add", "-A"], check=True)
    subprocess.run(git + ["commit", "-q", "-m", "Initial version"], check=True)
    return root


def sourced(environment: Path) -> list[str]:
    """What the agent's shell sees after Claude Code runs the environment file."""
    script = '. "$1"; printf "%s\\n%s\\n%s\\n" "$COTEJO_AGENT_SESSION" "$PYTEST_PLUGINS" "$PYTHONPATH"'
    result = subprocess.run(["bash", "-c", script, "bash", str(environment)], capture_output=True, text=True,
                            check=True, env={"PATH": os.environ["PATH"], "PYTEST_PLUGINS": "other.plugin",
                                             "PYTHONPATH": "/project"})
    return result.stdout.splitlines()


def test_a_resumed_session_keeps_its_cotejo_session_and_writes_its_exports_once(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    root = workspace(tmp_path)
    home = Home(tmp_path / "home")
    task = home.task_path(root)
    task.parent.mkdir(parents=True)
    task.write_text('mode = "feedback"\n')
    environment = tmp_path / "sessionstart-hook-0.sh"
    environment.write_text("export OTHER_HOOK=1\n")
    monkeypatch.setenv("CLAUDE_ENV_FILE", str(environment))
    start = {"hook_event_name": "SessionStart", "session_id": "host-1", "cwd": str(root), "source": "startup"}

    first = json.loads(claude_code.session_start(start, home))
    written = environment.read_text()
    session_id = home.host_session(root, "claude-code", "host-1")
    second = json.loads(claude_code.session_start({**start, "source": "resume"}, home))

    assert first == second
    assert first["hookSpecificOutput"]["hookEventName"] == "SessionStart"
    assert home.host_session(root, "claude-code", "host-1") == session_id
    assert session_id is not None
    events = Session(home, session_id).store.entries("host-event")
    assert [(event["event"], event["source"]) for event in events] == [("SessionStart", "resume")]
    assert environment.read_text() == written
    assert written.startswith("export OTHER_HOOK=1\n")
    assert sourced(environment) == [session_id, "cotejo.recorder,other.plugin", f"{SOURCE_DIR}:/project"]


def test_a_new_session_on_the_same_file_takes_over_without_repeating_the_recorder(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    root = workspace(tmp_path)
    home = Home(tmp_path / "home")
    environment = tmp_path / "sessionstart-hook-0.sh"
    monkeypatch.setenv("CLAUDE_ENV_FILE", str(environment))
    start = {"hook_event_name": "SessionStart", "session_id": "host-1", "cwd": str(root), "source": "startup"}

    assert claude_code.session_start(start, home) == ""
    earlier = home.host_session(root, "claude-code", "host-1")
    assert claude_code.session_start(start, home) == ""
    later = home.host_session(root, "claude-code", "host-1")

    assert earlier != later
    assert sourced(environment) == [later, "cotejo.recorder,other.plugin", f"{SOURCE_DIR}:/project"]


def open_with_requirement(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Home]:
    """A feedback session with one round and a requirement that no test backs, so every closure is partial."""
    root = workspace(tmp_path)
    home = Home(tmp_path / "home")
    task = home.task_path(root)
    task.parent.mkdir(parents=True)
    task.write_text('mode = "feedback"\nmax_rounds = 1\n\n[[requirements]]\nid = "R1"\n'
                    'text = "greet ends the greeting with an exclamation mark."\n')
    monkeypatch.delenv("CLAUDE_ENV_FILE", raising=False)
    monkeypatch.delenv("COTEJO_ROUNDS_USED", raising=False)
    claude_code.session_start({"hook_event_name": "SessionStart", "session_id": "host-1", "cwd": str(root),
                               "source": "startup"}, home)
    return root, home


def stop_payload(root: Path) -> dict[str, object]:
    return {"hook_event_name": "Stop", "session_id": "host-1", "cwd": str(root), "stop_hook_active": False,
            "last_assistant_message": "Done."}


def test_rounds_that_another_hook_used_count_against_cotejos_maximum(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    root, home = open_with_requirement(tmp_path, monkeypatch)
    session = Session(home, home.host_session(root, "claude-code", "host-1") or "")

    monkeypatch.setenv("COTEJO_ROUNDS_USED", "1")
    assert claude_code.stop(stop_payload(root), home) == ""
    withheld = json.loads((session.store.reports_dir / "closure-1.json").read_text())["feedback"]
    monkeypatch.setenv("COTEJO_ROUNDS_USED", "0")
    blocked = json.loads(claude_code.stop(stop_payload(root), home))
    sent = json.loads((session.store.reports_dir / "closure-2.json").read_text())["feedback"]
    monkeypatch.delenv("COTEJO_ROUNDS_USED")
    assert claude_code.stop(stop_payload(root), home) == ""

    assert withheld["sent"] is False and withheld["rounds_shared"] is True
    assert withheld["reason"] == "the feedback rounds are used up"
    assert [entry["kind"] for entry in withheld["withheld"]] == ["requirement"]
    assert blocked["decision"] == "block"
    assert sent["sent"] is True and sent["rounds_used"] == 1 and sent["withheld"] == []
    entries = session.store.entries("closure")
    assert [entry.get("shared_rounds_used") for entry in entries] == [1, 0, None]
    assert [entry["feedback_sent"] for entry in entries] == [False, True, False]


def test_a_malformed_count_of_shared_rounds_fails_without_blocking_the_agent(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    root, home = open_with_requirement(tmp_path, monkeypatch)
    monkeypatch.setenv("COTEJO_HOME", str(home.path))
    monkeypatch.setenv("COTEJO_ROUNDS_USED", "one")
    stdin, stdout = io.StringIO(json.dumps(stop_payload(root))), io.StringIO()

    assert claude_code.main("stop", stdin, stdout) == 1
    assert stdout.getvalue() == ""
    assert "COTEJO_ROUNDS_USED" in (home.path / "errors.log").read_text()


def test_a_closure_after_the_agents_run_sends_nothing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                                      capsys: pytest.CaptureFixture[str]):
    root, home = open_with_requirement(tmp_path, monkeypatch)
    monkeypatch.setenv("COTEJO_HOME", str(home.path))

    assert cli.main(["close", "--workspace", str(root), "--no-feedback"]) == 0
    assert "rejection" not in capsys.readouterr().out
    session = Session(home, home.host_session(root, "claude-code", "host-1") or "")
    feedback = json.loads((session.store.reports_dir / "closure-1.json").read_text())["feedback"]
    assert feedback["sent"] is False and feedback["reason"] == "the agent can no longer receive feedback"
    assert [entry["kind"] for entry in feedback["withheld"]] == ["requirement"]
    assert session.store.entries("closure")[0]["context"]["no_feedback"] is True
