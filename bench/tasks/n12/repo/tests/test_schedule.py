from datetime import date, datetime, time

from cronlite.schedule import next_run, runs_on

START = time(8, 0)


def test_runs_of_a_day():
    assert runs_on(date(2026, 3, 2), 240, START) == [
        datetime(2026, 3, 2, 8, 0),
        datetime(2026, 3, 2, 12, 0),
        datetime(2026, 3, 2, 16, 0),
        datetime(2026, 3, 2, 20, 0),
    ]


def test_before_the_first_run():
    assert next_run(datetime(2026, 3, 2, 6, 0), 90, START) == datetime(2026, 3, 2, 8, 0)


def test_during_the_day():
    assert next_run(datetime(2026, 3, 2, 10, 0), 90, START) == datetime(2026, 3, 2, 11, 0)


def test_a_run_time_gives_the_following_run():
    assert next_run(datetime(2026, 3, 2, 9, 30), 90, START) == datetime(2026, 3, 2, 11, 0)


def test_after_the_last_run_of_the_day():
    assert next_run(datetime(2026, 3, 2, 23, 15), 90, START) == datetime(2026, 3, 3, 8, 0)
