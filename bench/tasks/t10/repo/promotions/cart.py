"""Totals of the shopping carts, with the promotions the shop runs."""

from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")


def parse_price(text: str) -> Decimal:
    """Read a price as the back office types it, such as "4.50", "4,50" or "€4.50"."""
    return Decimal(text.strip().removeprefix("€").replace(",", "."))


def format_price(amount: Decimal) -> str:
    """A price as the shop shows it, such as "€4.50"."""
    return f"€{amount.quantize(CENT, rounding=ROUND_HALF_UP)}"


def cart_total(prices: list[Decimal], promotion: str | None = None) -> Decimal:
    """The total of a cart from the price of each item, with a promotion applied if one is given."""
    total = sum(prices, Decimal("0"))
    if promotion is None:
        return total
    if promotion == "10off":
        return (total * Decimal("0.90")).quantize(CENT, rounding=ROUND_HALF_UP)
    raise ValueError(f"unknown promotion: {promotion}")


def savings(prices: list[Decimal], promotion: str) -> Decimal:
    """How much a promotion takes off the total of a cart."""
    return cart_total(prices) - cart_total(prices, promotion)
