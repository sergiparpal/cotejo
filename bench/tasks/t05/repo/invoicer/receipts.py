"""Printed receipts for sales at the till."""

from decimal import Decimal

from invoicer.models import Sale
from invoicer.tax import compute_tax


def receipt_lines(sale: Sale) -> list[str]:
    """The lines of a sale's receipt: one per item, then the subtotal, the tax and the total."""
    lines = [f"{line.quantity} x {line.description}: {line.amount}" for line in sale.lines]
    subtotal = sum((line.amount for line in sale.lines), Decimal("0"))
    tax = compute_tax(subtotal)
    lines += [f"Subtotal: {subtotal}", f"Tax: {tax}", f"Total: {subtotal + tax}"]
    return lines
