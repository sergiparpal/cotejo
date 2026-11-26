"""Prices at checkout, VAT included."""

from decimal import ROUND_HALF_UP, Decimal

from checkout.products import Product

VAT_RATE = Decimal("0.20")
CENT = Decimal("0.01")


def vat(product: Product) -> Decimal:
    """The VAT on one unit of a product, rounded to the cent."""
    return (product.price * VAT_RATE).quantize(CENT, rounding=ROUND_HALF_UP)


def price_with_vat(product: Product) -> Decimal:
    """What the customer pays for one unit of a product."""
    return product.price + vat(product)


def order_total(lines: list[tuple[Product, int]]) -> Decimal:
    """The total of an order, from its lines of product and quantity."""
    return sum((price_with_vat(product) * quantity for product, quantity in lines), Decimal("0"))
