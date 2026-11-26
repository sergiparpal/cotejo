"""Unit conversions for the readings of the lab's instruments."""


def convert_temperature(value: float, from_unit: str, to_unit: str) -> float:
    """Convert a temperature between units: "C" for Celsius and "F" for Fahrenheit."""
    if from_unit == "C":
        celsius = value
    elif from_unit == "F":
        celsius = (value - 32) * 5 / 9
    else:
        raise ValueError(f"unknown temperature unit {from_unit!r}")
    if to_unit == "C":
        return celsius
    if to_unit == "F":
        return celsius * 9 / 5 + 32
    raise ValueError(f"unknown temperature unit {to_unit!r}")


def to_celsius(readings: list[tuple[float, str]]) -> list[float]:
    """Convert (value, unit) readings to degrees Celsius."""
    return [convert_temperature(value, unit, "C") for value, unit in readings]
