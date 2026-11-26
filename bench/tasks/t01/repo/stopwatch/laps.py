"""Lap timing. Times are whole seconds since the stopwatch started."""


class LapTimer:
    """Splits the running time into laps, from the elapsed time at which each lap ends."""

    def __init__(self) -> None:
        self.laps: list[int] = []
        self._last_split = 0

    def split(self, elapsed: int) -> int:
        """End the current lap at the elapsed time and return the lap's length."""
        if elapsed < self._last_split:
            raise ValueError("a lap cannot end before the previous one")
        length = elapsed - self._last_split
        self.laps.append(length)
        self._last_split = elapsed
        return length

    def fastest(self) -> int | None:
        """The shortest lap so far, or None before the first split."""
        return min(self.laps, default=None)

    def total(self) -> int:
        """The elapsed time at the last split."""
        return self._last_split
