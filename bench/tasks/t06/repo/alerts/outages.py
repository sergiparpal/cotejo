"""Alerts for the on-call team when a monitored service goes down."""

from alerts.notify import Notification, send


def outage_alert(service: str, on_call: list[str], minutes_down: int) -> Notification:
    """Tell the on-call team that a service is down."""
    return send(f"{service} has been down for {minutes_down} min", on_call)
