"""The products of the catalog."""

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Product:
    """A product of the catalog, with its price before VAT.

    The category is a path from the top of the catalog's tree, such as "food"
    or "books/fiction".
    """

    sku: str
    name: str
    price: Decimal
    category: str


def parse_catalog_line(line: str) -> Product:
    """Read a product from a line of the catalog export: sku; name; price; category."""
    sku, name, price, category = (field.strip() for field in line.split(";"))
    return Product(sku, name, Decimal(price), category)
