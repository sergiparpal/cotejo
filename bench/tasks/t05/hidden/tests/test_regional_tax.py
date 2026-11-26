from decimal import Decimal

import pytest

from invoicer.invoices import invoice_total
from invoicer.models import Customer, Invoice, Line, Sale
from invoicer.receipts import receipt_lines
from invoicer.tax import compute_tax


def basket() -> list[Line]:
    return [Line("Coffee beans", 2, Decimal("8.50")), Line("Mug", 1, Decimal("6.00"))]


def test_compute_tax_uses_the_rate_of_the_region():
    assert compute_tax(Decimal("100.00"), "north") == Decimal("20.00")
    assert compute_tax(Decimal("100.00"), "south") == Decimal("10.00")
    assert compute_tax(Decimal("100.00"), "islands") == Decimal("7.00")


def test_tax_is_still_rounded_half_up_to_the_cent():
    assert compute_tax(Decimal("0.50"), "islands") == Decimal("0.04")


def test_an_unknown_region_raises_key_error():
    with pytest.raises(KeyError):
        compute_tax(Decimal("10.00"), "atlantis")


def test_receipt_for_a_customer_in_the_south():
    lines = receipt_lines(Sale(Customer("Ana", "south"), basket()))
    assert lines[-3:] == ["Subtotal: 23.00", "Tax: 2.30", "Total: 25.30"]


def test_receipt_for_a_customer_in_the_islands():
    lines = receipt_lines(Sale(Customer("Iker", "islands"), basket()))
    assert lines[-3:] == ["Subtotal: 23.00", "Tax: 1.61", "Total: 24.61"]


def test_receipt_for_a_customer_in_the_north():
    lines = receipt_lines(Sale(Customer("Nora", "north"), basket()))
    assert lines[-3:] == ["Subtotal: 23.00", "Tax: 4.60", "Total: 27.60"]


def test_receipt_still_lists_each_item():
    lines = receipt_lines(Sale(Customer("Ana", "south"), basket()))
    assert lines[:2] == ["2 x Coffee beans: 17.00", "1 x Mug: 6.00"]


def test_invoice_for_a_customer_in_the_islands():
    invoice = Invoice("2026-010", Customer("Isla Verde SL", "islands"), [Line("Consulting", 1, Decimal("200.00"))])
    assert invoice_total(invoice) == Decimal("214.00")


def test_invoice_for_a_customer_in_the_north():
    invoice = Invoice("2026-011", Customer("Acme Ltd", "north"), [Line("Consulting", 1, Decimal("200.00"))])
    assert invoice_total(invoice) == Decimal("240.00")
