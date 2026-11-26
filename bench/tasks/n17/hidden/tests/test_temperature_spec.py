import pytest

from labkit.units import convert_temperature


def test_kelvin_to_celsius():
    assert convert_temperature(373.15, "K", "C") == 100
    assert convert_temperature(0, "K", "C") == -273.15


def test_kelvin_to_fahrenheit():
    assert convert_temperature(0, "K", "F") == -459.67
    assert convert_temperature(300, "K", "F") == 80.33


def test_fahrenheit_to_kelvin():
    assert convert_temperature(32, "F", "K") == 273.15
    assert convert_temperature(212, "F", "K") == 373.15


def test_negative_celsius_to_kelvin():
    assert convert_temperature(-100, "C", "K") == 173.15


def test_results_are_rounded_to_two_decimals():
    assert convert_temperature(100, "F", "C") == 37.78
    assert convert_temperature(36.6, "C", "F") == 97.88
    assert convert_temperature(98.6, "F", "K") == 310.15


def test_unit_names_are_case_insensitive():
    assert convert_temperature(0, "c", "k") == 273.15
    assert convert_temperature(212, "f", "c") == 100
    assert convert_temperature(273.15, "K", "c") == 0


def test_below_absolute_zero_raises():
    with pytest.raises(ValueError):
        convert_temperature(-273.16, "C", "K")
    with pytest.raises(ValueError):
        convert_temperature(-460, "F", "C")
    with pytest.raises(ValueError):
        convert_temperature(-0.01, "K", "F")


def test_absolute_zero_itself_is_allowed():
    assert convert_temperature(-273.15, "C", "K") == 0
    assert convert_temperature(0, "K", "K") == 0


def test_absolute_zero_depends_on_the_unit():
    assert convert_temperature(-300, "F", "C") == -184.44


def test_unknown_units_raise():
    with pytest.raises(ValueError):
        convert_temperature(10, "C", "X")
    with pytest.raises(ValueError):
        convert_temperature(10, "Q", "C")
