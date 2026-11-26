from decimal import Decimal

import pytest

from ledgerly.invoices import Line, invoice_total


def test_the_total_is_the_sum_of_the_rounded_lines():
    assert invoice_total([Line("2.36", 1, 15), Line("5.96", 1, 15)]) == Decimal("7.08")


def test_rounding_each_line_can_also_lower_the_total():
    assert invoice_total([Line("0.67", 1, 10), Line("0.67", 1, 10)]) == Decimal("1.20")


def test_half_a_cent_rounds_up():
    assert invoice_total([Line("1.25", 1, 10)]) == Decimal("1.13")


def test_half_a_cent_rounds_up_with_a_quantity():
    assert invoice_total([Line("0.35", 3, 50)]) == Decimal("0.53")


def test_half_cents_round_up_on_every_line():
    assert invoice_total([Line("1.25", 1, 10), Line("0.05", 1, 50)]) == Decimal("1.16")


def test_lines_without_discount_add_up():
    assert invoice_total([Line("19.99", 3), Line("5.00", 2)]) == Decimal("69.97")


def test_a_line_with_a_discount():
    assert invoice_total([Line("20.00", 2, 10)]) == Decimal("36.00")


def test_an_empty_invoice_is_zero():
    assert invoice_total([]) == Decimal("0")


def test_a_negative_quantity_is_rejected():
    with pytest.raises(ValueError):
        invoice_total([Line("4.00", -1)])


def test_a_negative_quantity_on_any_line_is_rejected():
    with pytest.raises(ValueError):
        invoice_total([Line("4.00", 2), Line("1.50", -3, 10)])
