from decimal import Decimal

from ledgerly.invoices import Line, invoice_total


def test_single_line():
    assert invoice_total([Line("19.99", 3)]) == Decimal("59.97")


def test_lines_add_up():
    assert invoice_total([Line("19.99", 3), Line("5.00", 2)]) == Decimal("69.97")


def test_discount_in_percent():
    assert invoice_total([Line("20.00", 2, 10)]) == Decimal("36.00")


def test_empty_invoice():
    assert invoice_total([]) == Decimal("0.00")


def test_each_line_is_rounded_to_the_cent():
    lines = [Line("2.36", 1, 15), Line("5.96", 1, 15)]
    assert invoice_total(lines) == Decimal("7.08")
