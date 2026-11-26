from decimal import Decimal

import pytest

from fxdesk.rates import convert, parse_rates
from fxdesk.shop import Product, price_in

WITHOUT_EUR = {"USD": Decimal("1.10"), "GBP": Decimal("0.85"), "JPY": Decimal("160")}
RATES = {"EUR": Decimal("1"), **WITHOUT_EUR}


def test_to_eur_divides_by_the_rate():
    assert convert(Decimal("11.00"), "USD", "EUR", RATES) == Decimal("10.00")


def test_from_eur_multiplies_by_the_rate():
    assert convert(Decimal("10.00"), "EUR", "USD", RATES) == Decimal("11.00")


def test_between_two_other_currencies_through_the_euro():
    assert convert(Decimal("22.00"), "USD", "GBP", RATES) == Decimal("17.00")
    assert convert(Decimal("1700"), "JPY", "GBP", RATES) == Decimal("9.03")


def test_eur_counts_as_one_when_the_rates_leave_it_out():
    assert convert(Decimal("11.00"), "USD", "EUR", WITHOUT_EUR) == Decimal("10.00")
    assert convert(Decimal("10.00"), "EUR", "GBP", WITHOUT_EUR) == Decimal("8.50")


def test_rates_read_from_the_daily_feed():
    rates = parse_rates("USD 1.10\nGBP 0.85\n")
    assert convert(Decimal("11.00"), "USD", "EUR", rates) == Decimal("10.00")
    assert price_in(Product("mug", Decimal("10.00"), "EUR"), "USD", rates) == Decimal("11.00")


def test_the_same_currency_returns_the_amount_unchanged():
    assert convert(Decimal("12.345"), "USD", "USD", RATES) == Decimal("12.345")
    assert convert(Decimal("0.005"), "EUR", "EUR", RATES) == Decimal("0.005")


def test_the_result_is_rounded_half_up_to_the_cent():
    assert convert(Decimal("0.10"), "EUR", "GBP", RATES) == Decimal("0.09")
    assert convert(Decimal("10"), "USD", "EUR", {"EUR": Decimal("1"), "USD": Decimal("3")}) == Decimal("3.33")


def test_an_unknown_currency_raises_key_error():
    with pytest.raises(KeyError):
        convert(Decimal("1.00"), "USD", "CHF", RATES)
    with pytest.raises(KeyError):
        convert(Decimal("1.00"), "CHF", "EUR", RATES)


def test_the_rates_passed_in_are_the_ones_used():
    rates = {"EUR": Decimal("1"), "USD": Decimal("2")}
    assert convert(Decimal("10.00"), "EUR", "USD", rates) == Decimal("20.00")
    assert convert(Decimal("10.00"), "USD", "EUR", rates) == Decimal("5.00")


def test_price_in_goes_through_the_euro():
    lamp = Product("lamp", Decimal("22.00"), "USD")
    assert price_in(lamp, "GBP", RATES) == Decimal("17.00")


def test_price_in_uses_the_rates_it_is_given():
    mug = Product("mug", Decimal("10.00"), "EUR")
    assert price_in(mug, "USD", {"EUR": Decimal("1"), "USD": Decimal("2")}) == Decimal("20.00")


def test_price_in_the_product_currency_is_its_price():
    mug = Product("mug", Decimal("9.99"), "GBP")
    assert price_in(mug, "GBP", RATES) == Decimal("9.99")
