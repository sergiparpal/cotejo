from decimal import Decimal

from checkout.products import Product, parse_catalog_line


def test_parse_catalog_line():
    product = parse_catalog_line("B-207; Dune; 12.50; books/fiction")
    assert product == Product("B-207", "Dune", Decimal("12.50"), "books/fiction")
