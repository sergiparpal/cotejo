"""Shipping prices for the checkout page."""

from decimal import ROUND_HALF_UP, Decimal

# (weight limit in kg, price) for each bracket, lightest first.
BRACKETS = [(Decimal("1"), Decimal("4.50")), (Decimal("5"), Decimal("7.90")), (Decimal("20"), Decimal("15.00"))]
PER_EXTRA_KG = Decimal("0.80")
SURCHARGES = {"A": Decimal("0"), "B": Decimal("0.20")}
CENT = Decimal("0.01")


def shipping_cost(weight_kg: Decimal, zone: str) -> Decimal:
    """The price of shipping a parcel of weight_kg to zone."""
    if weight_kg <= 0:
        raise ValueError("a parcel must weigh more than 0 kg")
    if zone not in SURCHARGES:
        raise ValueError(f"no shipping to zone {zone!r}")
    for limit, price in BRACKETS:
        if weight_kg < limit:
            base = price
            break
    else:
        heaviest, price = BRACKETS[-1]
        base = price + PER_EXTRA_KG * int(weight_kg - heaviest)
    return (base * (1 + SURCHARGES[zone])).quantize(CENT, rounding=ROUND_HALF_UP)
