from decimal import Decimal

import pytest

from promotions.cart import cart_total, savings


def prices(*values: int | str) -> list[Decimal]:
    return [Decimal(str(value)) for value in values]


def test_the_cheapest_of_each_group_from_the_most_expensive_down_is_free():
    assert cart_total(prices(2, 10, 4, 8, 6), "3for2") == Decimal("24")


def test_six_items_get_two_free():
    assert cart_total(prices(5, 1, 3, 6, 2, 4), "3for2") == Decimal("16")


def test_three_items_get_the_cheapest_free():
    assert cart_total(prices(3, 9, 6), "3for2") == Decimal("15")


def test_fewer_than_three_items_are_paid_in_full():
    assert cart_total(prices(10, 4), "3for2") == Decimal("14")
    assert cart_total(prices(7), "3for2") == Decimal("7")


def test_an_empty_cart_totals_zero():
    assert cart_total([], "3for2") == Decimal("0")


def test_equal_prices():
    assert cart_total(prices(5, 5, 5, 5), "3for2") == Decimal("15")


def test_prices_with_cents():
    assert cart_total(prices("4.99", "1.50", "2.25"), "3for2") == Decimal("7.24")


def test_savings_of_the_promotion():
    assert savings(prices(2, 10, 4, 8, 6), "3for2") == Decimal("6")


def test_without_a_promotion_the_cart_is_unchanged():
    assert cart_total(prices(2, 10, 4, 8, 6)) == Decimal("30")


def test_the_other_promotions_are_unchanged():
    assert cart_total(prices("10.00", "5.00"), "10off") == Decimal("13.50")
    with pytest.raises(ValueError):
        cart_total(prices(2, 10, 4), "2for1")
