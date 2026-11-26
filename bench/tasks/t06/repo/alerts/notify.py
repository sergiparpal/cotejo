"""Sending notifications. Each one waits in the outbox until the delivery worker drains it."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Notification:
    message: str
    recipients: tuple[str, ...]


class Outbox:
    """The notifications waiting for the delivery worker, oldest first."""

    def __init__(self) -> None:
        self.pending: list[Notification] = []

    def add(self, notification: Notification) -> None:
        self.pending.append(notification)

    def drain(self) -> list[Notification]:
        """Hand every pending notification to the worker and empty the outbox."""
        drained, self.pending = self.pending, []
        return drained


outbox = Outbox()


def send(message: str, recipients: list[str]) -> Notification:
    """Queue a message for some recipients and return the notification."""
    if not recipients:
        raise ValueError("a notification needs at least one recipient")
    notification = Notification(message, tuple(recipients))
    outbox.add(notification)
    return notification
