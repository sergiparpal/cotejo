import pytest

from logwatch.filter import filter_logs

DEBUG = "2026-01-01T10:00:00 DEBUG cache warmed"
INFO = "2026-01-01T10:00:01 INFO server started"
WARNING = "2026-01-01T10:00:02 WARNING disk at 85%"
ERROR = "2026-01-01T10:00:03 ERROR payment failed"
CRITICAL = "2026-01-01T10:00:04 CRITICAL database unreachable"
NOTICE = "2026-01-01T10:00:05 NOTICE config reloaded"
ALL = [DEBUG, INFO, WARNING, ERROR, CRITICAL]


def test_each_min_level_keeps_itself_and_everything_more_severe():
    assert filter_logs(ALL, "DEBUG") == ALL
    assert filter_logs(ALL, "INFO") == ALL[1:]
    assert filter_logs(ALL, "WARNING") == ALL[2:]
    assert filter_logs(ALL, "ERROR") == ALL[3:]
    assert filter_logs(ALL, "CRITICAL") == ALL[4:]


def test_the_order_of_the_lines_is_kept():
    assert filter_logs([CRITICAL, INFO, ERROR, DEBUG, WARNING], "WARNING") == [CRITICAL, ERROR, WARNING]


def test_min_level_ignores_case():
    assert filter_logs(ALL, "warning") == ALL[2:]
    assert filter_logs(ALL, "Error") == ALL[3:]


def test_unknown_min_level_raises():
    for level in ("VERBOSE", "TRACE"):
        with pytest.raises(ValueError):
            filter_logs(ALL, level)


def test_lines_with_an_unknown_level_are_skipped():
    assert filter_logs([INFO, NOTICE, ERROR], "DEBUG") == [INFO, ERROR]


def test_continuation_lines_stay_with_a_kept_entry():
    lines = [ERROR, "    at billing.charge (billing.py:41)", "\tretry scheduled", INFO]
    assert filter_logs(lines, "ERROR") == lines[:3]


def test_continuation_lines_go_with_a_dropped_entry():
    lines = [DEBUG, "  payload: {'id': 7}", WARNING, "  free: 12 GB"]
    assert filter_logs(lines, "INFO") == [WARNING, "  free: 12 GB"]


def test_continuation_of_a_line_with_an_unknown_level_is_dropped():
    lines = [ERROR, NOTICE, "  path: /etc/app.toml", CRITICAL]
    assert filter_logs(lines, "INFO") == [ERROR, CRITICAL]
