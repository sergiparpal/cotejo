import pytest

from httpclient.retry import retry


class Flaky:
    """Raises the given exceptions in turn, then returns "ok"."""

    def __init__(self, *errors):
        self.errors = list(errors)
        self.calls = 0

    def __call__(self):
        self.calls += 1
        if self.errors:
            raise self.errors.pop(0)
        return "ok"


def test_returns_at_once_when_the_call_succeeds():
    sleeps = []
    function = Flaky()
    assert retry(3, (ConnectionError,), 0.5, sleeps.append)(function)() == "ok"
    assert function.calls == 1
    assert sleeps == []


def test_retries_a_listed_exception_with_growing_sleeps():
    sleeps = []
    function = Flaky(ConnectionError("reset"), ConnectionError("reset"))
    assert retry(3, (ConnectionError,), 0.5, sleeps.append)(function)() == "ok"
    assert function.calls == 3
    assert sleeps == [0.5, 1.0]


def test_gives_up_after_the_last_attempt():
    sleeps = []
    function = Flaky(*(TimeoutError(f"attempt {n}") for n in range(1, 5)))
    with pytest.raises(TimeoutError, match="attempt 3"):
        retry(3, (TimeoutError,), 1.0, sleeps.append)(function)()
    assert function.calls == 3
    assert sleeps == [1.0, 2.0]


def test_does_not_retry_an_exception_that_is_not_listed():
    calls = []

    @retry(3, (ConnectionError,), 0.5, lambda seconds: None)
    def parse():
        calls.append(1)
        raise ValueError("bad payload")

    with pytest.raises(ValueError):
        parse()
    assert len(calls) == 1
