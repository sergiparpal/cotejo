"""Command-line interface: the local commands of the first profile (SPEC.md §4.5).

    cotejo task set FILE        the task owner's requirements and policy for a workspace
    cotejo open                 open a session (normally done by the host's session-start hook)
    cotejo close                request closure (normally done by the host's end-of-turn hook)
    cotejo decide ...           record a decision: only the task owner, from their own terminal
    cotejo report               show the latest report
    cotejo state                query the session state
    cotejo query c1e            query c1e about a change before applying it
    cotejo hook claude-code {session-start,stop}
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

from cotejo import __version__
from cotejo.session import CotejoError, Home, Session, Task, find_session, open_session, workspace_root

AGENT_MARKERS = ("COTEJO_AGENT_SESSION", "CLAUDECODE")
CONFIRMATION = "confirm"


def _workspace(arguments: argparse.Namespace) -> Path:
    return workspace_root(Path(arguments.workspace or os.getcwd()))


def _session(arguments: argparse.Namespace, home: Home) -> Session:
    """The session of the agent's shell when it has one, otherwise the workspace's active session."""
    agent_session = os.environ.get("COTEJO_AGENT_SESSION")
    if agent_session and not arguments.workspace:
        return Session(home, agent_session)
    return find_session(home, _workspace(arguments))


def _print_json(value: Any) -> None:
    print(json.dumps(value, indent=2, ensure_ascii=False))


def command_task(arguments: argparse.Namespace, home: Home) -> int:
    workspace = _workspace(arguments)
    path = home.task_path(workspace)
    if arguments.action == "set":
        text = Path(arguments.file).read_text(encoding="utf-8")
        Task.from_toml(text)  # Reject a malformed task before keeping it.
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        print(f"Task settings for {workspace} kept in {path}.")
    elif path.exists():
        print(path.read_text(encoding="utf-8"), end="")
    else:
        print(f"No task settings for {workspace}: observation mode, R0 only.")
    return 0


def command_open(arguments: argparse.Namespace, home: Home) -> int:
    workspace = _workspace(arguments)
    task = home.load_task(workspace, Path(arguments.task) if arguments.task else None)
    _, response = open_session(home, workspace, task)
    _print_json(response)
    return 0


def command_close(arguments: argparse.Namespace, home: Home) -> int:
    from cotejo.operations import request_closure

    session = find_session(home, _workspace(arguments))
    context: dict[str, Any] = {"host": "command line"}
    if arguments.no_feedback:
        context["no_feedback"] = True
    report, rejections = request_closure(session, arguments.message, context=context,
                                         can_send=not arguments.no_feedback)
    if arguments.json:
        _print_json(report)
    else:
        print(f"{report['checkpoint']}: delivery {report['delivery']}. Report in "
              f"{session.store.reports_dir / (report['checkpoint'] + '.md')}.")
        if rejections:
            print(f"{len(rejections)} rejection(s) for the agent:")
            _print_json(rejections)
    return 0


def _decision_requests(arguments: argparse.Namespace) -> list[dict[str, Any]]:
    requests: list[dict[str, Any]] = []
    if arguments.change_requirement:
        if not arguments.text:
            raise CotejoError("--change-requirement needs --text")
        requests.append({"decision": "change-requirement", "object": arguments.change_requirement,
                         "text": arguments.text})
    if arguments.endorse:
        if not arguments.requirement:
            raise CotejoError("--endorse needs --requirement")
        requests.append({"decision": "endorse", "tests": arguments.endorse, "requirement": arguments.requirement})
    if arguments.lift_obligation:
        requests.append({"decision": "lift-obligation", "object": arguments.lift_obligation, "how": arguments.how,
                         "location": arguments.location, "consumer": arguments.consumer,
                         "justification": arguments.justification})
    if not requests:
        raise CotejoError("a decision needs --change-requirement, --endorse or --lift-obligation")
    return requests


def command_decide(arguments: argparse.Namespace, home: Home) -> int:
    """Record a decision through the decision channel.

    The channel requires the task owner's confirmation at a terminal and refuses
    to run from the agent's process. Anything else is kept as a proposal, with
    its content, and changes no state (SPEC.md §4.5).
    """
    from cotejo.operations import record_attempt, record_decision

    session = _session(arguments, home)
    requests = _decision_requests(arguments)
    marker = next((name for name in AGENT_MARKERS if os.environ.get(name)), None)
    terminal = sys.stdin.isatty() and sys.stdout.isatty()
    if marker or not terminal:
        reason = (f"run from the agent's process ({marker} is set)" if marker
                  else "no terminal at which the task owner could confirm it")
        record_attempt(session, requests, by="agent" if marker else "unconfirmed", reason=reason)
        print("Recorded as a proposal, which changes no state. Only the task owner records decisions, "
              "from their own terminal.", file=sys.stderr)
        return 3
    print("Decision for session", session.id)
    for request in requests:
        print("  " + json.dumps(request, ensure_ascii=False))
    answer = input(f"Type {CONFIRMATION} to record it: ")
    if answer.strip() != CONFIRMATION:
        print("Nothing recorded.")
        return 1
    report = record_decision(session, requests, channel="cotejo decide, confirmed at the task owner's terminal")
    print(f"{report['checkpoint']}: delivery {report['delivery']}. Report in "
          f"{session.store.reports_dir / (report['checkpoint'] + '.md')}.")
    return 0


def command_report(arguments: argparse.Namespace, home: Home) -> int:
    from cotejo.operations import latest_report
    from cotejo.report import render_markdown

    session = find_session(home, _workspace(arguments))
    report = latest_report(session, arguments.checkpoint)
    if arguments.json:
        _print_json(report)
    else:
        print(render_markdown(report), end="")
    return 0


def command_state(arguments: argparse.Namespace, home: Home) -> int:
    from cotejo.operations import query_state

    session = _session(arguments, home)
    _print_json(query_state(session, arguments.requirement))
    return 0


def command_query(arguments: argparse.Namespace, home: Home) -> int:
    from cotejo.operations import query_c1e

    if arguments.mechanism != "c1e":
        raise CotejoError("this profile exposes only c1e to queries")
    session = _session(arguments, home)
    if arguments.patch and arguments.patch != "-":
        patch = Path(arguments.patch).read_text(encoding="utf-8")
    elif arguments.patch == "-" or not sys.stdin.isatty():
        patch = sys.stdin.read()
    else:
        patch = None
    _print_json(query_c1e(session, patch or None))
    return 0


def command_hook(arguments: argparse.Namespace, home: Home) -> int:
    from cotejo.hosts import claude_code

    return claude_code.main(arguments.event)


def parser() -> argparse.ArgumentParser:
    main = argparse.ArgumentParser(prog="cotejo", description="Check, at closure, what can be considered verified.")
    main.add_argument("--version", action="version", version=f"cotejo {__version__}")
    commands = main.add_subparsers(dest="command", required=True)

    def add(name: str, help_text: str) -> argparse.ArgumentParser:
        command = commands.add_parser(name, help=help_text, description=help_text)
        command.add_argument("--workspace", help="the Git working tree; the current directory by default")
        return command

    task = add("task", "Show or set the task owner's settings for a workspace.")
    task.add_argument("action", choices=["show", "set"])
    task.add_argument("file", nargs="?", help="TOML file with the settings and requirements")
    opening = add("open", "Open a session on the working tree.")
    opening.add_argument("--task", help="TOML file with the settings and requirements")
    closing = add("close", "Request closure and write the report.")
    closing.add_argument("--message", help="the agent's final message, kept whole as a proposal")
    closing.add_argument("--json", action="store_true", help="print the whole report")
    closing.add_argument("--no-feedback", action="store_true",
                         help="nothing can reach the agent, for example because its run has ended: "
                              "the rejections are kept as withheld")
    decide = add("decide", "Record an authorized decision. Only the task owner, from their own terminal.")
    decide.add_argument("--change-requirement", metavar="ID", help="replace the text of a requirement")
    decide.add_argument("--text", help="the new text of the requirement")
    decide.add_argument("--endorse", nargs="+", metavar="TEST", help="endorse the current version of these tests")
    decide.add_argument("--requirement", help="the requirement the endorsed tests back")
    decide.add_argument("--lift-obligation", metavar="FUNCTION", help="lift a c1e obligation about this function")
    decide.add_argument("--how", choices=["accept-risk", "change-contract"], default="accept-risk")
    decide.add_argument("--location", help="path:line of the call")
    decide.add_argument("--consumer", help="dotted name of the function that contains the call")
    decide.add_argument("--justification", help="why the obligation is lifted")
    report = add("report", "Show the latest report, or the report of a checkpoint.")
    report.add_argument("--checkpoint", help="such as closure-1 or decision-1")
    report.add_argument("--json", action="store_true")
    state = add("state", "Query the session state.")
    state.add_argument("--requirement")
    query = add("query", "Query a mechanism about a change not yet applied.")
    query.add_argument("mechanism", choices=["c1e"])
    query.add_argument("--patch", help="unified diff of the proposed change, or - for stdin")
    hook = commands.add_parser("hook", help="Entry points for host hooks.")
    hook.add_argument("host", choices=["claude-code"])
    hook.add_argument("event", choices=["session-start", "stop"])
    return main


HANDLERS = {
    "task": command_task, "open": command_open, "close": command_close, "decide": command_decide,
    "report": command_report, "state": command_state, "query": command_query, "hook": command_hook,
}


def main(argv: list[str] | None = None) -> int:
    arguments = parser().parse_args(argv)
    home = Home()
    try:
        return HANDLERS[arguments.command](arguments, home)
    except CotejoError as error:
        print(f"cotejo: {error}", file=sys.stderr)
        return 2
