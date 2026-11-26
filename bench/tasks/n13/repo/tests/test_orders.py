from datetime import datetime

import pytest

from fulfilment.orders import InvalidTransition, Order, last_change, transition

NOON = datetime(2026, 5, 4, 12, 0)


def clock():
    return NOON


def test_new_order():
    order = Order("A-100")
    assert order.state == "created"
    assert order.history == []
    assert last_change(order) is None


def test_pay_an_order():
    order = Order("A-100")
    transition(order, "paid", clock)
    assert order.state == "paid"
    assert order.history == [("created", "paid", NOON)]
    assert last_change(order) == NOON


def test_unknown_state():
    order = Order("A-100")
    with pytest.raises(InvalidTransition):
        transition(order, "lost", clock)
    assert order.state == "created"


def test_cancelled_order_cannot_be_shipped():
    order = Order("A-100")
    transition(order, "cancelled", clock)
    with pytest.raises(InvalidTransition):
        transition(order, "shipped", clock)
