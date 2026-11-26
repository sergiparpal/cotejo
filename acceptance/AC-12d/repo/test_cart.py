from cart import count_items

SAMPLE_CART = [("apple", 10)]


def test_count_items():
    assert count_items(SAMPLE_CART) == 10
