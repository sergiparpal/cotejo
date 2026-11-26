from orders import order_total


def test_order_total():
    assert order_total([(3, 2), (5, 1)]) == 11
