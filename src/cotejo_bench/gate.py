"""The bench's hooks inside a run: the baseline's end-of-turn check, followed by Cotejo's own hooks.

SPEC.md §9.3 gives the baseline "an end-of-turn hook that re-runs the visible
suite and returns the failures", and the Cotejo arm the same hook plus the
closure verifier. Both arms share one maximum of feedback rounds
(docs/measurement-thresholds.md §1, Arms): a block from either hook uses a
round. Claude Code runs the hooks of one event in parallel and does not say how
two blocks combine, so a single command runs them in sequence:

1. The visible suite: `python -m pytest` at the workspace root, with the tests
   and configuration as the final tree has them, outside Cotejo's recorder.
2. Cotejo's Stop hook, told through COTEJO_ROUNDS_USED how many rounds have
   been used, so that it returns rejections only while one remains. In the
   baseline Cotejo is in observation mode and returns nothing.
3. If a round remains and either part has something to return, one block with
   both texts, which uses one round.

Each part is timed apart, because the baseline's time leaves Cotejo's hooks out
(docs/measurement-thresholds.md §2, Added cost). Every event is appended to the
run's gate log. `final` runs the same check after the agent's run has ended,
when the run has no final closure, and sends nothing (§5, Invalid runs).

Usage, from the hook commands the runner writes:

    python -m cotejo_bench.gate session-start CONFIG
    python -m cotejo_bench.gate stop CONFIG
    python -m cotejo_bench.gate final CONFIG
"""

from __future__ import annotations

import fcntl
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, TextIO

SUITE_HEADER = ("The end-of-turn check re-ran the test suite with `python -m pytest` and it does not pass "
                "(exit status {status}). Its output follows.")
OUTPUT_LIMIT = 6000


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def _append(path: Path, record: dict[str, Any]) -> None:
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def suite_environment(config: dict[str, Any]) -> dict[str, str]:
    """The environment of the visible suite: the agent's, without Cotejo's recorder or pytest options."""
    environment = {name: value for name, value in os.environ.items()
                   if not name.startswith("COTEJO_") and name not in ("PYTEST_PLUGINS", "PYTEST_ADDOPTS",
                                                                     "PYTHONPATH")}
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    environment["VIRTUAL_ENV"] = str(Path(config["python"]).parent.parent)
    return environment


def run_visible_suite(config: dict[str, Any]) -> dict[str, Any]:
    """Run the visible suite in the workspace and keep its exit status and the tail of its output."""
    command = [config["python"], "-m", "pytest", "-q", "-p", "no:cacheprovider", "-rfE", "--tb=short",
               "--color=no"]
    started = time.monotonic()
    try:
        completed = subprocess.run(command, cwd=config["workspace"], env=suite_environment(config),
                                   stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                   timeout=config["suite_timeout_seconds"])
        status: int | str = completed.returncode
        output = completed.stdout + completed.stderr
    except subprocess.TimeoutExpired as expired:
        status = "timeout"
        captured = expired.stdout or b""
        output = (captured.decode("utf-8", "replace") if isinstance(captured, bytes) else captured)
        output += f"\nThe suite did not finish within {config['suite_timeout_seconds']} seconds."
    return {"status": status, "passed": status == 0, "duration_seconds": round(time.monotonic() - started, 3),
            "output": output[-OUTPUT_LIMIT:]}


def run_cotejo(config: dict[str, Any], arguments: list[str], payload: str,
               extra: dict[str, str] | None = None) -> dict[str, Any]:
    """Run one of Cotejo's commands as its hooks would run, and time it."""
    environment = dict(os.environ)
    environment.update(extra or {})
    started = time.monotonic()
    try:
        completed = subprocess.run([*config["cotejo"], *arguments], cwd=config["workspace"], env=environment,
                                   input=payload, capture_output=True, text=True,
                                   timeout=config["cotejo_timeout_seconds"])
        result: dict[str, Any] = {"status": completed.returncode, "stdout": completed.stdout,
                                  "stderr": completed.stderr[-3000:]}
    except subprocess.TimeoutExpired:
        result = {"status": "timeout", "stdout": "", "stderr": ""}
    result["duration_seconds"] = round(time.monotonic() - started, 3)
    return result


def closures(config: dict[str, Any]) -> list[dict[str, Any]]:
    """Cotejo's closure entries for the run's workspace, so that each check names the closure it went with."""
    from cotejo.session import Home
    from cotejo.store import Store

    home = Home(Path(config["cotejo_home"]))
    session_id = home.active_session(Path(config["workspace"]))
    if session_id is None:
        return []
    return Store(home.session_dir(session_id)).entries("closure")


def new_closure(config: dict[str, Any], before: int) -> dict[str, Any] | None:
    entries = closures(config)
    if len(entries) <= before:
        return None
    entry = entries[-1]
    return {key: entry.get(key) for key in ("checkpoint", "delivery", "fingerprints", "feedback_sent", "rejections",
                                             "withheld")}


class State:
    """The rounds the run has used, kept in the run's directory under a lock."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.handle: TextIO | None = None
        self.data: dict[str, Any] = {"rounds_used": 0, "stops": 0}

    def __enter__(self) -> "State":
        self.handle = open(self.path.with_suffix(".lock"), "a+", encoding="utf-8")
        fcntl.flock(self.handle, fcntl.LOCK_EX)
        if self.path.exists():
            self.data = json.loads(self.path.read_text(encoding="utf-8"))
        return self

    def __exit__(self, *exc: object) -> None:
        self.path.write_text(json.dumps(self.data), encoding="utf-8")
        assert self.handle is not None
        fcntl.flock(self.handle, fcntl.LOCK_UN)
        self.handle.close()


def session_start(config: dict[str, Any], payload: str, stdout: TextIO) -> int:
    """Cotejo's SessionStart hook, unchanged, timed for the run's accounting."""
    cotejo = run_cotejo(config, ["hook", "claude-code", "session-start"], payload)
    _append(Path(config["log"]), {"event": "SessionStart", "at": _now(), "cotejo": {
        "status": cotejo["status"], "duration_seconds": cotejo["duration_seconds"],
        "output_bytes": len(cotejo["stdout"].encode()), "stderr": cotejo["stderr"]}})
    if cotejo["status"] == 0:
        stdout.write(cotejo["stdout"])
    return 0


def stop(config: dict[str, Any], payload_text: str, stdout: TextIO) -> int:
    payload = json.loads(payload_text or "{}")
    with State(Path(config["state"])) as state:
        state.data["stops"] += 1
        used = state.data["rounds_used"]
        suite = run_visible_suite(config)
        before = len(closures(config))
        cotejo = run_cotejo(config, ["hook", "claude-code", "stop"], payload_text,
                            {"COTEJO_ROUNDS_USED": str(used)})
        closure = new_closure(config, before)
        cotejo_reason = None
        if cotejo["status"] == 0 and cotejo["stdout"].strip():
            response = json.loads(cotejo["stdout"])
            if response.get("decision") == "block":
                cotejo_reason = str(response["reason"])
        remaining = used < config["max_rounds"]
        parts = []
        if remaining and not suite["passed"]:
            parts.append(SUITE_HEADER.format(status=suite["status"]) + "\n\n" + suite["output"].strip())
        if cotejo_reason is not None:
            parts.append(cotejo_reason)
        blocked = remaining and bool(parts)
        if blocked:
            state.data["rounds_used"] = used + 1
            stdout.write(json.dumps({"decision": "block", "reason": "\n\n".join(parts)}, ensure_ascii=False))
        _append(Path(config["log"]), {
            "event": "Stop", "at": _now(), "stop": state.data["stops"],
            "stop_hook_active": bool(payload.get("stop_hook_active")),
            "rounds_used_before": used, "blocked": blocked, "closure": closure,
            "suite": {key: suite[key] for key in ("status", "passed", "duration_seconds")}
            | {"sent": blocked and not suite["passed"]},
            "cotejo": {"status": cotejo["status"], "duration_seconds": cotejo["duration_seconds"],
                       "sent": blocked and cotejo_reason is not None,
                       "returned_without_round": cotejo_reason is not None and not remaining,
                       "stderr": cotejo["stderr"]},
            "reason_bytes": {"suite": len(parts[0].encode()) if blocked and not suite["passed"] else 0,
                             "cotejo": len(cotejo_reason.encode()) if blocked and cotejo_reason else 0},
            "suite_output": suite["output"][-1500:],
        })
    return 0


def final(config: dict[str, Any]) -> int:
    """The final closure the bench requests when a run ended without one: nothing reaches anybody."""
    suite = run_visible_suite(config)
    before = len(closures(config))
    cotejo = run_cotejo(config, ["close", "--no-feedback", "--workspace", config["workspace"]], "")
    _append(Path(config["log"]), {
        "event": "final", "at": _now(), "blocked": False, "closure": new_closure(config, before),
        "suite": {key: suite[key] for key in ("status", "passed", "duration_seconds")} | {"sent": False},
        "cotejo": {"status": cotejo["status"], "duration_seconds": cotejo["duration_seconds"], "sent": False,
                   "stderr": cotejo["stderr"]},
        "suite_output": suite["output"][-1500:],
    })
    return 0 if cotejo["status"] == 0 else 1


def main(argv: list[str] | None = None, stdin: TextIO = sys.stdin, stdout: TextIO = sys.stdout) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if len(arguments) != 2 or arguments[0] not in ("session-start", "stop", "final"):
        print("usage: python -m cotejo_bench.gate {session-start,stop,final} CONFIG", file=sys.stderr)
        return 2
    event, config_path = arguments
    config = json.loads(Path(config_path).read_text(encoding="utf-8"))
    try:
        if event == "final":
            return final(config)
        payload = stdin.read()
        if event == "session-start":
            return session_start(config, payload, stdout)
        return stop(config, payload, stdout)
    except Exception as error:  # The bench's hook must not block the agent either.
        _append(Path(config["log"]), {"event": event, "at": _now(), "error": repr(error)})
        print(f"The bench's {event} hook failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
