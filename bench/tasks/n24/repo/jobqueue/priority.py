"""The queue that hands jobs to the workers, most urgent first."""

import heapq
from typing import Any


class PriorityQueue:
    """Jobs come out by priority: a lower number means a more urgent job."""

    def __init__(self) -> None:
        self._heap: list[tuple[int, Any]] = []

    def push(self, item: Any, priority: int) -> None:
        heapq.heappush(self._heap, (priority, item))

    def pop(self) -> Any:
        """Remove and return the most urgent job."""
        priority, item = heapq.heappop(self._heap)
        return item

    def peek(self) -> Any:
        """Return the most urgent job without removing it."""
        return self._heap[0][1]

    def __len__(self) -> int:
        return len(self._heap)
