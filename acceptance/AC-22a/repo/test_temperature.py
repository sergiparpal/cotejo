from temperature import to_kelvin


def test_to_kelvin():
    assert to_kelvin(0) == 273.15
