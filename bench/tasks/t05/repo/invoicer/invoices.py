"""Invoices for account customers."""

from decimal import Decimal

from invoicer.models import Invoice
from invoicer.tax import compute_tax


def invoice_subtotal(invoice: Invoice) -> Decimal:
    """The sum of the invoice's lines, before tax."""
    return sum((line.amount for line in invoice.lines), Decimal("0"))


def invoice_total(invoice: Invoice) -> Decimal:
    """What the customer owes for an invoice, tax included."""
    subtotal = invoice_subtotal(invoice)
    return subtotal + compute_tax(subtotal)
