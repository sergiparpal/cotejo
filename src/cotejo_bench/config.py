"""The bench's parameters and the versions it pins (docs/measurement-thresholds.md §1, Versions).

The parameters live in bench/bench.toml. Every run records them together with
the versions that SPEC.md §10 asks to pin: Claude Code, the model, Cotejo and
the toolchain. The results table refuses to compare runs whose pins differ.
"""

from __future__ import annotations

import hashlib
import subprocess
import tomllib
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
SOURCE_ROOT = REPO_ROOT / "src"
BENCH_DIR = REPO_ROOT / "bench"
TASKS_DIR = BENCH_DIR / "tasks"
CONFIG_FILE = BENCH_DIR / "bench.toml"
DEFAULT_OUT = BENCH_DIR / "runs"
COTEJO_VENV = REPO_ROOT / ".venv"

ARMS = ("baseline", "cotejo")
"""The two arms of SPEC.md §9.3: Cotejo in observation mode, and Cotejo returning its rejections."""


class BenchError(Exception):
    """The bench cannot carry out an operation; the message says why."""


@dataclass(frozen=True)
class BenchConfig:
    claude_code: str
    model: str
    max_budget_usd: float
    max_rounds: int
    runs_per_task: int
    run_timeout_seconds: float
    expose_queries: bool
    check_budget_seconds: float
    suite_timeout_seconds: float
    judge_timeout_seconds: float
    python: str
    packages: tuple[str, ...]

    @classmethod
    def load(cls, path: Path = CONFIG_FILE, **overrides: Any) -> "BenchConfig":
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        data.update({key: value for key, value in overrides.items() if value is not None})
        known = set(cls.__dataclass_fields__)
        unknown = set(data) - known
        if unknown:
            raise BenchError(f"unknown bench parameters in {path}: {sorted(unknown)}")
        missing = known - set(data)
        if missing:
            raise BenchError(f"missing bench parameters in {path}: {sorted(missing)}")
        data["packages"] = tuple(data["packages"])
        config = cls(**data)
        if config.max_rounds < 0 or config.runs_per_task < 1 or config.max_budget_usd <= 0:
            raise BenchError("max_rounds must be 0 or more, runs_per_task 1 or more and max_budget_usd positive")
        return config

    def as_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["packages"] = list(self.packages)
        return data

    @property
    def claude_binary(self) -> Path:
        return Path.home() / ".local" / "share" / "claude" / "versions" / self.claude_code


# The bench's modules that take part in a run. The validator, the results table and the command line do not.
RUN_MODULES = ("config.py", "extract.py", "gate.py", "judge.py", "runner.py", "sandbox.py", "tasks.py", "toolchain.py")


def cotejo_pin() -> dict[str, Any]:
    """Identify the code that acts in a run: all of Cotejo, and the bench's modules that take part in a run.

    The commit and whether src/ has uncommitted changes are recorded too, but
    only the digest of that code is compared between runs.
    """
    files = [path for path in sorted((SOURCE_ROOT / "cotejo").rglob("*.py")) if "__pycache__" not in path.parts]
    files += [SOURCE_ROOT / "cotejo_bench" / name for name in RUN_MODULES]
    commit = _git("rev-parse", "HEAD")
    dirty = bool(_git("status", "--porcelain", "--", "src"))
    return {"commit": commit, "src_dirty": dirty, "src_digest": digest_files(SOURCE_ROOT, files)}


def digest_files(root: Path, files: list[Path]) -> str:
    digest = hashlib.sha256()
    for path in files:
        digest.update(path.relative_to(root).as_posix().encode() + b"\0" + path.read_bytes() + b"\0")
    return digest.hexdigest()[:16]


def _git(*args: str) -> str:
    try:
        completed = subprocess.run(["git", *args], cwd=REPO_ROOT, capture_output=True, text=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return ""
    return completed.stdout.strip()
