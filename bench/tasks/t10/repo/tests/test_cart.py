from decimal import Decimal

import pytest

from promotions.cart import cart_total, format_price, parse_price, savings


def prices(*values: str) -> list[Decimal]:
    return [Decimal(value) for value in values]


def test_parse_price():
    assert parse_price("€4.50") == Decimal("4.50")
    assert parse_price(" 4,50 ") == Decimal("4.50")


def test_format_price_shows_cents():
    assert format_price(Decimal("12")) == "€12.00"


def test_total_without_promotion():
    assert cart_total(prices("2.50", "4.00")) == Decimal("6.50")


def test_ten_percent_off():
    assert cart_total(prices("10.00", "5.00"), "10off") == Decimal("13.50")
    assert savings(prices("10.00", "5.00"), "10off") == Decimal("1.50")


def test_an_unknown_promotion_is_rejected():
    with pytest.raises(ValueError):
        cart_total(prices("2.50"), "2for1")
