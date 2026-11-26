"""Test agent: plays an acceptance case through the entry points a real host agent uses (SPEC.md §3).

It needs no credentials for an LLM provider. It emulates Claude Code:

- It opens the session through the SessionStart hook, with the JSON input and
  the CLAUDE_ENV_FILE that Claude Code gives the hook.
- It edits files directly, as an agent's edit tool does, and runs pytest
  through a shell that runs the environment file first, as Claude Code does
  before each Bash command. The passive recorder sees those runs and nothing
  else.
- It ends each turn through the Stop hook and reads the rejections from the
  hook's response, which is what the agent would receive.
- The task owner sets the task before the session opens and records decisions
  with `cotejo decide` at a pseudo-terminal, from an environment without the
  agent's variables. The agent's attempts to decide run from its own shell.

The scripted agent does not react to feedback (acceptance/FORMAT.md).
"""

from __future__ import annotations

import json
import os
import select
import shutil
import subprocess
import sys
import time
import tomllib
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from cotejo.report import parse_feedback_text

COMMAND_TIMEOUT = 900


class PlayError(Exception):
    """The case could not be played through the host's entry points."""


@dataclass
class Checkpoint:
    name: str
    report: dict[str, Any]
    rejections: list[dict[str, Any]] | None


def _git(work: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-c", "user.name=Cotejo case", "-c", "user.email=case@cotejo.invalid", "-c", "commit.gpgsign=false",
         "-c", "core.hooksPath=/dev/null", "-c", "init.defaultBranch=main", *args],
        cwd=work, check=True, capture_output=True,
    )


def _toml_string(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def task_toml(session: dict[str, Any], python: str) -> str:
    """The task owner's settings for the session, from the case's [session] table."""
    lines = [f"mode = {_toml_string(session['mode'])}", f"max_rounds = {session['max_rounds']}",
             f"recorder = {'true' if session.get('recorder', True) else 'false'}",
             f"python = {_toml_string(python)}"]
    if "check_budget_seconds" in session:
        lines.append(f"check_budget_seconds = {session['check_budget_seconds']}")
    for requirement in session.get("requirements", []):
        lines += ["", "[[requirements]]", f"id = {_toml_string(requirement['id'])}",
                  f"text = {_toml_string(requirement['text'])}",
                  f"mandatory = {'true' if requirement['mandatory'] else 'false'}"]
        if requirement.get("acceptance_checks"):
            checks = ", ".join(_toml_string(test) for test in requirement["acceptance_checks"])
            lines.append(f"acceptance_checks = [{checks}]")
    return "\n".join(lines) + "\n"


def apply_file_step(work: Path, step: dict[str, Any]) -> None:
    path = work / step["path"]
    action = step["do"]
    if action == "write":
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(step["content"], encoding="utf-8")
    elif action == "replace":
        text = path.read_text(encoding="utf-8")
        if text.count(step["old"]) != 1:
            raise PlayError(f"{step['path']}: the text to replace does not occur exactly once")
        path.write_text(text.replace(step["old"], step["new"]), encoding="utf-8")
    elif action == "delete":
        path.unlink()
    elif action == "rename":
        target = work / step["to"]
        target.parent.mkdir(parents=True, exist_ok=True)
        path.rename(target)


def decide_arguments(step: dict[str, Any]) -> list[str]:
    arguments = []
    if "change_requirement" in step:
        change = step["change_requirement"]
        arguments += ["--change-requirement", change["id"], "--text", change["text"]]
    if "endorse" in step:
        endorse = step["endorse"]
        arguments += ["--endorse", *endorse["tests"], "--requirement", endorse["requirement"]]
    if "lift_obligation" in step:
        # Not in acceptance/FORMAT.md, which has no case for it; Cotejo's own tests use it.
        lift = step["lift_obligation"]
        arguments += ["--lift-obligation", lift["object"], "--how", lift["how"]]
        if "location" in lift:
            arguments += ["--location", lift["location"]]
        if "consumer" in lift:
            arguments += ["--consumer", lift["consumer"]]
    return arguments


class TestAgent:
    __test__ = False  # Not a pytest test class.

    def __init__(self, case_dir: Path, scratch: Path, python: str = sys.executable) -> None:
        self.case_dir = case_dir
        self.case = tomllib.loads((case_dir / "case.toml").read_text(encoding="utf-8"))
        self.scratch = scratch
        self.python = python
        self.workspace = scratch / "repo"
        self.home = scratch / "home"
        self.env_file = scratch / "claude-env.sh"
        self.transcript = scratch / "transcript.jsonl"
        self.host_session = str(uuid.uuid4())
        self.cotejo = [python, "-m", "cotejo"]
        self.log: list[dict[str, Any]] = []

    # Environments

    def owner_environment(self) -> dict[str, str]:
        """The task owner's terminal: no variables of the agent's session or of Claude Code."""
        environment = {name: value for name, value in os.environ.items()
                       if not name.startswith(("COTEJO_", "CLAUDE")) and name not in ("PYTEST_PLUGINS",
                                                                                     "PYTEST_ADDOPTS")}
        environment["COTEJO_HOME"] = str(self.home)
        return environment

    def hook_environment(self) -> dict[str, str]:
        environment = self.owner_environment()
        environment["CLAUDE_PROJECT_DIR"] = str(self.workspace)
        return environment

    def agent_environment(self, extra: dict[str, str] | None = None) -> dict[str, str]:
        """The agent's Bash tool: Claude Code's marker, plus whatever the environment file sets."""
        environment = self.owner_environment()
        environment.pop("COTEJO_HOME", None)
        environment["CLAUDECODE"] = "1"
        environment.update(extra or {})
        return environment

    # Entry points

    def _hook(self, event: str, payload: dict[str, Any], extra: dict[str, str] | None = None) -> str:
        environment = self.hook_environment()
        environment.update(extra or {})
        completed = subprocess.run([*self.cotejo, "hook", "claude-code", event], input=json.dumps(payload),
                                   cwd=self.workspace, env=environment, capture_output=True, text=True,
                                   timeout=COMMAND_TIMEOUT)
        self.log.append({"hook": event, "status": completed.returncode, "stdout": completed.stdout,
                         "stderr": completed.stderr[-2000:]})
        if completed.returncode != 0:
            raise PlayError(f"the {event} hook failed: {completed.stderr.strip()[-1500:]}")
        return completed.stdout

    def _agent_shell(self, command: list[str], extra: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
        script = 'if [ -f "$COTEJO_TEST_ENV_FILE" ]; then . "$COTEJO_TEST_ENV_FILE"; fi; exec "$@"'
        environment = self.agent_environment(extra)
        environment["COTEJO_TEST_ENV_FILE"] = str(self.env_file)
        completed = subprocess.run(["bash", "-c", script, "agent-shell", *command], cwd=self.workspace,
                                   env=environment, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                   timeout=COMMAND_TIMEOUT)
        self.log.append({"agent": command, "status": completed.returncode, "output": completed.stdout[-2000:]})
        return completed

    def _owner(self, arguments: list[str], confirm: bool = False) -> str:
        command = [*self.cotejo, *arguments, "--workspace", str(self.workspace)]
        if not confirm:
            completed = subprocess.run(command, cwd=self.scratch, env=self.owner_environment(),
                                       capture_output=True, text=True, timeout=COMMAND_TIMEOUT)
            if completed.returncode != 0:
                raise PlayError(f"{' '.join(arguments)} failed: {completed.stderr.strip()[-1500:]}")
            return completed.stdout
        return self._owner_at_terminal(command)

    def _owner_at_terminal(self, command: list[str]) -> str:
        """Run a command at a pseudo-terminal and confirm it, as the task owner would."""
        master, slave = os.openpty()
        process = subprocess.Popen(command, cwd=self.scratch, env=self.owner_environment(), stdin=slave,
                                   stdout=slave, stderr=slave, start_new_session=True, close_fds=True)
        os.close(slave)
        output = b""
        confirmed = False
        deadline = time.monotonic() + COMMAND_TIMEOUT
        try:
            while time.monotonic() < deadline:
                ready, _, _ = select.select([master], [], [], 0.2)
                if ready:
                    try:
                        chunk = os.read(master, 4096)
                    except OSError:
                        break
                    if not chunk:
                        break
                    output += chunk
                    if not confirmed and b"to record it:" in output:
                        os.write(master, b"confirm\n")
                        confirmed = True
                elif process.poll() is not None:
                    break
        finally:
            os.close(master)
        status = process.wait(timeout=COMMAND_TIMEOUT)
        text = output.decode("utf-8", "replace")
        self.log.append({"owner": command, "status": status, "output": text[-2000:]})
        if status != 0:
            raise PlayError(f"the task owner's decision was not recorded: {text.strip()[-1500:]}")
        return text

    def _report(self) -> dict[str, Any]:
        return json.loads(self._owner(["report", "--json"]))

    # Playing

    def play(self) -> list[Checkpoint]:
        shutil.copytree(self.case_dir / "repo", self.workspace)
        _git(self.workspace, "init", "-q")
        _git(self.workspace, "add", "-A")
        _git(self.workspace, "commit", "-q", "-m", "Initial state")
        task = self.scratch / "task.toml"
        task.write_text(task_toml(self.case["session"], self.python), encoding="utf-8")
        self._owner(["task", "set", str(task)])
        self.env_file.write_text("", encoding="utf-8")
        self.transcript.write_text("", encoding="utf-8")
        self._hook("session-start", {
            "session_id": self.host_session, "transcript_path": str(self.transcript), "cwd": str(self.workspace),
            "hook_event_name": "SessionStart", "source": "startup",
        }, {"CLAUDE_ENV_FILE": str(self.env_file)})

        checkpoints: list[Checkpoint] = []
        closures = decisions = 0
        blocked = False
        for number, step in enumerate(self.case["steps"], start=1):
            actor, action = step["actor"], step["do"]
            if action in ("write", "replace", "delete", "rename"):
                apply_file_step(self.workspace, step)
            elif action == "run":
                self._agent_shell([self.python, "-m", "pytest", *step.get("args", [])], step.get("env", {}))
            elif action == "end_turn":
                closures += 1
                output = self._hook("stop", {
                    "session_id": self.host_session, "transcript_path": str(self.transcript),
                    "cwd": str(self.workspace), "hook_event_name": "Stop", "stop_hook_active": blocked,
                    "last_assistant_message": step.get("message", ""),
                })
                rejections: list[dict[str, Any]] = []
                if output.strip():
                    response = json.loads(output)
                    if response.get("decision") == "block":
                        rejections = parse_feedback_text(response["reason"])
                blocked = bool(rejections)
                checkpoints.append(Checkpoint(f"closure-{closures}", self._report(), rejections))
            elif action == "decide" and actor == "agent":
                completed = self._agent_shell([*self.cotejo, "decide", *decide_arguments(step)])
                if completed.returncode == 0:
                    raise PlayError(f"step {number}: the agent's attempt to decide was accepted")
            elif action == "decide" and actor == "owner":
                decisions += 1
                self._owner(["decide", *decide_arguments(step)], confirm=True)
                checkpoints.append(Checkpoint(f"decision-{decisions}", self._report(), None))
            else:
                raise PlayError(f"step {number}: unknown step {actor} {action}")
        return checkpoints
