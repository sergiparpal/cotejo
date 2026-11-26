"""Checks and runs.

A check is identified by the fingerprints of its four input types (SPEC.md
§4.1). A run is one execution of pytest: recorded passively when the agent
launches it, or launched by the verifier in an isolated copy of a tree that
can mix inputs from different moments, such as the initial tests on the final
code. The verifier never runs anything in the working tree.
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping

from cotejo import snapshot
from cotejo.store import Store

SOURCE_DIR = Path(__file__).resolve().parent.parent

NO_RESULT = "no-result"
NOT_COLLECTED = "not-collected"
PASSED = "passed"
FAILURES = frozenset({"failed:assertion", "failed:other", "error"})
NOT_SATISFIED = frozenset({"not-collected", "skipped", "xfailed", "xpassed"})

DEFAULT_BUDGET_SECONDS = 300.0
OUTPUT_TAIL = 2000


def identity(fingerprints: Mapping[str, str]) -> str:
    return " ".join(f"{kind}:{fingerprints[kind]}" for kind in snapshot.INPUT_TYPES)


@dataclass
class Run:
    """What one pytest run observed."""

    order: int
    actor: str
    purpose: str
    selection: str
    args: list[str]
    fingerprints: dict[str, str]
    files: dict[str, str]
    collected: list[str] | None
    outcomes: dict[str, str]
    failures: dict[str, dict[str, Any]]
    collection_errors: list[dict[str, Any]]
    finished: bool
    cause: str | None = None
    checkpoint: str | None = None
    started: str | None = None
    output: str = ""
    duration: float | None = None
    extra: dict[str, Any] = field(default_factory=dict)

    @property
    def id(self) -> str:
        return f"run-{self.order}"

    @property
    def identity(self) -> str:
        return identity(self.fingerprints)

    def result(self, test: str) -> str | None:
        """The outcome of a test in this run, or None when the run says nothing about it.

        A run made with the default selection that did not collect a test shows
        that the test is not collected. A test collected without an outcome has
        no result.
        """
        if self.collected is None:
            return NO_RESULT if self.actor == "verifier" else None
        if test in self.outcomes:
            return self.outcomes[test]
        if test in self.collected:
            return NO_RESULT
        if self.selection == "default":
            return NOT_COLLECTED
        return None


def _parse_records(records: list[dict[str, Any]]) -> dict[str, Any]:
    parsed: dict[str, Any] = {
        "header": {}, "collected": None, "outcomes": {}, "failures": {}, "collection_errors": [], "end": None,
    }
    for record in records:
        if "header" in record:
            parsed["header"] = record["header"]
        elif "collected" in record:
            parsed["collected"] = record["collected"]
        elif "test" in record:
            parsed["outcomes"][record["test"]] = record["outcome"]
            if "failure" in record:
                parsed["failures"][record["test"]] = record["failure"]
        elif "collection_error" in record:
            parsed["collection_errors"].append(record)
        elif "end" in record:
            parsed["end"] = record
    return parsed


def load_runs(store: Store) -> list[Run]:
    """Every run of the session, in session order."""
    runs = []
    for entry in store.entries("run"):
        parsed = _parse_records(store.run_records(str(entry["order"])))
        header = parsed["header"]
        runs.append(Run(
            order=entry["order"],
            actor=entry["actor"],
            purpose=entry.get("purpose", "agent"),
            selection=entry.get("selection", header.get("selection", "selective")),
            args=entry.get("args", header.get("args", [])),
            fingerprints=entry.get("fingerprints") or header.get("fingerprints", {}),
            files=header.get("files", {}),
            collected=parsed["collected"],
            outcomes=parsed["outcomes"],
            failures=parsed["failures"],
            collection_errors=parsed["collection_errors"],
            finished=parsed["end"] is not None,
            cause=entry.get("cause"),
            checkpoint=entry.get("checkpoint"),
            started=header.get("started", entry.get("at")),
            output=header.get("output", ""),
            duration=entry.get("duration"),
            extra={"observed_env": entry.get("observed_env")},
        ))
    return runs


def materialize(store: Store, files: Mapping[str, str], root: Path) -> list[str]:
    """Write a tree from the ledger's blobs. Return the files that could not be written."""
    missing = []
    for name, digest in files.items():
        if not store.has_blob(digest):
            missing.append(name)
            continue
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(store.blob(digest))
    return missing


def verifier_environment(extra: Mapping[str, str] | None = None) -> dict[str, str]:
    """The environment of the verifier's processes: the host's, without Cotejo's agent settings.

    PYTEST_ADDOPTS is removed so that a check runs with the configuration its
    files declare, which is what the configuration fingerprint covers.
    """
    environment = {name: value for name, value in os.environ.items()
                   if not name.startswith("COTEJO_") and name != "PYTEST_ADDOPTS"}
    plugins = [name.strip() for name in environment.get("PYTEST_PLUGINS", "").split(",")
               if name.strip() and name.strip() != "cotejo.recorder"]
    if plugins:
        environment["PYTEST_PLUGINS"] = ",".join(plugins)
    else:
        environment.pop("PYTEST_PLUGINS", None)
    paths = [str(SOURCE_DIR)] + [path for path in environment.get("PYTHONPATH", "").split(os.pathsep) if path]
    environment["PYTHONPATH"] = os.pathsep.join(dict.fromkeys(paths))
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    environment.update(extra or {})
    return environment


def describe_environment(python: str) -> dict[str, Any]:
    """Describe the environment of an interpreter, as the recorder does inside pytest."""
    with tempfile.TemporaryDirectory(prefix="cotejo-env-") as scratch:
        completed = subprocess.run(
            [python, "-m", "cotejo.snapshot"], cwd=scratch, env=verifier_environment(),
            capture_output=True, text=True, timeout=120,
        )
    if completed.returncode != 0:
        raise RuntimeError(f"cannot describe the environment of {python}: {completed.stderr.strip()[-500:]}")
    return json.loads(completed.stdout)


def run_check(store: Store, files: Mapping[str, str], *, python: str, environment: str, budget: float,
              purpose: str, checkpoint: str | None, args: list[str] | None = None) -> Run:
    """Run pytest on a tree in an isolated copy and record the run under the verifier's actor."""
    args = list(args or [])
    fingerprints = snapshot.fingerprints(files, environment)
    with tempfile.TemporaryDirectory(prefix="cotejo-check-") as scratch:
        root = Path(scratch) / "tree"
        root.mkdir()
        missing = materialize(store, files, root)
        stream = Path(scratch) / "run.jsonl"
        command = [python, "-m", "pytest", "-p", "cotejo.recorder", "--continue-on-collection-errors",
                   "-q", "--rootdir", str(root), *args]
        process_environment = verifier_environment({
            "COTEJO_RECORD_TO": str(stream), "COTEJO_WORKSPACE": str(root),
        })
        started = time.monotonic()
        process = subprocess.Popen(
            command, cwd=root, env=process_environment, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True,
        )
        timed_out = False
        try:
            output, _ = process.communicate(timeout=budget)
        except subprocess.TimeoutExpired:
            timed_out = True
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            output, _ = process.communicate()
        duration = round(time.monotonic() - started, 3)
        records = []
        if stream.exists():
            records = [json.loads(line) for line in stream.read_text(encoding="utf-8").splitlines() if line.strip()]
    parsed = _parse_records(records)
    text = output.decode("utf-8", "replace")[-OUTPUT_TAIL:]
    finished = parsed["end"] is not None
    cause = "budget-exhausted" if timed_out else (None if finished else "run-failed")
    recorded_environment = parsed["header"].get("environment")
    observed = snapshot.environment_fingerprint(recorded_environment) if recorded_environment else None
    entry = store.append("run", "verifier", {
        "purpose": purpose,
        "checkpoint": checkpoint,
        "selection": "default" if not args else "selective",
        "args": args,
        "fingerprints": fingerprints,
        "cause": cause,
        "duration": duration,
        "budget": budget,
        "observed_env": observed,
    })
    header = {
        "started": parsed["header"].get("started"),
        "actor": "verifier",
        "purpose": purpose,
        "files": dict(files),
        "fingerprints": fingerprints,
        "environment": recorded_environment,
        "missing_files": missing,
        "output": text,
    }
    run_id = str(entry["order"])
    store.append_run_record(run_id, {"header": header})
    for record in records:
        if "header" not in record:
            store.append_run_record(run_id, record)
    return Run(
        order=entry["order"], actor="verifier", purpose=purpose,
        selection="default" if not args else "selective", args=args,
        fingerprints=fingerprints, files=dict(files), collected=parsed["collected"],
        outcomes=parsed["outcomes"], failures=parsed["failures"],
        collection_errors=parsed["collection_errors"], finished=finished, cause=cause,
        checkpoint=checkpoint, started=header["started"], output=text, duration=duration,
        extra={"observed_env": observed},
    )
