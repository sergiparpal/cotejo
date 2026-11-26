from decimal import Decimal

from fxdesk.shop import Product, format_money, price_in

RATES = {"EUR": Decimal("1"), "USD": Decimal("1.10"), "GBP": Decimal("0.85")}


def test_format_money():
    assert format_money(Decimal("17"), "GBP") == "17.00 GBP"
    assert format_money(Decimal("5.5"), "USD") == "5.50 USD"


def test_price_in_another_currency():
    lamp = Product("lamp", Decimal("22.00"), "USD")
    assert price_in(lamp, "GBP", RATES) == Decimal("17.00")
