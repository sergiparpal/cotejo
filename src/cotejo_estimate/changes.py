"""The file changes of a session, from the file tools' results and from the host's record of shell commands.

The file tools (Edit, MultiEdit, Write, NotebookEdit) report the path, and usually the whole file before
the change and a structured diff. Recent versions of Claude Code also report a diff of each file that a
shell command changed (`bashEditDiff`), at least for the files the agent had read. Where the host
records nothing, cotejo_estimate.shell reads the command itself.
"""

from __future__ import annotations

import fnmatch
import os
import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

IGNORED_PARTS = {".git", ".venv", "venv", "__pycache__", ".pytest_cache", "node_modules", ".mypy_cache",
                 ".ruff_cache", ".tox", ".claude"}
TEST_PATTERNS = ("test_*.py", "*_test.py", "conftest.py")
CONFIG_FILES = {"pytest.ini", "tox.ini", "setup.cfg", "pyproject.toml"}
PYTEST_SECTION = re.compile(r"^\s*\[(?:tool\.pytest[^\]]*|pytest|tool:pytest)\]", re.M)


@dataclass
class FileChange:
    order: int
    time: datetime | None
    actor: str
    tool: str
    path: str  # absolute
    rel: str  # relative to the repository root, or "" when outside it
    created: bool | None = None
    before: str | None = None
    after: str | None = None
    hunks: list[dict[str, Any]] = field(default_factory=list)
    command: str = ""
    failed: bool = False  # the shell command that made the change ended with an error
    turn: int = 0

    @property
    def known_diff(self) -> bool:
        return bool(self.hunks) or (self.before is not None and self.after is not None)


def inside(path: str, root: str) -> str:
    """The path relative to root, or "" if it lies outside root or in a folder the estimate ignores."""
    if not path or not root:
        return ""
    absolute = os.path.normpath(path if os.path.isabs(path) else os.path.join(root, path))
    base = os.path.normpath(root)
    if absolute == base or not absolute.startswith(base + os.sep):
        return ""
    rel = os.path.relpath(absolute, base)
    if any(part in IGNORED_PARTS for part in rel.split(os.sep)):
        return ""
    return rel.replace(os.sep, "/")


def is_test_file(rel: str) -> bool:
    name = rel.rsplit("/", 1)[-1]
    return any(fnmatch.fnmatch(name, pattern) for pattern in TEST_PATTERNS)


def is_pytest_config(change: FileChange) -> bool:
    name = change.rel.rsplit("/", 1)[-1]
    if name == "pytest.ini":
        return True
    if name not in CONFIG_FILES:
        return False
    texts = [text for text in (change.before, change.after) if text]
    if any(PYTEST_SECTION.search(text) for text in texts):
        return True
    for hunk in change.hunks:
        for line in hunk.get("lines") or []:
            if isinstance(line, str) and line[:1] in "+-" and "pytest" in line:
                return True
    return not texts and not change.hunks  # nothing known: err on the side of marking


def apply_edit(text: str | None, old: object, new: object, replace_all: bool) -> str | None:
    if text is None or not isinstance(old, str) or not isinstance(new, str) or old not in text:
        return None
    return text.replace(old, new) if replace_all else text.replace(old, new, 1)


def from_file_tool(tool: str, tool_input: dict[str, Any], result: dict[str, Any] | None) -> list[dict[str, Any]]:
    """The changes that one call of a file tool made, as keyword arguments for FileChange."""
    result = result or {}
    path = str(result.get("filePath") or tool_input.get("file_path") or tool_input.get("notebook_path") or "")
    if not path:
        return []
    hunks = [hunk for hunk in result.get("structuredPatch") or [] if isinstance(hunk, dict)]
    before = result.get("originalFile")
    before = before if isinstance(before, str) else None
    if tool == "Write":
        after = result.get("content", tool_input.get("content"))
        created = result.get("type") == "create" if result.get("type") else None
        return [{"path": path, "created": created, "before": before, "hunks": hunks,
                 "after": after if isinstance(after, str) else None}]
    if tool == "Edit":
        after = apply_edit(before, result.get("oldString", tool_input.get("old_string")),
                           result.get("newString", tool_input.get("new_string")),
                           bool(result.get("replaceAll", tool_input.get("replace_all"))))
        return [{"path": path, "created": False, "before": before, "after": after, "hunks": hunks}]
    if tool == "MultiEdit":
        if before is None and isinstance(result.get("originalFileContents"), str):
            before = result["originalFileContents"]
        after = before
        for edit in tool_input.get("edits") or []:
            if isinstance(edit, dict):
                after = apply_edit(after, edit.get("old_string"), edit.get("new_string"), bool(edit.get("replace_all")))
        return [{"path": path, "created": False, "before": before, "after": after, "hunks": hunks}]
    if tool == "NotebookEdit":
        return [{"path": path, "created": None, "hunks": hunks}]
    return []


def from_bash_diff(result: dict[str, Any] | None) -> list[dict[str, Any]] | None:
    """The changes that the host recorded for a shell command, or None if it recorded none."""
    diff = (result or {}).get("bashEditDiff")
    if not isinstance(diff, dict):
        return None
    changes: list[dict[str, Any]] = []
    listed: set[str] = set()
    for entry in diff.get("files") or []:
        if isinstance(entry, dict) and entry.get("filePath"):
            listed.add(str(entry["filePath"]))
            created = entry.get("created")
            changes.append({"path": str(entry["filePath"]),
                            "created": bool(created) if isinstance(created, bool) else None,
                            "hunks": [hunk for hunk in entry.get("hunks") or [] if isinstance(hunk, dict)]})
    for path in diff.get("changedFiles") or []:
        if isinstance(path, str) and path not in listed:
            changes.append({"path": path, "created": None, "hunks": []})
    return changes
