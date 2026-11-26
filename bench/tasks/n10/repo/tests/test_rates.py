from decimal import Decimal

from fxdesk.rates import convert, parse_rates

RATES = {"EUR": Decimal("1"), "USD": Decimal("1.10"), "GBP": Decimal("0.85")}


def test_parse_the_daily_feed():
    assert parse_rates("USD 1.10\nGBP 0.85\n") == {"USD": Decimal("1.10"), "GBP": Decimal("0.85")}


def test_the_feed_may_have_blank_lines():
    assert parse_rates("\nJPY 160\n\n") == {"JPY": Decimal("160")}


def test_usd_to_eur():
    assert convert(Decimal("11.00"), "USD", "EUR", RATES) == Decimal("10.00")
