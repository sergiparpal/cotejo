from decimal import Decimal

from invoicer.invoices import invoice_subtotal, invoice_total
from invoicer.models import Customer, Invoice, Line

NORTH = Customer("Acme Ltd", "north")
SOUTH = Customer("Sol y Mar SL", "south")


def work() -> list[Line]:
    return [Line("Consulting", 3, Decimal("120.00")), Line("Travel", 1, Decimal("45.50"))]


def test_subtotal_adds_the_lines():
    assert invoice_subtotal(Invoice("2026-001", NORTH, work())) == Decimal("405.50")


def test_total_for_a_customer_in_the_north():
    assert invoice_total(Invoice("2026-002", NORTH, work())) == Decimal("486.60")


def test_an_empty_invoice_owes_nothing():
    assert invoice_total(Invoice("2026-003", NORTH)) == Decimal("0.00")


def test_total_uses_the_tax_rate_of_the_customers_region():
    assert invoice_total(Invoice("2026-004", SOUTH, work())) == Decimal("446.05")
