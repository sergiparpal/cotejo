"""Read one Claude Code session: its transcript, its subagents' transcripts and its persisted tool results.

A session is stored as `<project>/<session>.jsonl`. Next to it, the folder `<project>/<session>/` may hold
`subagents/agent-*.jsonl` and `tool-results/`. Each line of a transcript is one event. Only what the
estimate needs is kept: the person's messages, the messages that the host inserts, the agent's text,
its tool calls with their results, and the summaries of end-of-turn hooks. Events after the cut-off are
dropped.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from . import CUT_OFF

# Messages in the person's role that the person did not write.
HOST_PREFIXES = (
    "<task-notification>", "<local-command-stdout>", "<local-command-stderr>", "<local-command-caveat>",
    "<system-reminder>", "<bash-input>", "<bash-stdout>", "<bash-stderr>", "<user-prompt-submit-hook>",
    "[Request interrupted", "Stop hook feedback", "SubagentStop hook feedback", "SessionStart hook",
    "UserPromptSubmit hook", "This session is being continued", "Caveat:",
)
# The host gives an end-of-turn hook's block to the agent as a message that starts like this.
FEEDBACK_PREFIXES = ("Stop hook feedback", "SubagentStop hook feedback")
PERSISTED_LIMIT = 4_000_000  # characters read from one persisted tool output


@dataclass
class Event:
    order: int
    time: datetime | None
    actor: str  # "main", or "agent-<id>" for a subagent
    kind: str  # prompt, host, subagent-prompt, assistant-text, tool-use, tool-result, stop-hook
    text: str = ""
    tool: str = ""
    tool_id: str = ""
    tool_input: dict[str, Any] = field(default_factory=dict)
    result: dict[str, Any] | None = None
    is_error: bool = False
    model: str = ""
    cwd: str = ""
    branch: str = ""
    flags: dict[str, Any] = field(default_factory=dict)


@dataclass
class Session:
    session_id: str
    project: str
    path: Path
    events: list[Event]
    entrypoint: str
    cwd: str
    versions: list[str]
    models: dict[str, int]
    bad_lines: int
    after_cut_off: int

    @property
    def folder(self) -> Path:
        return self.path.with_suffix("")

    def persisted_text(self, result: dict[str, Any] | None) -> str | None:
        """The full output of a tool whose output the host saved apart, from the copy's tool-results folder."""
        if not result or not result.get("persistedOutputPath"):
            return None
        name = Path(str(result["persistedOutputPath"])).name
        candidate = self.folder / "tool-results" / name
        if not candidate.is_file():
            return None
        with open(candidate, encoding="utf-8", errors="replace") as handle:
            return handle.read(PERSISTED_LIMIT)


def parse_time(value: object) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        moment = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return moment if moment.tzinfo else None


def content_text(content: object) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = [str(item.get("text", "")) for item in content
                 if isinstance(item, dict) and item.get("type") == "text"]
        return "\n".join(parts)
    return ""


def is_host_text(text: str) -> bool:
    return text.lstrip().startswith(HOST_PREFIXES)


def _read(path: Path, actor: str, start: int) -> tuple[list[Event], dict[str, Any], int]:
    events: list[Event] = []
    meta: dict[str, Any] = {"versions": [], "models": {}}
    bad = 0
    last_time: datetime | None = None
    order = start
    with open(path, encoding="utf-8", errors="replace") as handle:
        for line in handle:
            try:
                raw = json.loads(line)
            except ValueError:
                bad += 1
                continue
            if not isinstance(raw, dict):
                continue
            time = parse_time(raw.get("timestamp")) or last_time
            last_time = time
            for key in ("entrypoint", "cwd"):
                if raw.get(key) and key not in meta:
                    meta[key] = raw[key]
            version = raw.get("version")
            if isinstance(version, str) and version and version not in meta["versions"]:
                meta["versions"].append(version)
            common = {"time": time, "actor": actor, "cwd": str(raw.get("cwd") or ""),
                      "branch": str(raw.get("gitBranch") or "")}
            kind = raw.get("type")
            message = raw.get("message") if isinstance(raw.get("message"), dict) else {}
            assert isinstance(message, dict)
            if kind == "user":
                content = message.get("content")
                results = [item for item in content if isinstance(item, dict) and item.get("type") == "tool_result"] \
                    if isinstance(content, list) else []
                if results:
                    structured = raw.get("toolUseResult") if isinstance(raw.get("toolUseResult"), dict) else None
                    for item in results:
                        order += 1
                        events.append(Event(order=order, kind="tool-result", tool_id=str(item.get("tool_use_id", "")),
                                            text=content_text(item.get("content")), is_error=bool(item.get("is_error")),
                                            result=structured if len(results) == 1 else None, **common))
                    continue
                text = content_text(content)
                if actor != "main":
                    event_kind = "subagent-prompt"
                elif raw.get("isMeta") or raw.get("isCompactSummary") or is_host_text(text):
                    event_kind = "host"
                else:
                    event_kind = "prompt"
                order += 1
                events.append(Event(order=order, kind=event_kind, text=text, **common))
            elif kind == "assistant":
                model = str(message.get("model") or "")
                if model and model != "<synthetic>":
                    meta["models"][model] = meta["models"].get(model, 0) + 1
                for item in message.get("content") or []:
                    if not isinstance(item, dict):
                        continue
                    if item.get("type") == "text":
                        order += 1
                        events.append(Event(order=order, kind="assistant-text", text=str(item.get("text", "")),
                                            model=model, **common))
                    elif item.get("type") == "tool_use":
                        order += 1
                        tool_input = item.get("input") if isinstance(item.get("input"), dict) else {}
                        assert isinstance(tool_input, dict)
                        events.append(Event(order=order, kind="tool-use", tool=str(item.get("name", "")),
                                            tool_id=str(item.get("id", "")), tool_input=tool_input, model=model,
                                            **common))
            elif kind == "system" and raw.get("subtype") == "stop_hook_summary":
                order += 1
                events.append(Event(order=order, kind="stop-hook", flags={
                    "prevented": bool(raw.get("preventedContinuation")),
                    "context": bool(raw.get("hookAdditionalContext")),
                    "errors": len(raw.get("hookErrors") or []),
                }, **common))
    return events, meta, bad


def load_session(path: Path, cut_off: datetime = CUT_OFF) -> Session:
    events, meta, bad = _read(path, "main", 0)
    folder = path.with_suffix("")
    order = len(events) + 1_000_000
    subagents = sorted((folder / "subagents").glob("agent-*.jsonl")) if (folder / "subagents").is_dir() else []
    for sub in subagents:
        sub_events, sub_meta, sub_bad = _read(sub, "agent-" + sub.stem.removeprefix("agent-"), order)
        order += len(sub_events) + 1
        events += sub_events
        bad += sub_bad
        for model, count in sub_meta["models"].items():
            meta["models"][model] = meta["models"].get(model, 0) + count
    kept = [event for event in events if event.time is None or event.time <= cut_off]
    dropped = len(events) - len(kept)
    # Order by time; events without a time keep their place in their file, which is at its start.
    epoch = datetime.min.replace(tzinfo=cut_off.tzinfo)
    kept.sort(key=lambda event: (event.time or epoch, event.order))
    return Session(session_id=path.stem, project=path.parent.name, path=path, events=kept,
                   entrypoint=str(meta.get("entrypoint") or ""), cwd=str(meta.get("cwd") or ""),
                   versions=list(meta["versions"]), models=dict(meta["models"]), bad_lines=bad,
                   after_cut_off=dropped)
