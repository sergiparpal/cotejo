from shopfront.money import format_price, format_total


def test_whole_dollars():
    assert format_price(200) == "$2"


def test_dollars_and_cents():
    assert format_price(1999) == "$19.99"


def test_total_adds_the_prices():
    assert format_total([1999, 1]) == format_price(2000)


def test_cents_get_two_decimals():
    assert format_price(150) == "$1.50"
