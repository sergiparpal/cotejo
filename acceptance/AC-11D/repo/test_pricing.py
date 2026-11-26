from pricing import price


def test_single_unit():
    assert price(1) == 15
