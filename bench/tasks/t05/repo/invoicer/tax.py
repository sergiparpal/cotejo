"""Tax on the amounts the invoicer bills."""

from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")
TAX_RATE = Decimal("0.20")

# Tax rate of each customer region, as published by the finance team.
REGION_RATES = {
    "north": Decimal("0.20"),
    "south": Decimal("0.10"),
    "islands": Decimal("0.07"),
}


def compute_tax(amount: Decimal) -> Decimal:
    """The tax on an amount, rounded half up to the cent."""
    return (amount * TAX_RATE).quantize(CENT, rounding=ROUND_HALF_UP)
