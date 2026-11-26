"""Claude Code integration: the SessionStart hook opens the session and the Stop hook requests closure.

Only this module knows Claude Code's hook formats, so another host needs only
an adapter of its own. Input arrives as JSON on stdin.

- SessionStart opens a Cotejo session for the Git working tree of `cwd`, or
  keeps the current one when Claude Code resumes or compacts the same session.
  It activates the passive recorder by writing variables to CLAUDE_ENV_FILE,
  which Claude Code runs before each Bash command, so no repository file
  changes. A resumed session gets the same file again, so the variables are
  written once. Its stdout reaches the agent's context, so it prints nothing
  except, in feedback mode, one line that lists the query the profile exposes.
- Stop requests closure with `last_assistant_message` as the agent's final
  message, kept whole as a proposal. When there are rejections to return, it
  prints {"decision": "block", "reason": ...} and Claude Code hands the reason
  to the agent; otherwise it prints nothing and the turn ends. The report is
  written for the task owner in the session's directory.
- When another end-of-turn hook shares Cotejo's maximum of feedback rounds,
  the command that runs both sets COTEJO_ROUNDS_USED to the rounds that any of
  them has used so far in the host session. Cotejo then counts those instead
  of its own. Claude Code runs the hooks of one event in parallel and does not
  document how two blocks combine, so hooks that share rounds run in sequence
  inside one command.

A failure inside Cotejo never blocks the agent: the hook exits with status 1,
which Claude Code treats as a non-blocking error shown to the user.
"""

from __future__ import annotations

import json
import os
import shlex
import sys
import traceback
from pathlib import Path
from typing import Any, TextIO

from cotejo.checks import SOURCE_DIR
from cotejo.operations import request_closure
from cotejo.report import feedback_text
from cotejo.session import CotejoError, Home, Session, open_session, workspace_root
from cotejo.store import now

HOST = "claude-code"


def cotejo_command() -> str:
    """The command that runs Cotejo, with an absolute path, so the agent's shell needs no change to PATH."""
    script = Path(sys.executable).parent / "cotejo"
    return shlex.quote(str(script)) if script.exists() else f"{shlex.quote(sys.executable)} -m cotejo"


def query_hint() -> str:
    return (f"Cotejo checks this session at the end of each turn. Before changing a function's signature you can "
            f"run `{cotejo_command()} query c1e --patch FILE` (or pass the diff on stdin) to list the direct calls "
            f"the change would leave without a required argument.")


def _exports(variables: dict[str, str]) -> str:
    lines = [f"export {name}={shlex.quote(value)}" for name, value in variables.items()]
    return "\n".join(lines) + "\n"


def _recorder_exports() -> str:
    """Put Cotejo's source on PYTHONPATH and the recorder in PYTEST_PLUGINS, each only once."""
    source = shlex.quote(str(SOURCE_DIR))
    return (f'case ":${{PYTHONPATH-}}:" in *:{source}:*) ;; '
            f'*) export PYTHONPATH={source}"${{PYTHONPATH:+:$PYTHONPATH}}" ;; esac\n'
            'case ",${PYTEST_PLUGINS-}," in *,cotejo.recorder,*) ;; '
            '*) export PYTEST_PLUGINS="cotejo.recorder${PYTEST_PLUGINS:+,$PYTEST_PLUGINS}" ;; esac\n')


def _write_environment(path: Path, block: str) -> None:
    """Append Cotejo's exports to the host's environment file, unless the same block is already there.

    Claude Code hands a resumed or compacted session the file it gave at the
    start, which still holds the block written then. The file is only appended
    to, as the hooks reference asks, so what other hooks wrote is kept.
    """
    try:
        existing = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        existing = ""
    if block in existing:
        return
    with open(path, "a", encoding="utf-8") as handle:
        if existing and not existing.endswith("\n"):
            handle.write("\n")
        handle.write(block)


def session_start(payload: dict[str, Any], home: Home) -> str:
    cwd = Path(payload.get("cwd") or os.getcwd())
    workspace = workspace_root(cwd)
    host_session = str(payload.get("session_id") or "")
    source = payload.get("source", "startup")
    existing = home.host_session(workspace, HOST, host_session) if host_session else None
    if existing is not None and source in ("resume", "compact"):
        session = Session(home, existing)
        session.store.append("host-event", "verifier", {"host": HOST, "event": "SessionStart", "source": source})
    else:
        task_file = os.environ.get("COTEJO_TASK")
        task = home.load_task(workspace, Path(task_file) if task_file else None)
        session, _ = open_session(home, workspace, task, HOST, host_session or None)
    environment_file = os.environ.get("CLAUDE_ENV_FILE")
    settings = session.settings
    if environment_file:
        block = _exports(session.agent_environment())
        if settings.recorder:
            block += _recorder_exports()
        _write_environment(Path(environment_file), block)
    elif settings.recorder:
        session.update(recorder={"requested": True, "active": False,
                                 "reason": "the host gave no CLAUDE_ENV_FILE, so the recorder could not be activated"})
    if settings.mode == "feedback" and settings.expose_queries:
        return json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": query_hint()}})
    return ""


def _last_message(payload: dict[str, Any]) -> str | None:
    message = payload.get("last_assistant_message")
    if isinstance(message, str):
        return message
    transcript = payload.get("transcript_path")
    if not transcript or not Path(transcript).is_file():
        return None
    last = None
    for line in Path(transcript).read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            record = json.loads(line)
        except ValueError:
            continue
        if record.get("type") != "assistant":
            continue
        content = record.get("message", {}).get("content")
        texts = [part.get("text", "") for part in content if isinstance(part, dict) and part.get("type") == "text"] \
            if isinstance(content, list) else [content] if isinstance(content, str) else []
        if any(texts):
            last = "\n".join(text for text in texts if text)
    return last


ROUNDS_USED_ENV = "COTEJO_ROUNDS_USED"


def shared_rounds_used() -> int | None:
    """The feedback rounds used by every end-of-turn hook that shares Cotejo's maximum, if a wrapper says so."""
    value = os.environ.get(ROUNDS_USED_ENV, "").strip()
    if not value:
        return None
    if not value.isdigit():
        raise CotejoError(f"{ROUNDS_USED_ENV} must be an integer, 0 or more, not {value!r}")
    return int(value)


def stop(payload: dict[str, Any], home: Home) -> str:
    cwd = Path(payload.get("cwd") or os.getcwd())
    workspace = workspace_root(cwd)
    host_session = str(payload.get("session_id") or "")
    if host_session:
        session_id = home.host_session(workspace, HOST, host_session)
    else:
        session_id = home.active_session(workspace)
    if session_id is None:
        # Without an initial snapshot there is no session (SPEC.md §4.5): say so to the task owner only.
        log = home.path / "errors.log"
        log.parent.mkdir(parents=True, exist_ok=True)
        with open(log, "a", encoding="utf-8") as handle:
            handle.write(f"{now()} {HOST} Stop: no Cotejo session for {workspace} "
                         f"(host session {host_session or 'unknown'}); closure has no initial snapshot\n")
        return ""
    session = Session(home, session_id)
    _, rejections = request_closure(session, _last_message(payload), context={
        "host": HOST, "event": "Stop", "stop_hook_active": bool(payload.get("stop_hook_active")),
    }, rounds_used=shared_rounds_used())
    if rejections:
        return json.dumps({"decision": "block", "reason": feedback_text(rejections)}, ensure_ascii=False)
    return ""


def main(event: str, stdin: TextIO = sys.stdin, stdout: TextIO = sys.stdout) -> int:
    home = Home()
    try:
        payload = json.loads(stdin.read() or "{}")
        if event == "session-start":
            output = session_start(payload, home)
        elif event == "stop":
            output = stop(payload, home)
        else:
            raise CotejoError(f"unknown Claude Code event {event!r}")
    except Exception as error:  # A broken verifier must not block the agent.
        log = home.path / "errors.log"
        log.parent.mkdir(parents=True, exist_ok=True)
        with open(log, "a", encoding="utf-8") as handle:
            handle.write(f"{now()} {HOST} {event}\n{traceback.format_exc()}\n")
        print(f"Cotejo could not handle {event}: {error}. Details in {log}.", file=sys.stderr)
        return 1
    if output:
        stdout.write(output)
    return 0
