"""Invoice lines and totals, in euros."""

from collections.abc import Iterable
from decimal import Decimal
from typing import NamedTuple

CENT = Decimal("0.01")


class Line(NamedTuple):
    """One line of an invoice: the unit price in euros, the quantity and a discount in percent."""

    unit_price: str
    quantity: int
    discount_percent: int = 0


def invoice_total(lines: Iterable[Line]) -> Decimal:
    """Return the total of an invoice in euros, to the cent."""
    total = Decimal(0)
    for unit_price, quantity, discount_percent in lines:
        total += Decimal(unit_price) * quantity * (100 - discount_percent) / 100
    return total.quantize(CENT)
