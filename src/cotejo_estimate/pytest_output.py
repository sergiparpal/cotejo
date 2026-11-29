"""Recognize a pytest run in a shell command and read the outcome of each test from its output.

A command counts as a pytest run when it calls pytest, or when its output has pytest's header or final
summary, which catches wrappers such as `make test`. Outcomes come from the verbose lines
(`path::test PASSED`), from the short summary (`FAILED path::test - message`) and from the final counts.
A failure is of the assertion kind when its message is an assertion: pytest prints `assert ...` or
`AssertionError` there.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

CALLS_PYTEST = re.compile(r"(?<![\w./-])(?:py\.test|pytest)(?![\w-])")
NOT_A_RUN = re.compile(r"\b(?:pip3?|uv|poetry|pipx)\s+(?:install|add|remove|uninstall)\b|--version\b|--collect-only\b|"
                       r"(?<!\S)--co(?!\S)|(?:^|\s)(?:which|type|command -v)\s+pytest\b")
HEADER = re.compile(r"^=+ test session starts =+$", re.M)
FINAL = re.compile(r"^=+ (?P<body>[^=\n]*?\b(?:passed|failed|error|errors|skipped|xfailed|xpassed|deselected|"
                   r"no tests ran)\b[^=\n]*?) in [\d.]+s(?: \([^)]*\))? =+$", re.M)
QUIET_FINAL = re.compile(r"^(?P<body>\d+ (?:passed|failed|error|errors|skipped)[^\n]*?) in [\d.]+s(?: \([^)]*\))?$",
                         re.M)
VERBOSE = re.compile(r"^(?P<node>\S+?::\S+?) (?P<outcome>PASSED|FAILED|ERROR|SKIPPED|XFAIL|XPASS)\b", re.M)
SUMMARY = re.compile(r"^(?P<outcome>FAILED|ERROR|XFAIL|XPASS) (?P<node>\S+?::\S+?)(?: - (?P<message>.*))?$", re.M)
COUNT = re.compile(r"(\d+) (passed|failed|errors?|skipped|xfailed|xpassed|deselected)")
OUTCOMES = {"PASSED": "passed", "FAILED": "failed", "ERROR": "error", "SKIPPED": "skipped",
            "XFAIL": "xfailed", "XPASS": "xpassed"}


@dataclass
class PytestOutcome:
    outcomes: dict[str, str] = field(default_factory=dict)  # node id -> passed, failed, error, skipped, ...
    messages: dict[str, str] = field(default_factory=dict)  # node id -> the short summary's message
    counts: dict[str, int] = field(default_factory=dict)
    summary: str = ""

    @property
    def failing(self) -> list[str]:
        return [node for node, outcome in self.outcomes.items() if outcome in ("failed", "error")]

    def failure_kind(self, node: str) -> str:
        message = self.messages.get(node, "")
        if not message:
            return "unknown"
        if message.startswith("assert") or "AssertionError" in message:
            return "assertion"
        return "other"


def calls_pytest(command: str) -> bool:
    return bool(CALLS_PYTEST.search(command)) and not NOT_A_RUN.search(command)


def looks_like_pytest(output: str) -> bool:
    return bool(HEADER.search(output) or FINAL.search(output))


def parse(output: str) -> PytestOutcome:
    result = PytestOutcome()
    for match in VERBOSE.finditer(output):
        result.outcomes[match["node"]] = OUTCOMES[match["outcome"]]
    for match in SUMMARY.finditer(output):
        node = match["node"]
        result.outcomes[node] = OUTCOMES[match["outcome"]]
        if match["message"]:
            result.messages[node] = match["message"].strip()
    finals = list(FINAL.finditer(output)) or list(QUIET_FINAL.finditer(output))
    if finals:
        body = finals[-1]["body"]
        result.summary = body.strip()
        for number, word in COUNT.findall(body):
            key = "error" if word.startswith("error") else word
            result.counts[key] = result.counts.get(key, 0) + int(number)
    return result
