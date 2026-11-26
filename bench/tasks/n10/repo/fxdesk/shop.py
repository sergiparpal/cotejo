"""The shop's catalogue, priced in the customer's currency."""

from dataclasses import dataclass
from decimal import Decimal

from fxdesk.rates import convert


@dataclass(frozen=True)
class Product:
    name: str
    price: Decimal
    currency: str


def price_in(product: Product, currency: str) -> Decimal:
    """The product's price in the given currency."""
    return convert(product.price, product.currency, currency)


def format_money(amount: Decimal, currency: str) -> str:
    """Write an amount with two decimals and its currency code, such as "17.00 GBP"."""
    return f"{amount:.2f} {currency}"
