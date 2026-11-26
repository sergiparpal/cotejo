"""Durations of the timesheet entries."""

import re

UNIT_SECONDS = {"h": 3600, "m": 60, "s": 1}

_DURATION = re.compile(r"([0-9]+)([hms])")


def parse_duration(text: str) -> int:
    """Return the number of seconds in a duration such as "90s", "5m" or "2h"."""
    match = _DURATION.fullmatch(text)
    if match is None:
        raise ValueError(f"invalid duration: {text!r}")
    number, unit = match.groups()
    return int(number) * UNIT_SECONDS[unit]


def format_duration(seconds: int) -> str:
    """Write a number of seconds with the largest units first, such as "1h30m"."""
    if seconds < 0:
        raise ValueError("a duration cannot be negative")
    parts = []
    for unit, size in UNIT_SECONDS.items():
        count, seconds = divmod(seconds, size)
        if count:
            parts.append(f"{count}{unit}")
    return "".join(parts) or "0s"
