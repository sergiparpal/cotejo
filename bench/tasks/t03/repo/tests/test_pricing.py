from decimal import Decimal

from checkout.pricing import order_total, price_with_vat
from checkout.products import Product

OLIVE_OIL = Product("F-102", "Olive oil", Decimal("8.50"), "food")
MUG = Product("K-310", "Enamel mug", Decimal("3.25"), "kitchen/mugs")
DUNE_EBOOK = Product("E-311", "Dune (ebook)", Decimal("6.99"), "media/ebooks")
DUNE = Product("B-207", "Dune", Decimal("12.50"), "books/fiction")


def test_food_pays_vat():
    assert price_with_vat(OLIVE_OIL) == Decimal("10.20")


def test_vat_is_rounded_to_the_cent():
    assert price_with_vat(DUNE_EBOOK) == Decimal("8.39")


def test_books_are_exempt_from_vat():
    assert price_with_vat(DUNE) == Decimal("12.50")


def test_order_total_counts_each_quantity():
    assert order_total([(OLIVE_OIL, 2), (MUG, 3)]) == Decimal("32.10")
