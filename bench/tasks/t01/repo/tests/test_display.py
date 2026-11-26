from stopwatch.display import format_duration


def test_seconds_only():
    assert format_duration(59) == "0:59"


def test_whole_minutes():
    assert format_duration(600) == "10:00"


def test_long_durations_show_hours():
    assert format_duration(3725) == "1:02:05"
