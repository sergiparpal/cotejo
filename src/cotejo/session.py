"""Sessions: the task owner's settings, the Cotejo home and opening a session.

Opening a session takes the initial snapshot, keeps its content in the ledger
so that it can be reconstructed, and obtains the initial result of every test
by running the snapshot in an isolated copy (SPEC.md §4.4, identity and
budget). Without an initial snapshot there is no session.
"""

from __future__ import annotations

import hashlib
import os
import secrets
import subprocess
import sys
import tomllib
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from cotejo import __version__, snapshot
from cotejo.checks import DEFAULT_BUDGET_SECONDS, describe_environment, run_check
from cotejo.store import Store, now, read_json, write_json

PROFILE = "python-pytest-git"

MECHANISMS = [
    {"id": "c4a", "name": "Test freshness", "engine": "freshness", "output_class": "verdict", "version": __version__},
    {"id": "c1d", "name": "Test weakening", "engine": "oracle-integrity", "output_class": "verdict",
     "version": __version__},
    {"id": "c1e", "name": "Impact of a signature change", "engine": "static-impact", "output_class": "verdict",
     "version": __version__, "analyzer": "pyright", "queryable": True},
]

# Published once with the profile and returned when a session opens (SPEC.md §5).
STANDING_LIMITS = [
    "The passive recorder sees only pytest runs launched inside the workspace with the session's environment. "
    "A test launched another way leaves no trace.",
    "A test is not repeated at closure to look for instability: a change of inputs starts a new check.",
    "The environment fingerprint covers the Python version and the installed packages. Environment variables, "
    "external services, local databases and files that Git ignores are not covered.",
    "Without dependency information, any change in code, tests, configuration or environment makes a result stale.",
    "The adjusted-expectation rule relates versions of the same test: a test that was renamed or replaced by "
    "another is out of its reach.",
    "c1e covers direct calls whose callee the analyzer resolves. Uses through a computed name, functions passed "
    "as values and names in strings or configuration are reported as unresolved uses.",
    "Test inputs are classified by name: modules matching test_*.py or *_test.py, conftest.py files and files "
    "under directories named tests, test or testing. Configuration is pytest.ini, .pytest.ini, pyproject.toml, "
    "tox.ini and setup.cfg. Everything else is code.",
    "The verifier runs pytest from the workspace root, with the configuration files found there.",
    "Symbolic links are fingerprinted by their target but not reproduced in isolated copies.",
    "Host hooks are a guardrail, not a security boundary: an agent can bypass them through other execution paths.",
]


class CotejoError(Exception):
    """An operation cannot be carried out; the message says why."""


@dataclass
class Settings:
    mode: str = "observation"
    max_rounds: int = 1
    recorder: bool = True
    check_budget_seconds: float = DEFAULT_BUDGET_SECONDS
    python: str | None = None
    expose_queries: bool | None = None

    def __post_init__(self) -> None:
        if self.mode not in ("observation", "feedback"):
            raise CotejoError(f"mode must be observation or feedback, not {self.mode!r}")
        if not isinstance(self.max_rounds, int) or self.max_rounds < 0:
            raise CotejoError("max_rounds must be an integer, 0 or more")
        if self.expose_queries is None:
            self.expose_queries = self.mode == "feedback"


@dataclass
class RequirementSpec:
    id: str
    text: str
    mandatory: bool = True
    acceptance_checks: list[str] = field(default_factory=list)


@dataclass
class Task:
    settings: Settings
    requirements: list[RequirementSpec]

    @classmethod
    def from_toml(cls, text: str) -> "Task":
        data = tomllib.loads(text)
        section = data.get("session", data)
        known = {name for name in Settings.__dataclass_fields__}
        unknown = set(section) - known - {"requirements"}
        if unknown:
            raise CotejoError(f"unknown task settings: {sorted(unknown)}")
        settings = Settings(**{name: value for name, value in section.items() if name in known})
        requirements = []
        for item in section.get("requirements", []):
            if item.get("id") == "R0":
                raise CotejoError("R0 always applies and is not listed")
            requirements.append(RequirementSpec(
                id=item["id"], text=item["text"], mandatory=bool(item.get("mandatory", True)),
                acceptance_checks=list(item.get("acceptance_checks", [])),
            ))
        return cls(settings, requirements)

    @classmethod
    def default(cls) -> "Task":
        return cls(Settings(), [])


def workspace_root(directory: Path) -> Path:
    """The root of the Git working tree that contains directory."""
    try:
        completed = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=directory,
                                   capture_output=True, text=True, check=True)
    except (OSError, subprocess.CalledProcessError) as error:
        raise CotejoError(f"{directory} is not inside a Git working tree; this profile needs one") from error
    return Path(completed.stdout.strip()).resolve()


class Home:
    """Cotejo's own directory, outside every working tree: sessions, task settings and host mappings."""

    def __init__(self, path: Path | None = None) -> None:
        if path is None:
            configured = os.environ.get("COTEJO_HOME")
            if configured:
                path = Path(configured)
            else:
                state = os.environ.get("XDG_STATE_HOME") or str(Path.home() / ".local" / "state")
                path = Path(state) / "cotejo"
        self.path = Path(path).resolve()

    def workspace_dir(self, workspace: Path) -> Path:
        resolved = Path(workspace).resolve()
        key = resolved.name + "-" + hashlib.sha256(str(resolved).encode()).hexdigest()[:12]
        return self.path / "workspaces" / key

    def session_dir(self, session_id: str) -> Path:
        return self.path / "sessions" / session_id

    def task_path(self, workspace: Path) -> Path:
        return self.workspace_dir(workspace) / "task.toml"

    def load_task(self, workspace: Path, task_file: Path | None = None) -> Task:
        path = task_file or self.task_path(workspace)
        if not path.exists():
            if task_file is not None:
                raise CotejoError(f"task file {task_file} does not exist")
            return Task.default()
        return Task.from_toml(path.read_text(encoding="utf-8"))

    def active_session(self, workspace: Path) -> str | None:
        marker = self.workspace_dir(workspace) / "active"
        return marker.read_text().strip() if marker.exists() else None

    def set_active(self, workspace: Path, session_id: str) -> None:
        marker = self.workspace_dir(workspace) / "active"
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text(session_id + "\n")

    def host_session(self, workspace: Path, host: str, host_session_id: str) -> str | None:
        marker = self.workspace_dir(workspace) / "hosts" / host / _safe(host_session_id)
        return marker.read_text().strip() if marker.exists() else None

    def set_host_session(self, workspace: Path, host: str, host_session_id: str, session_id: str) -> None:
        marker = self.workspace_dir(workspace) / "hosts" / host / _safe(host_session_id)
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text(session_id + "\n")


def _safe(name: str) -> str:
    return "".join(character if character.isalnum() or character in "-_." else "_" for character in name)[:120]


def default_python(workspace: Path) -> str:
    for candidate in (workspace / ".venv" / "bin" / "python",):
        if candidate.exists():
            return str(candidate)
    return sys.executable


class Session:
    """An open session: its settings, its ledger and its initial snapshot."""

    def __init__(self, home: Home, session_id: str) -> None:
        self.home = home
        self.id = session_id
        self.store = Store(home.session_dir(session_id))
        if not self.store.session_path.exists():
            raise CotejoError(f"there is no session {session_id}")
        self.data: dict[str, Any] = read_json(self.store.session_path)

    @property
    def workspace(self) -> Path:
        return Path(self.data["workspace"])

    @property
    def settings(self) -> Settings:
        return Settings(**self.data["settings"])

    @property
    def python(self) -> str:
        return self.data["python"]

    @property
    def initial_files(self) -> dict[str, str]:
        return self.data["initial"]["files"]

    @property
    def initial_fingerprints(self) -> dict[str, str]:
        return self.data["initial"]["fingerprints"]

    @property
    def recorder_active(self) -> bool:
        return bool(self.data["recorder"]["active"])

    def update(self, **changes: Any) -> None:
        self.data.update(changes)
        write_json(self.store.session_path, self.data)

    def agent_environment(self) -> dict[str, str]:
        """Variables that the host sets for the agent's commands, so that the recorder sees its pytest runs."""
        variables = {
            "COTEJO_HOME": str(self.home.path),
            "COTEJO_WORKSPACE": str(self.workspace),
            "COTEJO_AGENT_SESSION": self.id,
        }
        if self.settings.recorder:
            variables["COTEJO_SESSION_DIR"] = str(self.store.directory)
        return variables


def find_session(home: Home, workspace: Path) -> Session:
    session_id = home.active_session(workspace)
    if session_id is None:
        raise CotejoError(f"no session is open for {workspace}")
    return Session(home, session_id)


def open_session(home: Home, workspace: Path, task: Task, host: str | None = None,
                 host_session_id: str | None = None) -> tuple[Session, dict[str, Any]]:
    """Open a session on the working tree at workspace and return it with the response to the client."""
    workspace = workspace_root(workspace)
    settings = task.settings
    session_id = now().replace("-", "").replace(":", "")[:15] + "-" + secrets.token_hex(3)
    store = Store(home.session_dir(session_id))
    store.directory.mkdir(parents=True, exist_ok=True)
    python = settings.python or default_python(workspace)
    files = snapshot.manifest(workspace, use_git=True, exclude=[home.path])
    store.store_files(workspace, files)
    environment = describe_environment(python)
    fingerprints = snapshot.fingerprints(files, snapshot.environment_fingerprint(environment))
    data = {
        "id": session_id,
        "cotejo": __version__,
        "profile": PROFILE,
        "workspace": str(workspace),
        "created": now(),
        "host": {"name": host, "session": host_session_id} if host else None,
        "settings": asdict(settings),
        "python": python,
        "initial": {"files": files, "fingerprints": fingerprints, "environment": environment, "run": None},
        "recorder": {"requested": settings.recorder, "active": settings.recorder},
        "mechanisms": MECHANISMS,
        "standing_limits": STANDING_LIMITS,
    }
    write_json(store.session_path, data)
    opening = store.append("session-open", "verifier", {
        "workspace": str(workspace), "fingerprints": fingerprints, "host": data["host"],
    })
    for requirement in task.requirements:
        checks = []
        for test in requirement.acceptance_checks:
            path = test.split("::", 1)[0]
            checks.append({"test": test, "file": path, "digest": files.get(path)})
        store.append("requirement", "owner", {
            "id": requirement.id, "text": requirement.text, "mandatory": requirement.mandatory,
            "version": 1, "acceptance_checks": checks, "source": "task settings",
        }, origin=opening["order"])
    initial_run = run_check(store, files, python=python, environment=fingerprints["env"],
                            budget=settings.check_budget_seconds, purpose="initial", checkpoint="session-open")
    data["initial"]["run"] = initial_run.order
    write_json(store.session_path, data)
    home.set_active(workspace, session_id)
    if host and host_session_id:
        home.set_host_session(workspace, host, host_session_id, session_id)
    session = Session(home, session_id)
    response = {
        "session": session_id,
        "workspace": str(workspace),
        "initial_fingerprints": fingerprints,
        "initial_tests": len(initial_run.collected or []),
        "initial_run": initial_run.id,
        "mode": settings.mode,
        "mechanisms": MECHANISMS,
        "profile": PROFILE,
        "profile_gaps": STANDING_LIMITS,
    }
    write_json(store.directory / "open-response.json", response)
    return session, response
