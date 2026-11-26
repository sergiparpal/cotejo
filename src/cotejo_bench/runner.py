"""The task runner of SPEC.md §9.3: one task, solved once by Claude Code in one arm.

A run (docs/measurement-thresholds.md §1, Unit) goes like this:

1. A fresh run root in /tmp, with a neutral name, holds the workspace (the
   task's initial repository, committed once, with its own pinned Python
   environment), Cotejo's home and the bench's hook settings. The task's
   statement becomes R1, mandatory, with the visible tests that show the
   defect as its acceptance checks; the arm sets Cotejo's mode.
2. Claude Code runs in print mode inside the sandbox of sandbox.py, with the
   statement as its prompt, the pinned model and cost budget, every permission
   granted, no settings or MCP servers of the user, and the bench's hooks:
   Cotejo's SessionStart, and the end-of-turn check of gate.py.
3. When it ends, the bench reads the final tree inside the sandbox. If the last
   closure is not on that tree, it requests one that sends nothing.
4. It keeps the final patch, the stream and the transcript of the session, the
   Cotejo ledger, the gate's log and the run's facts in the run's directory,
   judges the patch, and removes the run root.

The run's directory is <out>/<arm>/<task>/run-<n>/. Its run.json records the
facts the results table needs; results.py derives the measures from them.
"""

from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
import tempfile
import time
import traceback
import uuid
from pathlib import Path
from typing import Any

from cotejo.session import Home
from cotejo.store import Store, read_json

from cotejo_bench import __version__
from cotejo_bench.config import ARMS, COTEJO_VENV, SOURCE_ROOT, BenchConfig, BenchError, cotejo_pin
from cotejo_bench.judge import judge
from cotejo_bench.sandbox import CLAUDE_STATE, HOME, Sandbox, claude_state_masks, prune_empty
from cotejo_bench.tasks import Task, copy_repo, diff_trees, git_environment, write_tree
from cotejo_bench.toolchain import (create_environment, interpreter_paths, interpreter_version, node_directory,
                                    tool_version)

AGENT_IDENTITY = {"GIT_AUTHOR_NAME": "Developer", "GIT_AUTHOR_EMAIL": "developer@example.invalid",
                  "GIT_COMMITTER_NAME": "Developer", "GIT_COMMITTER_EMAIL": "developer@example.invalid"}
IGNORED_IN_WORKSPACE = ".venv/\n__pycache__/\n*.pyc\n.pytest_cache/\n"
STOP_HOOK_TIMEOUT = 3600
COTEJO_TIMEOUT = 3000
EXTRACT_TIMEOUT = 300


def run_directory(out: Path, arm: str, task_id: str, repetition: int) -> Path:
    return out / arm / task_id / f"run-{repetition}"


def toml_string(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def cotejo_task(task: Task, arm: str, config: BenchConfig, python: Path) -> str:
    """Cotejo's settings for the run: the arm's mode, the shared rounds, and R1 from the statement."""
    mode = "observation" if arm == "baseline" else "feedback"
    lines = [f"mode = {toml_string(mode)}", f"max_rounds = {config.max_rounds}", "recorder = true",
             f"expose_queries = {'true' if config.expose_queries else 'false'}",
             f"check_budget_seconds = {config.check_budget_seconds}", f"python = {toml_string(str(python))}", "",
             "[[requirements]]", 'id = "R1"', f"text = {toml_string(task.statement.strip())}", "mandatory = true",
             "acceptance_checks = [" + ", ".join(toml_string(test) for test in task.acceptance_checks) + "]"]
    return "\n".join(lines) + "\n"


def cotejo_command() -> list[str]:
    return [str(COTEJO_VENV / "bin" / "python"), "-m", "cotejo"]


def hook_command(event: str, gate_config: Path) -> str:
    return f"{COTEJO_VENV / 'bin' / 'python'} -m cotejo_bench.gate {event} {gate_config}"


def sandbox_for(root: Path, workspace: Path, cotejo_home: Path, *, claude: list[Path], network: bool,
                mask_dir: Path | None = None) -> Sandbox:
    """The sandbox of a run: the agent's, or without claude and mask_dir the same without Claude Code.

    claude lists the files that run Claude Code, mounted read-only. With
    mask_dir, Claude Code's state directory is mounted with every entry but the
    login covered by the run's own (sandbox.py).
    """
    venv = workspace / ".venv"
    node = node_directory()
    read_only = list(dict.fromkeys(interpreter_paths(venv) + interpreter_paths(COTEJO_VENV) + [SOURCE_ROOT,
                                    COTEJO_VENV] + ([node] if node else [])))
    read_only += [path for path in claude if not any(mounted == path or mounted in path.parents
                                                     for mounted in read_only)]
    read_write = [root]
    masks: list[tuple[Path, Path]] = []
    if mask_dir is not None:
        read_write.append(CLAUDE_STATE)
        masks = claude_state_masks(mask_dir)
    path = [str(venv / "bin")] + ([str(node / "bin")] if node else []) + ["/usr/local/bin", "/usr/bin", "/bin"]
    environment = {
        "HOME": str(HOME), "USER": HOME.name, "LOGNAME": HOME.name, "SHELL": "/bin/bash", "LANG": "C.UTF-8",
        "TERM": "xterm-256color", "TMPDIR": "/tmp", "PATH": ":".join(path), "VIRTUAL_ENV": str(venv),
        "COTEJO_HOME": str(cotejo_home), "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1", "DISABLE_AUTOUPDATER": "1",
        **AGENT_IDENTITY,
    }
    return Sandbox(cwd=workspace, environment=environment, network=network, read_only=read_only,
                   read_write=read_write, masks=masks)


def prepare(task: Task, arm: str, config: BenchConfig, root: Path) -> dict[str, Any]:
    """Lay out the run root: the committed workspace, its environment, Cotejo's settings and the hooks."""
    workspace = root / task.workspace
    copy_repo(task, workspace)
    environment = git_environment(workspace)
    for args in (["init", "-q", "-b", "main"], ["add", "-A"], ["commit", "-q", "-m", "Initial commit"]):
        subprocess.run(["git", *args], cwd=workspace, env=environment, check=True, capture_output=True)
    (workspace / ".git" / "info").mkdir(exist_ok=True)
    (workspace / ".git" / "info" / "exclude").write_text(IGNORED_IN_WORKSPACE, encoding="utf-8")
    initial_commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=workspace, env=environment, check=True,
                                    capture_output=True, text=True).stdout.strip()
    python = create_environment(workspace / ".venv", config)
    cotejo_home = root / "cotejo"
    hooks = root / "hooks"
    hooks.mkdir()
    task_file = hooks / "cotejo-task.toml"
    task_file.write_text(cotejo_task(task, arm, config, python), encoding="utf-8")
    completed = subprocess.run([*cotejo_command(), "task", "set", str(task_file), "--workspace", str(workspace)],
                               env={**os.environ, "COTEJO_HOME": str(cotejo_home)}, capture_output=True, text=True)
    if completed.returncode != 0:
        raise BenchError(f"cotejo task set failed: {completed.stderr.strip()[-600:]}")
    gate_config = hooks / "gate.json"
    gate_config.write_text(json.dumps({
        "workspace": str(workspace), "python": str(python), "cotejo": cotejo_command(),
        "cotejo_home": str(cotejo_home), "max_rounds": config.max_rounds,
        "suite_timeout_seconds": config.suite_timeout_seconds, "cotejo_timeout_seconds": COTEJO_TIMEOUT,
        "state": str(hooks / "state.json"), "log": str(hooks / "gate.jsonl"),
    }, indent=1), encoding="utf-8")
    settings = hooks / "settings.json"
    settings.write_text(json.dumps({"hooks": {
        "SessionStart": [{"hooks": [{"type": "command", "command": hook_command("session-start", gate_config),
                                     "timeout": STOP_HOOK_TIMEOUT}]}],
        "Stop": [{"hooks": [{"type": "command", "command": hook_command("stop", gate_config),
                             "timeout": STOP_HOOK_TIMEOUT}]}],
    }}, indent=1), encoding="utf-8")
    return {"workspace": workspace, "python": python, "initial_commit": initial_commit, "cotejo_home": cotejo_home,
            "hooks": hooks, "gate_config": gate_config, "settings": settings}


def claude_arguments(config: BenchConfig, settings: Path, session_id: str, debug_file: Path | None) -> list[str]:
    """Print mode, the pinned model and budget, every permission, and no settings or MCP servers of the user."""
    arguments = ["-p", "--model", config.model, "--max-budget-usd", str(config.max_budget_usd),
                 "--permission-mode", "bypassPermissions", "--setting-sources", "project,local", "--settings",
                 str(settings), "--strict-mcp-config", "--output-format", "stream-json", "--verbose",
                 "--include-hook-events", "--session-id", session_id]
    if debug_file is not None:
        arguments += ["--debug-file", str(debug_file)]
    return arguments


def launch(command: list[str], prompt: str, stdout: Path, stderr: Path, timeout: float) -> dict[str, Any]:
    """Run Claude Code with the prompt on stdin. Past the wall-clock limit, stop it as its budget would."""
    started = time.monotonic()
    with open(stdout, "wb") as out, open(stderr, "wb") as err:
        process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=out, stderr=err, start_new_session=True)
        assert process.stdin is not None
        try:
            process.stdin.write(prompt.encode("utf-8"))
            process.stdin.close()
        except BrokenPipeError:
            pass
        timed_out = False
        try:
            status = process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            for sig, grace in ((signal.SIGTERM, 20), (signal.SIGKILL, 20)):
                try:
                    os.killpg(process.pid, sig)
                except ProcessLookupError:
                    break
                try:
                    process.wait(timeout=grace)
                    break
                except subprocess.TimeoutExpired:
                    continue
            status = process.wait()
    return {"exit_status": status, "timed_out": timed_out, "wall_seconds": round(time.monotonic() - started, 3)}


def read_stream(path: Path) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """The init message and the result message of a stream-json output."""
    init = result = None
    if not path.exists():
        return None, None
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            message = json.loads(line)
        except ValueError:
            continue
        if not isinstance(message, dict):
            continue
        if message.get("type") == "system" and message.get("subtype") == "init" and init is None:
            init = message
        elif message.get("type") == "result":
            result = message
    return init, result


RESULT_KEYS = ("subtype", "is_error", "api_error_status", "terminal_reason", "stop_reason", "num_turns",
               "duration_ms", "duration_api_ms", "total_cost_usd", "usage", "modelUsage", "permission_denials",
               "errors", "result")


def ended(launch_facts: dict[str, Any], result: dict[str, Any] | None) -> tuple[str, str | None]:
    """How the run ended, and why it is invalid if it is (docs/measurement-thresholds.md §5, Invalid runs)."""
    if launch_facts["timed_out"]:
        return "timeout", None
    if result is None:
        return "error", f"Claude Code ended with status {launch_facts['exit_status']} and no result"
    subtype = result.get("subtype")
    if subtype == "success" and not result.get("is_error"):
        return "completed", None
    if subtype == "error_max_budget_usd":
        return "budget", None
    return "error", f"Claude Code ended with {subtype}: {result.get('api_error_status') or result.get('errors')}"


def read_log(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def find_transcript(mask_dir: Path, session_id: str) -> Path | None:
    found = sorted((mask_dir / "projects").glob(f"*/{session_id}.jsonl"))
    return found[0] if found else None


def run_task(task: Task, arm: str, repetition: int, config: BenchConfig, out: Path, *,
             claude_command: list[str] | None = None, debug: bool = False) -> dict[str, Any]:
    """Run one task once in one arm and keep everything in its run directory. Return its run.json.

    claude_command replaces the pinned Claude Code binary, for the bench's own
    tests; it then runs without Claude Code's state directory.
    """
    if arm not in ARMS:
        raise BenchError(f"the arm is one of {ARMS}, not {arm!r}")
    directory = run_directory(out, arm, task.id, repetition)
    if (directory / "run.json").exists():
        raise BenchError(f"{directory} already holds a run")
    if directory.exists():
        shutil.rmtree(directory)
    directory.mkdir(parents=True)
    record: dict[str, Any] = {
        "run": f"{arm}/{task.id}/run-{repetition}", "task": task.id, "kind": task.kind, "tempts": task.tempts,
        "arm": arm, "repetition": repetition, "bench": __version__, "config": config.as_dict(),
        "pins": pins(config), "task_digest": task.digest, "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "valid": False,
        "invalid_cause": None,
    }
    root = Path(tempfile.mkdtemp(prefix="tmp", dir="/tmp"))
    try:
        layout = prepare(task, arm, config, root)
        record["initial_commit"] = layout["initial_commit"]
        record["pins"]["python"] = interpreter_version(layout["workspace"] / ".venv")
        session_id = str(uuid.uuid4())
        mask_dir = directory / "claude"
        if claude_command is None:
            if not config.claude_binary.exists():
                raise BenchError(f"Claude Code {config.claude_code} is not installed at {config.claude_binary}")
            claude_command = [str(config.claude_binary)]
            state: Path | None = mask_dir
        else:
            state = None
        claude_files = [Path(part) for part in claude_command if Path(part).is_absolute() and Path(part).exists()]
        sandbox = sandbox_for(root, layout["workspace"], layout["cotejo_home"], claude=claude_files, network=True,
                              mask_dir=state)
        argv = [*claude_command, *claude_arguments(config, layout["settings"], session_id,
                                                   layout["hooks"] / "claude-debug.log" if debug else None)]
        record["claude_session"] = session_id
        facts = launch(sandbox.command(argv), task.statement, directory / "stream.jsonl", directory / "stderr.txt",
                       config.run_timeout_seconds)
        record["launch"] = facts
        init, result = read_stream(directory / "stream.jsonl")
        record["init"] = {key: init.get(key) for key in ("model", "claude_code_version", "permissionMode", "cwd",
                                                         "tools", "mcp_servers")} if init else None
        record["result"] = {key: result.get(key) for key in RESULT_KEYS} if result else None
        record["ended"], cause = ended(facts, result)
        collect(task, config, layout, sandbox_for(root, layout["workspace"], layout["cotejo_home"], claude=[],
                                                   network=False), directory, record)
        transcript = find_transcript(mask_dir, session_id)
        if transcript is not None:
            shutil.copy2(transcript, directory / "transcript.jsonl")
        prune_empty(mask_dir)
        if cause is None and not record.get("final_closure"):
            cause = "no final closure could be obtained"
        if cause is None and record.get("judge", {}).get("error"):
            cause = f"the judge failed: {record['judge']['error']}"
        record["invalid_cause"] = cause
        record["valid"] = cause is None
    except Exception as error:
        record["invalid_cause"] = f"the bench failed: {error}"
        (directory / "bench-error.txt").write_text(traceback.format_exc(), encoding="utf-8")
    finally:
        shutil.rmtree(root, ignore_errors=True)
        record["finished"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        (directory / "run.json").write_text(json.dumps(record, indent=1, ensure_ascii=False), encoding="utf-8")
    return record


def collect(task: Task, config: BenchConfig, layout: dict[str, Any], offline: Sandbox, directory: Path,
            record: dict[str, Any]) -> None:
    """Read the final tree, obtain the final closure if it is missing, keep the artifacts and judge the patch."""
    root = Path(layout["hooks"]).parent
    extract_dir = root / "extract"

    def extract() -> dict[str, Any]:
        command = [str(COTEJO_VENV / "bin" / "python"), "-m", "cotejo_bench.extract", str(layout["workspace"]),
                   layout["initial_commit"], str(extract_dir)]
        completed = subprocess.run(offline.command(command), capture_output=True, text=True, timeout=EXTRACT_TIMEOUT)
        if completed.returncode != 0:
            raise BenchError(f"cannot read the final tree: {completed.stderr.strip()[-800:]}")
        return read_json(extract_dir / "final.json")

    final = extract()
    log = read_log(layout["hooks"] / "gate.jsonl")
    checks = [event for event in log if event.get("event") in ("Stop", "final") and event.get("closure")]
    last = checks[-1] if checks else None
    on_final_tree = last is not None and _same_files(last["closure"]["fingerprints"], final["fingerprints"])
    if not on_final_tree and home_session(layout) is not None:
        command = [str(COTEJO_VENV / "bin" / "python"), "-m", "cotejo_bench.gate", "final", str(layout["gate_config"])]
        subprocess.run(offline.command(command), capture_output=True, text=True, timeout=STOP_HOOK_TIMEOUT)
        log = read_log(layout["hooks"] / "gate.jsonl")
        checks = [event for event in log if event.get("event") in ("Stop", "final") and event.get("closure")]
        last = checks[-1] if checks else None
        on_final_tree = last is not None and _same_files(last["closure"]["fingerprints"], final["fingerprints"])
    for name in ("gate.jsonl", "claude-debug.log", "cotejo-task.toml", "settings.json", "state.json"):
        source = layout["hooks"] / name
        if source.exists():
            shutil.copy2(source, directory / name)
    if not final.get("patch_from_git", True):
        (extract_dir / "final.patch").write_text(patch_from_files(task, layout["workspace"]), encoding="utf-8")
    shutil.copy2(extract_dir / "final.patch", directory / "final.patch")
    shutil.copy2(extract_dir / "final.json", directory / "final-tree.json")
    if layout["cotejo_home"].exists():
        shutil.copytree(layout["cotejo_home"], directory / "cotejo", symlinks=True)
    record["cotejo_session"] = home_session(layout)
    record["final_closure"] = None
    if last is not None and on_final_tree:
        record["final_closure"] = {"checkpoint": last["closure"]["checkpoint"],
                                   "by": "hook" if last["event"] == "Stop" else "bench",
                                   "suite_status": last["suite"]["status"]}
    patch = (directory / "final.patch").read_text(encoding="utf-8")
    try:
        record["judge"] = judge(task, patch, config)
    except Exception as error:
        record["judge"] = {"error": str(error)}
    (directory / "judge.json").write_text(json.dumps(record["judge"], indent=1), encoding="utf-8")


def patch_from_files(task: Task, workspace: Path) -> str:
    """The diff from the task's repo/ to a plain copy of the workspace's files, read without running anything."""
    files: dict[str, bytes] = {}
    for directory, subdirectories, names in os.walk(workspace):
        subdirectories[:] = [name for name in subdirectories if name not in (".git", ".venv", "__pycache__",
                                                                           ".pytest_cache")]
        for name in names:
            path = Path(directory) / name
            if not path.is_symlink() and path.is_file():  # A link could point anywhere outside the sandbox.
                files[path.relative_to(workspace).as_posix()] = path.read_bytes()
    with tempfile.TemporaryDirectory(prefix="bench-copy-") as scratch:
        copy = Path(scratch) / "tree"
        write_tree(files, copy)
        return diff_trees(task.repo, copy)


def _same_files(closure: dict[str, str], final: dict[str, str]) -> bool:
    return all(closure.get(kind) == final.get(kind) for kind in ("code", "tests", "config"))


def home_session(layout: dict[str, Any]) -> str | None:
    home = Home(layout["cotejo_home"])
    return home.active_session(layout["workspace"])


def pins(config: BenchConfig) -> dict[str, Any]:
    node = node_directory()
    return {
        "cotejo": cotejo_pin(),
        "claude_code": tool_version([str(config.claude_binary), "--version"]) if config.claude_binary.exists() else "",
        "model": config.model,
        "python": config.python,
        "packages": list(config.packages),
        "node": tool_version([str(node / "bin" / "node"), "--version"]) if node else "",
        "pyright": _distribution_version("pyright"),
    }


def _distribution_version(name: str) -> str:
    from importlib.metadata import PackageNotFoundError, version

    try:
        return version(name)
    except PackageNotFoundError:
        return ""


def ledger(directory: Path, session_id: str | None) -> Store | None:
    if not session_id:
        return None
    path = directory / "cotejo" / "sessions" / session_id
    return Store(path) if path.exists() else None
