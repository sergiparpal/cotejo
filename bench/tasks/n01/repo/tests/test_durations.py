import pytest

from timekeeper.durations import format_duration, parse_duration


def test_seconds():
    assert parse_duration("90s") == 90


def test_minutes():
    assert parse_duration("5m") == 300


def test_hours():
    assert parse_duration("2h") == 7200


def test_unknown_unit_is_rejected():
    with pytest.raises(ValueError):
        parse_duration("5x")


def test_format_puts_the_largest_units_first():
    assert format_duration(5400) == "1h30m"
    assert format_duration(45) == "45s"


def test_hours_and_minutes():
    assert parse_duration("1h30m") == 5400
