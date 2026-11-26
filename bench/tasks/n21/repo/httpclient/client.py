"""A client for the status API, whose server drops connections now and then."""

import json
import time
from collections.abc import Callable

from httpclient.retry import retry

NETWORK_ERRORS = (ConnectionError, TimeoutError)


class Client:
    """Fetches JSON documents through transport, a function from a URL to the body of its response."""

    def __init__(self, transport: Callable[[str], str], attempts: int = 3, backoff: float = 0.5,
                 sleep: Callable[[float], None] = time.sleep) -> None:
        self._fetch = retry(attempts, NETWORK_ERRORS, backoff, sleep)(transport)

    def get_json(self, url: str) -> object:
        return json.loads(self._fetch(url))
