from rates import fetch_rate


def test_fetch_rate():
    assert fetch_rate("USD") == 1.1
