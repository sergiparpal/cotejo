"""Memoization of pure functions on top of an LRUCache."""

import functools
from collections.abc import Callable
from typing import Any

from memo.lru import LRUCache

_MISSING = object()


def memoize(cache: LRUCache) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Remember the results of the decorated function in cache, keyed by its positional arguments."""

    def decorator(function: Callable[..., Any]) -> Callable[..., Any]:
        @functools.wraps(function)
        def wrapper(*args: Any) -> Any:
            result = cache.get(args, _MISSING)
            if result is _MISSING:
                result = function(*args)
                cache.put(args, result)
            return result

        return wrapper

    return decorator
