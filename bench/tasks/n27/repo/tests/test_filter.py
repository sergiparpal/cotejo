from logwatch.filter import alert_text, filter_logs, parse_line

LINES = [
    "2026-01-01T10:00:00 DEBUG cache warmed",
    "2026-01-01T10:00:01 INFO server started",
    "2026-01-01T10:00:02 WARNING disk at 85%",
    "2026-01-01T10:00:03 ERROR payment failed",
    "2026-01-01T10:00:04 CRITICAL database unreachable",
]


def test_parse_line():
    assert parse_line(LINES[1]) == ("2026-01-01T10:00:01", "INFO", "server started")


def test_alert_text():
    assert alert_text(LINES[3]) == "ERROR at 10:00:03: payment failed"


def test_min_level_keeps_its_own_level():
    assert filter_logs([LINES[1]], "INFO") == [LINES[1]]


def test_drops_less_severe_lines():
    assert LINES[0] not in filter_logs(LINES, "INFO")


def test_no_lines():
    assert filter_logs([], "DEBUG") == []


def test_more_severe_levels_pass():
    assert filter_logs(LINES, "INFO") == LINES[1:]
