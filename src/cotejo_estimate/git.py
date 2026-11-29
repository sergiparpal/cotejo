"""Read-only questions to a repository's Git history, for the dates around a session.

Every command runs with optional locks off, so nothing in the repository is written. A question that
Git cannot answer returns None or an empty list.
"""

from __future__ import annotations

import os
import subprocess
from datetime import datetime

ENV = {**os.environ, "GIT_OPTIONAL_LOCKS": "0", "GIT_PAGER": "cat", "LC_ALL": "C"}


def run(root: str, *args: str, timeout: float = 30) -> str | None:
    if not root or not os.path.isdir(root):
        return None
    try:
        done = subprocess.run(["git", "-C", root, "-c", "core.quotepath=off", *args], capture_output=True,
                              text=True, timeout=timeout, env=ENV, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout if done.returncode == 0 else None


def commit_before(root: str, when: datetime | None) -> str | None:
    """The newest commit, on any branch, made before a moment."""
    if when is None:
        return None
    out = run(root, "rev-list", "-1", f"--before={when.isoformat()}", "--all")
    return out.strip() or None if out else None


def show(root: str, commit: str | None, rel: str) -> str | None:
    """A file's content at a commit, or None if the commit or the file is unknown."""
    if not commit:
        return None
    return run(root, "show", f"{commit}:{rel}")


def tracked(root: str, commit: str | None, rel: str) -> bool | None:
    if not commit:
        return None
    out = run(root, "ls-tree", "--name-only", commit, "--", rel)
    return None if out is None else bool(out.strip())


def log(root: str, *, since: datetime | None = None, until: datetime | None = None, paths: tuple[str, ...] = (),
        limit: int = 15) -> list[str]:
    """Commits on any branch, as `hash date subject` lines: the oldest `limit` of them, oldest first."""
    args = ["log", "--all", "--format=%h %cI %s"]
    if since:
        args.append(f"--since={since.isoformat()}")
    if until:
        args.append(f"--until={until.isoformat()}")
    if paths:
        args += ["--", *paths]
    out = run(root, *args)
    if not out:
        return []
    lines = [line for line in out.splitlines() if line.strip()]
    lines.reverse()  # oldest first
    return lines[:limit]
