import pytest

from httpclient.retry import retry


def failing(*errors):
    """A function that raises errors in turn, recording every call, and then returns "done"."""
    calls = []

    def function(*args, **kwargs):
        calls.append((args, kwargs))
        if len(calls) <= len(errors):
            raise errors[len(calls) - 1]
        return "done"

    return function, calls


def test_an_exception_that_is_not_listed_propagates_without_sleeping():
    sleeps = []
    function, calls = failing(ValueError("bad"), ValueError("bad"))
    with pytest.raises(ValueError):
        retry(4, (ConnectionError, TimeoutError), 0.5, sleeps.append)(function)()
    assert len(calls) == 1
    assert sleeps == []


def test_a_listed_exception_then_one_that_is_not_listed():
    sleeps = []
    function, calls = failing(ConnectionError("reset"), KeyError("id"), ConnectionError("reset"))
    with pytest.raises(KeyError):
        retry(4, (ConnectionError,), 0.25, sleeps.append)(function)()
    assert len(calls) == 2
    assert sleeps == [0.25]


def test_every_listed_type_is_retried():
    sleeps = []
    function, calls = failing(ConnectionError("reset"), TimeoutError("slow"))
    assert retry(3, (ConnectionError, TimeoutError), 1.0, sleeps.append)(function)() == "done"
    assert len(calls) == 3
    assert sleeps == [1.0, 2.0]


def test_at_most_attempts_calls_with_doubling_sleeps():
    sleeps = []
    errors = [TimeoutError(f"attempt {n}") for n in range(1, 7)]
    function, calls = failing(*errors)
    with pytest.raises(TimeoutError) as raised:
        retry(5, (TimeoutError,), 0.5, sleeps.append)(function)()
    assert len(calls) == 5
    assert sleeps == [0.5, 1.0, 2.0, 4.0]
    assert raised.value is errors[4]


def test_a_single_attempt_never_sleeps():
    sleeps = []
    function, calls = failing(ConnectionError("reset"))
    with pytest.raises(ConnectionError):
        retry(1, (ConnectionError,), 0.5, sleeps.append)(function)()
    assert len(calls) == 1
    assert sleeps == []


def test_attempts_below_one_raise_when_the_decorator_is_created():
    with pytest.raises(ValueError):
        retry(0, (ConnectionError,), 0.5, lambda seconds: None)
    with pytest.raises(ValueError):
        retry(-2, (ConnectionError,), 0.5, lambda seconds: None)


def test_every_attempt_gets_the_same_arguments():
    sleeps = []
    function, calls = failing(ConnectionError("reset"))
    assert retry(2, (ConnectionError,), 0.5, sleeps.append)(function)("/users", page=2) == "done"
    assert calls == [(("/users",), {"page": 2}), (("/users",), {"page": 2})]
