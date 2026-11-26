"""Storage of a session ledger: ordered entries, content-addressed blobs and run streams.

A session lives in its own directory, outside the working tree:

    session.json       settings, requirements and the initial snapshot
    ledger.jsonl       one entry per line, in session order
    blobs/             file contents, addressed by their SHA-256
    runs/<id>.jsonl    what a pytest run observed, streamed as it happens
    reports/           the reports written for the task owner

Every entry carries its order within the session, the actor and a reference to
what originated it (SPEC.md §4.5). Appending takes an exclusive lock, because
the passive recorder writes from the agent's process while Cotejo writes from
the host's hooks.

This module uses only the standard library and runs on Python 3.9 or later,
because the passive recorder imports it inside the agent's own interpreter.
"""

from __future__ import annotations

import datetime
import fcntl
import hashlib
import json
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional


def now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="milliseconds")


def write_atomic(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(prefix=".tmp-", dir=path.parent)
    try:
        with os.fdopen(handle, "wb") as stream:
            stream.write(data)
        os.replace(temporary, path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


def write_json(path: Path, value: Any) -> None:
    write_atomic(path, (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


class Store:
    """The files of one session ledger."""

    def __init__(self, directory: Path) -> None:
        self.directory = Path(directory)

    @property
    def ledger_path(self) -> Path:
        return self.directory / "ledger.jsonl"

    @property
    def session_path(self) -> Path:
        return self.directory / "session.json"

    @property
    def reports_dir(self) -> Path:
        return self.directory / "reports"

    def run_path(self, run_id: str) -> Path:
        return self.directory / "runs" / (run_id + ".jsonl")

    @contextmanager
    def locked(self) -> Iterator[None]:
        self.directory.mkdir(parents=True, exist_ok=True)
        with open(self.directory / "ledger.lock", "a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(lock, fcntl.LOCK_UN)

    def append(self, kind: str, actor: str, payload: Dict[str, Any], origin: Optional[int] = None) -> Dict[str, Any]:
        """Append an entry and return it with its order in the session."""
        with self.locked():
            counter = self.directory / "ledger.next"
            order = int(counter.read_text()) if counter.exists() else 1
            entry = {"order": order, "at": now(), "actor": actor, "kind": kind, "origin": origin, **payload}
            with open(self.ledger_path, "a", encoding="utf-8") as ledger:
                ledger.write(json.dumps(entry, ensure_ascii=False) + "\n")
            counter.write_text(str(order + 1))
        return entry

    def entries(self, kind: Optional[str] = None) -> List[Dict[str, Any]]:
        if not self.ledger_path.exists():
            return []
        with open(self.ledger_path, encoding="utf-8") as ledger:
            entries = [json.loads(line) for line in ledger if line.strip()]
        return [entry for entry in entries if kind is None or entry["kind"] == kind]

    # Blobs

    def blob_path(self, digest: str) -> Path:
        return self.directory / "blobs" / digest[:2] / digest[2:]

    def put_blob(self, data: bytes) -> str:
        digest = hashlib.sha256(data).hexdigest()
        path = self.blob_path(digest)
        if not path.exists():
            write_atomic(path, data)
        return digest

    def has_blob(self, digest: str) -> bool:
        return self.blob_path(digest).exists()

    def blob(self, digest: str) -> bytes:
        return self.blob_path(digest).read_bytes()

    def store_files(self, root: Path, files: Dict[str, str]) -> None:
        """Keep the content of the given files of the tree at root, if it is not kept yet."""
        for name, digest in files.items():
            if self.has_blob(digest):
                continue
            path = Path(root) / name
            if path.is_symlink():
                continue
            data = path.read_bytes()
            if hashlib.sha256(data).hexdigest() == digest:
                write_atomic(self.blob_path(digest), data)

    # Run streams

    def append_run_record(self, run_id: str, record: Dict[str, Any]) -> None:
        path = self.run_path(run_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a", encoding="utf-8") as stream:
            stream.write(json.dumps(record, ensure_ascii=False) + "\n")

    def run_records(self, run_id: str) -> List[Dict[str, Any]]:
        path = self.run_path(run_id)
        if not path.exists():
            return []
        with open(path, encoding="utf-8") as stream:
            return [json.loads(line) for line in stream if line.strip()]
