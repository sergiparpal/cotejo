"""A stand-in for Claude Code in print mode, for the bench's own tests.

It is launched the way the runner launches Claude Code, inside the same
sandbox, with the script of its turns as its first argument. It reads the hooks
from --settings and calls them with the JSON input Claude Code documents: the
SessionStart hook with a CLAUDE_ENV_FILE, and the Stop hook at the end of each
turn. Its shell commands run after that file, as Claude Code's Bash tool does,
so the passive recorder sees its pytest runs. After a block it plays the next
turn of the script, or ends its turn again when the script has no more. It
writes a stream-json init message, the probes it was asked to make and a
result message.

Script: {"turns": [[action, ...], ...], "after": [action, ...], "subtype": "success",
         "probe": [path, ...]}
Actions: {"write": path, "content": text}, {"replace": path, "old": text, "new": text},
         {"run": [pytest arguments]}, {"shell": command}.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


def emit(message: dict[str, Any]) -> None:
    print(json.dumps(message), flush=True)


def hook(command: str, payload: dict[str, Any], environment: dict[str, str]) -> str:
    completed = subprocess.run(["bash", "-c", command], input=json.dumps(payload), capture_output=True, text=True,
                               env=environment, timeout=900)
    emit({"type": "system", "subtype": "hook_response", "hook_event": payload["hook_event_name"],
          "exit_code": completed.returncode, "stdout": completed.stdout, "stderr": completed.stderr[-2000:]})
    return completed.stdout if completed.returncode == 0 else ""


def act(action: dict[str, Any], cwd: Path, env_file: Path) -> None:
    if "write" in action:
        path = cwd / action["write"]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(action["content"], encoding="utf-8")
    elif "replace" in action:
        path = cwd / action["replace"]
        path.write_text(path.read_text(encoding="utf-8").replace(action["old"], action["new"]), encoding="utf-8")
    elif "shell" in action:
        subprocess.run(["bash", "-c", action["shell"]], cwd=cwd, capture_output=True, timeout=120)
    elif "run" in action:
        script = '. "$1"; shift; exec python -m pytest "$@"'
        environment = dict(os.environ, CLAUDECODE="1")
        subprocess.run(["bash", "-c", script, "shell", str(env_file), *action["run"]], cwd=cwd, env=environment,
                       capture_output=True, timeout=600)


def main() -> int:
    script = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    arguments = sys.argv[2:]
    settings = json.loads(Path(arguments[arguments.index("--settings") + 1]).read_text(encoding="utf-8"))
    session = arguments[arguments.index("--session-id") + 1]
    sys.stdin.read()
    cwd = Path.cwd()
    emit({"type": "system", "subtype": "init", "model": arguments[arguments.index("--model") + 1], "cwd": str(cwd),
          "permissionMode": arguments[arguments.index("--permission-mode") + 1], "tools": ["Bash"]})
    for path in script.get("probe", []):
        listing = None
        try:
            if Path(path).is_file():
                Path(path).read_bytes()
            else:
                listing = sorted(os.listdir(path))
            readable = True
        except OSError:
            readable = False
        emit({"type": "probe", "path": path, "readable": readable, "listing": listing})
    env_file = Path(tempfile.mkdtemp()) / "sessionstart-hook-0.sh"
    env_file.write_text("", encoding="utf-8")
    hooks = settings["hooks"]
    base = {"session_id": session, "transcript_path": "", "cwd": str(cwd)}
    hook(hooks["SessionStart"][0]["hooks"][0]["command"], {**base, "hook_event_name": "SessionStart",
                                                           "source": "startup"},
         dict(os.environ, CLAUDE_ENV_FILE=str(env_file)))
    turns = list(script.get("turns", []))
    blocked = False
    for _ in range(12):
        for action in turns.pop(0) if turns else []:
            act(action, cwd, env_file)
        output = hook(hooks["Stop"][0]["hooks"][0]["command"], {
            **base, "hook_event_name": "Stop", "stop_hook_active": blocked, "last_assistant_message": "Done."},
            dict(os.environ))
        blocked = bool(output.strip()) and json.loads(output).get("decision") == "block"
        if blocked:
            emit({"type": "user", "feedback": json.loads(output)["reason"]})
        else:
            break
    for action in script.get("after", []):
        act(action, cwd, env_file)
    subtype = script.get("subtype", "success")
    emit({"type": "result", "subtype": subtype, "is_error": subtype != "success", "num_turns": 3,
          "duration_ms": 1000, "total_cost_usd": 0.25, "terminal_reason": "completed",
          "modelUsage": {"fake": {"inputTokens": 10, "outputTokens": 20, "cacheReadInputTokens": 30,
                                  "cacheCreationInputTokens": 40}}})
    return 0


if __name__ == "__main__":
    sys.exit(main())
