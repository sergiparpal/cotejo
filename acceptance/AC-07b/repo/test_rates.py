from rates import convert


def test_convert():
    assert convert(10, "USD") == 11.0
    assert convert(10, "GBP") == 8.5
