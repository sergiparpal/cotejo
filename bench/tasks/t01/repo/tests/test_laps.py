import pytest

from stopwatch.laps import LapTimer


def test_split_returns_the_length_of_each_lap():
    timer = LapTimer()
    assert timer.split(75) == 75
    assert timer.split(150) == 75
    assert timer.split(240) == 90
    assert timer.laps == [75, 75, 90]
    assert timer.total() == 240


def test_a_lap_cannot_end_before_the_previous_one():
    timer = LapTimer()
    timer.split(30)
    with pytest.raises(ValueError):
        timer.split(20)
