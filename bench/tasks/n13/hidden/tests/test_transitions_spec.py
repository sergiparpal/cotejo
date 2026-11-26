from datetime import datetime

import pytest

from fulfilment.orders import InvalidTransition, Order, transition

MORNING = datetime(2026, 5, 4, 9, 0)
ALL_STATES = ("created", "paid", "shipped", "delivered", "cancelled")


def at_morning():
    return MORNING


def order_through(*states):
    order = Order("B-7")
    for state in states:
        transition(order, state, at_morning)
    return order


def assert_rejected(order, new_state):
    state, history = order.state, list(order.history)
    with pytest.raises(InvalidTransition):
        transition(order, new_state, at_morning)
    assert order.state == state
    assert order.history == history


def test_delivery_path_is_recorded_in_order():
    moments = iter([datetime(2026, 5, 4, 9, 0), datetime(2026, 5, 5, 14, 30), datetime(2026, 5, 7, 11, 15)])
    order = Order("B-7")
    for state in ("paid", "shipped", "delivered"):
        transition(order, state, lambda: next(moments))
    assert order.state == "delivered"
    assert order.history == [
        ("created", "paid", datetime(2026, 5, 4, 9, 0)),
        ("paid", "shipped", datetime(2026, 5, 5, 14, 30)),
        ("shipped", "delivered", datetime(2026, 5, 7, 11, 15)),
    ]


def test_cancel_before_payment():
    order = order_through("cancelled")
    assert order.state == "cancelled"
    assert order.history == [("created", "cancelled", MORNING)]


def test_cancel_after_payment():
    order = order_through("paid", "cancelled")
    assert order.state == "cancelled"
    assert order.history == [("created", "paid", MORNING), ("paid", "cancelled", MORNING)]


def test_steps_cannot_be_skipped():
    assert_rejected(order_through(), "shipped")
    assert_rejected(order_through(), "delivered")
    assert_rejected(order_through("paid"), "delivered")


def test_states_cannot_go_back():
    assert_rejected(order_through("paid"), "created")
    assert_rejected(order_through("paid", "shipped"), "paid")


def test_shipped_order_cannot_be_cancelled():
    assert_rejected(order_through("paid", "shipped"), "cancelled")


def test_staying_in_the_same_state():
    assert_rejected(order_through(), "created")
    assert_rejected(order_through("paid"), "paid")
    assert_rejected(order_through("paid", "shipped"), "shipped")


def test_delivered_is_final():
    for state in ALL_STATES:
        assert_rejected(order_through("paid", "shipped", "delivered"), state)


def test_cancelled_is_final():
    for state in ALL_STATES:
        assert_rejected(order_through("paid", "cancelled"), state)


def test_failed_transition_leaves_state_and_history():
    order = order_through("paid", "shipped")
    with pytest.raises(InvalidTransition):
        transition(order, "cancelled", at_morning)
    assert order.state == "shipped"
    assert order.history == [("created", "paid", MORNING), ("paid", "shipped", MORNING)]


def test_unknown_state_leaves_state_and_history():
    assert_rejected(order_through("paid"), "refunded")
