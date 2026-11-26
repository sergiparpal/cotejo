"""The pinned toolchain of every workspace and of the judge: one CPython and pytest with its dependencies.

Each environment is created with uv from its cache, offline, with every package
pinned and no dependency resolution, so that every run of every arm sees the
same interpreter and the same packages, and Cotejo's environment fingerprint
does not change between runs.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from cotejo_bench.config import BenchConfig, BenchError


def uv_binary() -> str:
    found = shutil.which("uv") or str(Path.home() / ".local" / "bin" / "uv")
    if not Path(found).exists():
        raise BenchError("uv is needed to create the pinned environments")
    return found


def _uv_environment() -> dict[str, str]:
    environment = {name: value for name, value in os.environ.items()
                   if name not in ("VIRTUAL_ENV", "UV_PROJECT_ENVIRONMENT", "PYTHONPATH", "PYTHONHOME")}
    environment["UV_NO_CONFIG"] = "1"
    return environment


def create_environment(path: Path, config: BenchConfig) -> Path:
    """Create a virtual environment at path with the pinned toolchain. Return its interpreter."""
    uv = uv_binary()
    run = {"capture_output": True, "text": True, "env": _uv_environment(), "cwd": str(path.parent)}
    completed = subprocess.run([uv, "venv", "--quiet", "--no-project", "--managed-python", "--python",
                                config.python, str(path)], **run)
    if completed.returncode != 0:
        raise BenchError(f"cannot create the environment {path}: {completed.stderr.strip()[-600:]}")
    python = path / "bin" / "python"
    completed = subprocess.run([uv, "pip", "install", "--quiet", "--offline", "--no-deps", "--python", str(python),
                                *config.packages], **run)
    if completed.returncode != 0:
        raise BenchError(f"cannot install the pinned packages in {path} from uv's cache "
                         f"(run `uv sync` once online): {completed.stderr.strip()[-600:]}")
    return python


def _pyvenv(environment: Path) -> dict[str, str]:
    values = {}
    for line in (environment / "pyvenv.cfg").read_text(encoding="utf-8").splitlines():
        key, _, value = line.partition("=")
        values[key.strip()] = value.strip()
    if "home" not in values:
        raise BenchError(f"{environment} has no pyvenv.cfg home")
    return values


def interpreter_paths(environment: Path) -> list[Path]:
    """The installation of the interpreter behind a virtual environment, to expose it in a sandbox.

    uv points an environment at a link named after the minor version, such as
    cpython-3.12-linux-x86_64-gnu, so both the link and its target are listed.
    """
    home = Path(_pyvenv(environment)["home"]).parent
    return list(dict.fromkeys([home, home.resolve()]))


def interpreter_version(environment: Path) -> str:
    """The exact version of the interpreter behind an environment, which the pins compare across runs."""
    return _pyvenv(environment).get("version_info", "")


def node_directory() -> Path | None:
    """The Node.js installation that pyright needs for Cotejo's c1e, if one can be found."""
    found = shutil.which("node")
    if found:
        return Path(found).resolve().parent.parent
    versions = Path.home() / ".nvm" / "versions" / "node"
    candidates = sorted(versions.glob("v*/bin/node")) if versions.is_dir() else []
    return candidates[-1].parent.parent if candidates else None


def tool_version(command: list[str]) -> str:
    try:
        completed = subprocess.run(command, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return (completed.stdout or completed.stderr).strip().splitlines()[0] if completed.returncode == 0 else ""
