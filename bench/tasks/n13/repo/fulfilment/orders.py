"""Orders and the states they go through."""

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime

STATES = ("created", "paid", "shipped", "delivered", "cancelled")


class InvalidTransition(Exception):
    """An order cannot move to the state it was asked to move to."""


@dataclass
class Order:
    reference: str
    state: str = "created"
    history: list[tuple[str, str, datetime]] = field(default_factory=list)


def transition(order: Order, new_state: str, clock: Callable[[], datetime]) -> None:
    """Move the order to new_state and record the change in its history, at the time clock() gives."""
    if new_state not in STATES:
        raise InvalidTransition(f"{order.reference}: unknown state {new_state!r}")
    order.history.append((order.state, new_state, clock()))
    order.state = new_state


def last_change(order: Order) -> datetime | None:
    """Return when the order last changed state, or None if it never did."""
    return order.history[-1][2] if order.history else None
