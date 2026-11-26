from calendar_utils import days_in_february


def test_leap_year():
    assert days_in_february(2024) == 29
