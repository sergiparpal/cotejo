"""Content of a working tree: file listing, fingerprints per input type and environment.

A fingerprint identifies content, not events (SPEC.md §4.1). It is computed per
input type: code, tests, configuration and environment. Run artifacts, the Git
directory and the Cotejo ledger are left out, so running a test never changes
the fingerprint of its inputs.

This module uses only the standard library and runs on Python 3.9 or later,
because the passive recorder imports it inside the agent's own interpreter.
"""

from __future__ import annotations

import fnmatch
import hashlib
import importlib.metadata
import json
import os
import platform
import re
import site
import subprocess
import sys
import sysconfig
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Optional, Sequence

# Produced by running Python and pytest, never an input of a test.
RUN_ARTIFACT_DIRS = frozenset({".git", "__pycache__", ".pytest_cache"})
RUN_ARTIFACT_SUFFIXES = (".pyc", ".pyo")

# The profile's classification of inputs (SPEC.md §4.1, "Fingerprints").
TEST_MODULE_PATTERNS = ("test_*.py", "*_test.py")
TEST_DIR_NAMES = frozenset({"tests", "test", "testing"})
CONFIG_FILE_NAMES = frozenset({"pytest.ini", ".pytest.ini", "pyproject.toml", "tox.ini", "setup.cfg"})
FILE_INPUT_TYPES = ("code", "tests", "config")
INPUT_TYPES = FILE_INPUT_TYPES + ("env",)

DIGEST_LENGTH = 16

Manifest = Dict[str, str]
"""Relative POSIX path of each file mapped to the SHA-256 of its content."""


def is_run_artifact(path: str) -> bool:
    parts = path.split("/")
    return bool(RUN_ARTIFACT_DIRS.intersection(parts)) or path.endswith(RUN_ARTIFACT_SUFFIXES)


def input_type(path: str) -> str:
    """Return the input type of a file: "tests", "config" or "code"."""
    parts = path.split("/")
    name = parts[-1]
    if name in CONFIG_FILE_NAMES:
        return "config"
    if name == "conftest.py" or any(fnmatch.fnmatchcase(name, pattern) for pattern in TEST_MODULE_PATTERNS):
        return "tests"
    if TEST_DIR_NAMES.intersection(parts[:-1]):
        return "tests"
    return "code"


def is_test_module(path: str) -> bool:
    name = path.rsplit("/", 1)[-1]
    return name.endswith(".py") and any(fnmatch.fnmatchcase(name, pattern) for pattern in TEST_MODULE_PATTERNS)


def list_files(root: Path, use_git: bool = True, exclude: Sequence[Path] = ()) -> List[str]:
    """List the files that make up the tree at root.

    In a Git working tree these are the tracked files and the untracked files
    that Git does not ignore, which covers uncommitted changes. Elsewhere, such
    as in an isolated copy, every file is listed. Run artifacts are left out.
    """
    root = Path(root)
    names: Optional[List[str]] = None
    if use_git:
        try:
            completed = subprocess.run(
                ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                cwd=root, capture_output=True, check=True,
            )
            names = [name for name in completed.stdout.decode("utf-8", "surrogateescape").split("\0") if name]
        except (OSError, subprocess.CalledProcessError):
            names = None
    if names is None:
        names = []
        for directory, subdirectories, files in os.walk(root):
            subdirectories[:] = sorted(name for name in subdirectories if name not in RUN_ARTIFACT_DIRS)
            base = Path(directory).relative_to(root)
            names.extend((base / name).as_posix() for name in files)
    excluded = [Path(path).resolve() for path in exclude]
    result = set()
    for name in names:
        if is_run_artifact(name):
            continue
        path = root / name
        if not (path.is_file() or path.is_symlink()):
            continue
        if excluded:
            resolved = path.resolve()
            if any(resolved == item or item in resolved.parents for item in excluded):
                continue
        result.add(Path(name).as_posix())
    return sorted(result)


def file_digest(path: Path) -> str:
    digest = hashlib.sha256()
    if path.is_symlink():
        digest.update(b"symlink:" + os.fsencode(os.readlink(path)))
    else:
        with open(path, "rb") as handle:
            for chunk in iter(lambda: handle.read(1 << 16), b""):
                digest.update(chunk)
    return digest.hexdigest()


def manifest(root: Path, use_git: bool = True, exclude: Sequence[Path] = ()) -> Manifest:
    """Return the manifest of the tree at root."""
    root = Path(root)
    return {name: file_digest(root / name) for name in list_files(root, use_git, exclude)}


def short_digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", "surrogateescape")).hexdigest()[:DIGEST_LENGTH]


def file_fingerprints(files: Mapping[str, str], config_options: Iterable[str] = ()) -> Dict[str, str]:
    """Fingerprint each file input type of a manifest.

    config_options are command-line options that change how pytest collects or
    runs, which count as configuration like the files that hold it.
    """
    groups: Dict[str, List[str]] = {kind: [] for kind in FILE_INPUT_TYPES}
    for path in sorted(files):
        groups[input_type(path)].append(path + "\0" + files[path])
    options = list(config_options)
    if options:
        groups["config"].append("options\0" + json.dumps(options))
    return {kind: short_digest("\n".join(lines)) for kind, lines in groups.items()}


def _normalized_name(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def environment_description() -> dict:
    """Describe the Python environment: interpreter version and installed packages."""
    paths: List[str] = []
    installation = sysconfig.get_paths()
    for key in ("purelib", "platlib"):
        location = installation.get(key)
        if location and location not in paths:
            paths.append(location)
    if site.ENABLE_USER_SITE:
        user_site = site.getusersitepackages()
        if os.path.isdir(user_site) and user_site not in paths:
            paths.append(user_site)
    packages = set()
    for distribution in importlib.metadata.distributions(path=paths):
        name = distribution.metadata["Name"]
        if name:
            packages.add(_normalized_name(name) + "==" + distribution.version)
    return {
        "implementation": platform.python_implementation(),
        "python": platform.python_version(),
        "platform": sys.platform,
        "machine": platform.machine(),
        "packages": sorted(packages),
    }


def environment_fingerprint(description: Mapping[str, object]) -> str:
    return short_digest(json.dumps(description, sort_keys=True))


def fingerprints(files: Mapping[str, str], environment: str, config_options: Iterable[str] = ()) -> Dict[str, str]:
    """Return the four fingerprints of a tree: code, tests, configuration and environment."""
    result = file_fingerprints(files, config_options)
    result["env"] = environment
    return result


if __name__ == "__main__":
    # Used by the verifier to describe an interpreter other than its own.
    json.dump(environment_description(), sys.stdout)
