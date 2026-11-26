import pytest

from catalog.pages import page_of, paginate

PRODUCTS = [f"product-{number}" for number in range(1, 12)]


def test_first_page():
    first = paginate(PRODUCTS, 1, 5)
    assert first.items == PRODUCTS[:5]
    assert first.total_pages == 3
    assert first.has_next and not first.has_prev


def test_last_page_is_partial():
    last = paginate(PRODUCTS, 3, 5)
    assert last.items == ["product-11"]
    assert not last.has_next and last.has_prev


def test_page_zero_is_rejected():
    with pytest.raises(ValueError):
        paginate(PRODUCTS, 0, 5)


def test_page_of_an_item():
    assert page_of(0, 5) == 1
    assert page_of(4, 5) == 1
    assert page_of(5, 5) == 2


def test_exact_multiple_of_the_page_size():
    assert paginate(PRODUCTS[:10], 1, 5).total_pages == 2
