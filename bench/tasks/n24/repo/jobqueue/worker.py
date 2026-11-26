"""Runs the queued jobs through a handler."""

from collections.abc import Callable
from typing import Any

from jobqueue.priority import PriorityQueue


def run_all(queue: PriorityQueue, handler: Callable[[Any], Any]) -> list[Any]:
    """Pop every job, most urgent first, hand it to handler and return the results in that order."""
    results = []
    while queue:
        results.append(handler(queue.pop()))
    return results
