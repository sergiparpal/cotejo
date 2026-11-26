"""Rate limiting of the gateway's clients."""

from collections.abc import Callable


class TokenBucket:
    """A bucket of request tokens that refills at a steady rate.

    Each request takes one token, so a full bucket lets a burst of capacity
    requests through. clock returns the current time in seconds.
    """

    def __init__(self, capacity: int, refill_per_second: float, clock: Callable[[], float]) -> None:
        if capacity < 1 or refill_per_second <= 0:
            raise ValueError("the capacity and the refill rate must be positive")
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self._clock = clock
        self._tokens = capacity
        self._updated = clock()

    def _refill(self) -> None:
        now = self._clock()
        self._tokens += int((now - self._updated) * self.refill_per_second)
        self._updated = now

    def allow(self) -> bool:
        """Take a token for one request. Return False, taking nothing, when there is none."""
        self._refill()
        if self._tokens >= 1:
            self._tokens -= 1
            return True
        return False
