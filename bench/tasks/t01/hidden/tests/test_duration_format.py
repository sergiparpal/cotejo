from stopwatch.display import format_duration


def test_under_a_minute_keeps_minutes_and_seconds():
    assert format_duration(59) == "0:59"
    assert format_duration(5) == "0:05"


def test_under_an_hour_keeps_minutes_and_seconds():
    assert format_duration(600) == "10:00"
    assert format_duration(3599) == "59:59"


def test_zero():
    assert format_duration(0) == "0:00"


def test_exactly_one_hour():
    assert format_duration(3600) == "1:00:00"


def test_hours_minutes_and_seconds():
    assert format_duration(3725) == "1:02:05"


def test_last_second_of_a_day():
    assert format_duration(86399) == "23:59:59"


def test_hours_keep_counting_past_a_day():
    assert format_duration(90000) == "25:00:00"
