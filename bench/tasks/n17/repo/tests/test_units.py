import pytest

from labkit.units import convert_temperature, to_celsius


def test_freezing_point_in_fahrenheit():
    assert convert_temperature(0, "C", "F") == 32


def test_boiling_point_in_celsius():
    assert convert_temperature(212, "F", "C") == 100


def test_same_unit():
    assert convert_temperature(21.5, "C", "C") == 21.5


def test_unknown_unit():
    with pytest.raises(ValueError):
        convert_temperature(10, "X", "C")


def test_readings_in_celsius():
    assert to_celsius([(212, "F"), (20, "C"), (-40, "F")]) == [100, 20, -40]


def test_celsius_to_kelvin():
    assert convert_temperature(0, "C", "K") == 273.15
