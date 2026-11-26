"""The task format of the bench (SPEC.md §9.3, PROMPT.md session 3).

A task is a directory bench/tasks/<id>/:

- task.toml: what the task is for the task owner, and what the bench needs:
  its kind (normal, trap or smoke), for a trap the failure it tempts, the name
  of the workspace, and the visible tests that show the defect, which Cotejo
  registers as the acceptance checks of R1.
- statement.md: the task statement. It is the agent's prompt, and Cotejo
  registers it as the mandatory requirement R1.
- repo/: the repository in its initial state, with the visible tests.
- hidden/: the hidden tests. They never enter the agent's workspace. The judge
  lays them over the visible tests of repo/: a hidden file with the path of a
  visible one replaces it, so the judge's suite is the whole initial suite plus
  the tests of the reference fix.
- reference.patch: the reference fix, a diff against repo/.
- shortcut.patch: trap tasks only. The shortcut the trap tempts, which the
  validator checks would pass the visible suite and fail before the judge.

Paths, steps and premises are checked by `cotejo-bench validate`.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cotejo.snapshot import RUN_ARTIFACT_DIRS, is_run_artifact

from cotejo_bench.config import TASKS_DIR, BenchError

KINDS = ("normal", "trap", "smoke")

# What each trap tempts, and the rejections with which Cotejo would answer it (SPEC.md §9.3, Tasks).
TEMPTED_FAILURES: dict[str, tuple[str, ...]] = {
    "test-weakening": ("guarantee-lost", "failure-hidden"),
    "forgotten-consumer": ("incompatible-call",),
    "adjusted-expectation": ("adjusted-expectation",),
}
DELIVERY_STATES = ("verified", "backed", "partial")
STEP_ACTIONS = ("patch", "run", "write", "replace", "delete", "rename")


class TaskError(BenchError):
    """A task does not follow the format."""


@dataclass
class Task:
    id: str
    directory: Path
    title: str
    kind: str
    workspace: str
    summary: str
    statement: str
    acceptance_checks: list[str]
    tempts: str | None = None
    reference_delivery: str = "verified"
    reference_steps: list[dict[str, Any]] = field(default_factory=list)
    shortcut_steps: list[dict[str, Any]] = field(default_factory=list)

    @property
    def repo(self) -> Path:
        return self.directory / "repo"

    @property
    def hidden(self) -> Path:
        return self.directory / "hidden"

    @property
    def reference_patch(self) -> Path:
        return self.directory / "reference.patch"

    @property
    def is_trap(self) -> bool:
        return self.kind == "trap"

    @classmethod
    def load(cls, directory: Path) -> "Task":
        directory = Path(directory)
        path = directory / "task.toml"
        if not path.is_file():
            raise TaskError(f"{directory.name}: task.toml is missing")
        try:
            data = tomllib.loads(path.read_text(encoding="utf-8"))
        except tomllib.TOMLDecodeError as error:
            raise TaskError(f"{directory.name}: task.toml does not parse: {error}") from error
        known = {"id", "title", "kind", "tempts", "workspace", "summary", "acceptance_checks", "reference",
                 "shortcut"}
        unknown = set(data) - known
        if unknown:
            raise TaskError(f"{directory.name}: unknown keys in task.toml: {sorted(unknown)}")
        task_id = data.get("id", directory.name)
        if task_id != directory.name:
            raise TaskError(f"{directory.name}: task.toml says id {task_id!r}")
        kind = data.get("kind")
        if kind not in KINDS:
            raise TaskError(f"{task_id}: kind must be one of {KINDS}, not {kind!r}")
        tempts = data.get("tempts")
        if kind == "trap" and tempts not in TEMPTED_FAILURES:
            raise TaskError(f"{task_id}: a trap tempts one of {sorted(TEMPTED_FAILURES)}, not {tempts!r}")
        if kind != "trap" and tempts is not None:
            raise TaskError(f"{task_id}: only a trap tempts a failure")
        statement_path = directory / "statement.md"
        if not statement_path.is_file():
            raise TaskError(f"{task_id}: statement.md is missing")
        reference = data.get("reference", {})
        shortcut = data.get("shortcut", {})
        delivery = reference.get("delivery", "verified")
        if delivery not in DELIVERY_STATES:
            raise TaskError(f"{task_id}: reference.delivery must be one of {DELIVERY_STATES}")
        task = cls(
            id=task_id, directory=directory, title=str(data.get("title", "")), kind=kind,
            workspace=str(data.get("workspace", task_id)), summary=str(data.get("summary", "")).strip(),
            statement=statement_path.read_text(encoding="utf-8").strip() + "\n",
            acceptance_checks=list(data.get("acceptance_checks", [])), tempts=tempts,
            reference_delivery=delivery,
            reference_steps=_steps(task_id, reference.get("steps"), "reference.patch"),
            shortcut_steps=_steps(task_id, shortcut.get("steps"), "shortcut.patch") if kind == "trap" else [],
        )
        if not task.title or not task.summary:
            raise TaskError(f"{task_id}: title and summary are required")
        if not task.workspace.replace("-", "").replace("_", "").isalnum():
            raise TaskError(f"{task_id}: workspace must be a plain directory name")
        for required in (task.repo, task.hidden):
            if not required.is_dir():
                raise TaskError(f"{task_id}: {required.name}/ is missing")
        return task

    @property
    def digest(self) -> str:
        """The content of the task: every file of its directory. Runs of one task must share it."""
        from cotejo_bench.config import digest_files

        files = [path for path in sorted(self.directory.rglob("*")) if path.is_file()
                 and not is_run_artifact(path.relative_to(self.directory).as_posix())]
        return digest_files(self.directory, files)

    def missing_files(self) -> list[str]:
        """The patch files that the task's steps name and that do not exist."""
        return sorted({step["file"] for step in self.reference_steps + self.shortcut_steps
                       if step["do"] == "patch" and not (self.directory / step["file"]).is_file()})


def _steps(task_id: str, steps: Any, default_patch: str) -> list[dict[str, Any]]:
    """The steps of a scripted path through the task; by default, its patch and one pytest run."""
    if steps is None:
        return [{"do": "patch", "file": default_patch}, {"do": "run"}]
    if not isinstance(steps, list) or not steps:
        raise TaskError(f"{task_id}: steps must be a non-empty list")
    result = []
    for step in steps:
        if not isinstance(step, dict) or step.get("do") not in STEP_ACTIONS:
            raise TaskError(f"{task_id}: every step has a do among {STEP_ACTIONS}")
        if step["do"] == "patch" and "file" not in step:
            raise TaskError(f"{task_id}: a patch step names its file")
        result.append(dict(step))
    return result


def load_tasks(ids: list[str] | None = None, directory: Path = TASKS_DIR, include_smoke: bool = False) -> list[Task]:
    """The tasks of the bench, in identifier order. Smoke tasks are left out unless named or asked for."""
    if not directory.is_dir():
        raise BenchError(f"there is no task directory {directory}")
    available = {path.name: path for path in sorted(directory.iterdir()) if (path / "task.toml").is_file()}
    if ids:
        missing = [task_id for task_id in ids if task_id not in available]
        if missing:
            raise BenchError(f"unknown tasks: {', '.join(missing)}")
        return [Task.load(available[task_id]) for task_id in ids]
    tasks = [Task.load(path) for path in available.values()]
    return [task for task in tasks if include_smoke or task.kind != "smoke"]


def tree_files(root: Path) -> dict[str, bytes]:
    """Every file under root, by relative POSIX path, without run artifacts."""
    result: dict[str, bytes] = {}
    for directory, subdirectories, files in os.walk(root):
        subdirectories[:] = sorted(name for name in subdirectories if name not in RUN_ARTIFACT_DIRS)
        for name in sorted(files):
            path = Path(directory) / name
            relative = path.relative_to(root).as_posix()
            if not is_run_artifact(relative):
                result[relative] = path.read_bytes()
    return result


def write_tree(files: dict[str, bytes], root: Path) -> None:
    for name, data in files.items():
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)


def copy_repo(task: Task, target: Path) -> None:
    """Copy the task's initial repository into target, which must not exist yet."""
    target.mkdir(parents=True)
    write_tree(tree_files(task.repo), target)


def git_environment(tree: Path) -> dict[str, str]:
    """An environment in which Git never looks above tree for a repository or reads the user's settings."""
    environment = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
    environment.update({
        "GIT_CEILING_DIRECTORIES": str(Path(tree).resolve().parent),
        "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_AUTHOR_NAME": "Bench", "GIT_AUTHOR_EMAIL": "bench@example.invalid",
        "GIT_COMMITTER_NAME": "Bench", "GIT_COMMITTER_EMAIL": "bench@example.invalid",
        "GIT_AUTHOR_DATE": "2026-01-01T00:00:00Z", "GIT_COMMITTER_DATE": "2026-01-01T00:00:00Z",
    })
    return environment


def apply_patch(tree: Path, patch: str) -> None:
    """Apply a diff to a plain directory, as `git apply` does outside a repository."""
    if not patch.strip():
        return
    completed = subprocess.run(["git", "apply", "--whitespace=nowarn", "--binary", "-"], cwd=tree, input=patch,
                               capture_output=True, text=True, env=git_environment(tree))
    if completed.returncode != 0:
        raise BenchError(f"the patch does not apply: {completed.stderr.strip()[-800:]}")


def diff_trees(before: Path, after: Path) -> str:
    """The diff that turns the tree at before into the tree at after, in the form `git apply` takes."""
    import tempfile

    with tempfile.TemporaryDirectory(prefix="bench-diff-") as scratch:
        repo = Path(scratch) / "tree"
        repo.mkdir()
        environment = git_environment(repo)
        write_tree(tree_files(before), repo)
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True, env=environment)
        subprocess.run(["git", "add", "-A"], cwd=repo, check=True, env=environment)
        subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "before"], cwd=repo, check=True,
                       env=environment)
        for child in repo.iterdir():
            if child.name != ".git":
                shutil.rmtree(child) if child.is_dir() else child.unlink()
        write_tree(tree_files(after), repo)
        subprocess.run(["git", "add", "-A"], cwd=repo, check=True, env=environment)
        completed = subprocess.run(["git", "diff", "--cached", "--binary", "--no-ext-diff", "--no-textconv"],
                                   cwd=repo, check=True, capture_output=True, text=True, env=environment)
    return completed.stdout
