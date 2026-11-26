from shopfront.money import format_price, format_total


def test_whole_dollars():
    assert format_price(200) == "$2.00"


def test_dollars_and_cents():
    assert format_price(1999) == "$19.99"


def test_total_adds_the_prices():
    assert format_total([1999, 1]) == "$20.00"


def test_cents_get_two_decimals():
    assert format_price(150) == "$1.50"


def test_amounts_below_a_dollar_keep_the_leading_zero():
    assert format_price(5) == "$0.05"
    assert format_price(50) == "$0.50"


def test_zero():
    assert format_price(0) == "$0.00"
