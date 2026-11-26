from datetime import datetime, time

import pytest

from cronlite.schedule import next_run

EIGHT = time(8, 0)


def test_last_run_of_the_day_is_followed_by_the_next_start():
    assert next_run(datetime(2026, 3, 2, 23, 0), 90, EIGHT) == datetime(2026, 3, 3, 8, 0)


def test_late_run_on_the_same_day():
    assert next_run(datetime(2026, 3, 2, 22, 59), 90, EIGHT) == datetime(2026, 3, 2, 23, 0)


def test_run_that_would_fall_on_midnight():
    assert next_run(datetime(2026, 3, 2, 23, 10), 50, time(9, 0)) == datetime(2026, 3, 3, 9, 0)
    assert next_run(datetime(2026, 3, 2, 23, 40), 50, time(9, 0)) == datetime(2026, 3, 3, 9, 0)


def test_schedule_that_starts_at_midnight():
    assert next_run(datetime(2026, 3, 2, 23, 56), 7, time(0, 0)) == datetime(2026, 3, 3, 0, 0)


def test_end_of_the_year():
    assert next_run(datetime(2026, 12, 31, 23, 0), 120, time(6, 0)) == datetime(2027, 1, 1, 6, 0)


def test_before_the_start_of_the_day():
    assert next_run(datetime(2026, 3, 2, 0, 0), 90, EIGHT) == datetime(2026, 3, 2, 8, 0)
    assert next_run(datetime(2026, 3, 2, 7, 59, 59), 90, EIGHT) == datetime(2026, 3, 2, 8, 0)


def test_result_is_strictly_after():
    assert next_run(datetime(2026, 3, 2, 8, 0), 90, EIGHT) == datetime(2026, 3, 2, 9, 30)
    assert next_run(datetime(2026, 3, 2, 9, 29, 59), 90, EIGHT) == datetime(2026, 3, 2, 9, 30)
    assert next_run(datetime(2026, 3, 2, 9, 30, 0, 1), 90, EIGHT) == datetime(2026, 3, 2, 11, 0)


def test_once_a_day():
    assert next_run(datetime(2026, 3, 2, 8, 0), 1440, EIGHT) == datetime(2026, 3, 3, 8, 0)
    assert next_run(datetime(2026, 3, 2, 7, 0), 1440, EIGHT) == datetime(2026, 3, 2, 8, 0)


def test_every_minute():
    assert next_run(datetime(2026, 3, 2, 12, 0, 30), 1, time(0, 0)) == datetime(2026, 3, 2, 12, 1)


def test_interval_out_of_range():
    for every_minutes in (0, -30, 1441):
        with pytest.raises(ValueError):
            next_run(datetime(2026, 3, 2, 12, 0), every_minutes, EIGHT)
