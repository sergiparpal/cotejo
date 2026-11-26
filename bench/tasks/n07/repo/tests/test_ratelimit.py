import pytest

from gateway.ratelimit import TokenBucket


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


def test_a_new_bucket_allows_a_burst():
    bucket = TokenBucket(3, 1, FakeClock())
    assert [bucket.allow() for _ in range(4)] == [True, True, True, False]


def test_tokens_come_back_over_time():
    clock = FakeClock()
    bucket = TokenBucket(2, 1, clock)
    bucket.allow()
    bucket.allow()
    clock.advance(1)
    assert [bucket.allow(), bucket.allow()] == [True, False]


def test_parameters_must_be_positive():
    with pytest.raises(ValueError):
        TokenBucket(0, 1, FakeClock())
    with pytest.raises(ValueError):
        TokenBucket(3, 0, FakeClock())


def test_a_long_idle_period_allows_at_most_capacity_requests():
    clock = FakeClock()
    bucket = TokenBucket(3, 1, clock)
    clock.advance(60)
    assert sum(bucket.allow() for _ in range(10)) == 3
