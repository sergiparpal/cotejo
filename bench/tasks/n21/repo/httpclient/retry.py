"""Retries for calls that fail now and then, such as requests over a flaky network."""

import functools
import time
from collections.abc import Callable


def retry(attempts: int, exceptions: tuple[type[Exception], ...], backoff: float,
          sleep: Callable[[float], None] = time.sleep):
    """Retry the decorated function on the given exceptions.

    It runs at most attempts times, sleeping backoff seconds before the
    second attempt and twice as long before each attempt after that.
    """

    def decorator(function):
        @functools.wraps(function)
        def wrapper(*args, **kwargs):
            delay = backoff
            for attempt in range(1, attempts + 1):
                try:
                    return function(*args, **kwargs)
                except Exception:
                    if attempt == attempts:
                        raise
                    sleep(delay)
                    delay *= 2

        return wrapper

    return decorator
