from decimal import Decimal

from checkout.pricing import order_total, price_with_vat, vat
from checkout.products import Product


def product(category: str, price: str = "10.00") -> Product:
    return Product("X-1", "Item", Decimal(price), category)


def test_the_books_category_is_exempt():
    assert vat(product("books")) == 0
    assert price_with_vat(product("books")) == Decimal("10.00")


def test_a_subcategory_of_books_is_exempt():
    assert vat(product("books/fiction", "12.50")) == 0
    assert price_with_vat(product("books/fiction", "12.50")) == Decimal("12.50")


def test_a_deeper_subcategory_of_books_is_exempt():
    assert price_with_vat(product("books/fiction/classics", "8.00")) == Decimal("8.00")


def test_ebooks_still_pay_vat():
    assert price_with_vat(product("media/ebooks", "6.99")) == Decimal("8.39")


def test_stationery_still_pays_vat():
    assert price_with_vat(product("stationery/notebooks")) == Decimal("12.00")


def test_bookshelves_still_pay_vat():
    assert price_with_vat(product("bookshelves", "50.00")) == Decimal("60.00")


def test_food_still_pays_vat():
    assert vat(product("food", "8.50")) == Decimal("1.70")


def test_order_total_with_books_and_other_products():
    lines = [(product("books/fiction", "12.50"), 2), (product("food", "8.50"), 1)]
    assert order_total(lines) == Decimal("35.20")
