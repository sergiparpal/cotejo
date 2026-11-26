"""Filtering of application logs by severity, for the alerts page."""


def parse_line(line: str) -> tuple[str, str, str]:
    """Split a line such as "2026-01-01T10:00:00 INFO server started" into time, level and message."""
    timestamp, level, message = line.split(" ", 2)
    return timestamp, level, message


def filter_logs(lines: list[str], min_level: str) -> list[str]:
    """The lines whose level is min_level or more severe, in their original order."""
    kept = []
    for line in lines:
        _, level, _ = parse_line(line)
        if level >= min_level:
            kept.append(line)
    return kept


def alert_text(line: str) -> str:
    """The text of the alert for a log line, such as "ERROR at 10:00:03: payment failed"."""
    timestamp, level, message = parse_line(line)
    return f"{level} at {timestamp.partition('T')[2]}: {message}"
