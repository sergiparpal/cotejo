from gateway.ratelimit import TokenBucket


class FakeClock:
    def __init__(self, now: float = 0.0) -> None:
        self.now = now

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


def requests(bucket: TokenBucket, count: int) -> list[bool]:
    return [bucket.allow() for _ in range(count)]


def test_a_bucket_starts_full():
    bucket = TokenBucket(4, 1, FakeClock())
    assert requests(bucket, 5) == [True, True, True, True, False]


def test_a_long_idle_period_allows_at_most_capacity_requests():
    clock = FakeClock()
    bucket = TokenBucket(3, 1, clock)
    clock.advance(60)
    assert requests(bucket, 10) == [True] * 3 + [False] * 7


def test_a_partial_refill_is_capped_too():
    clock = FakeClock()
    bucket = TokenBucket(2, 1, clock)
    bucket.allow()
    clock.advance(5)
    assert requests(bucket, 3) == [True, True, False]


def test_idle_time_is_not_banked_for_later():
    clock = FakeClock()
    bucket = TokenBucket(5, 1, clock)
    clock.advance(10)
    assert requests(bucket, 6) == [True] * 5 + [False]
    clock.advance(1)
    assert requests(bucket, 2) == [True, False]


def test_fractions_of_a_token_add_up():
    clock = FakeClock()
    bucket = TokenBucket(1, 1, clock)
    assert bucket.allow()
    clock.advance(0.5)
    assert not bucket.allow()
    clock.advance(0.5)
    assert bucket.allow()


def test_a_slow_rate_lets_one_poll_in_two_through():
    clock = FakeClock()
    bucket = TokenBucket(1, 0.5, clock)
    assert bucket.allow()
    allowed = []
    for _ in range(6):
        clock.advance(1)
        allowed.append(bucket.allow())
    assert allowed == [False, True, False, True, False, True]


def test_the_remainder_is_kept_after_taking_a_token():
    clock = FakeClock()
    bucket = TokenBucket(2, 1, clock)
    requests(bucket, 2)
    clock.advance(1.5)
    assert requests(bucket, 2) == [True, False]
    clock.advance(0.5)
    assert bucket.allow()


def test_refused_requests_do_not_go_below_zero():
    clock = FakeClock()
    bucket = TokenBucket(1, 1, clock)
    assert bucket.allow()
    assert requests(bucket, 5) == [False] * 5
    clock.advance(1)
    assert bucket.allow()


def test_the_refill_follows_the_rate():
    clock = FakeClock()
    bucket = TokenBucket(10, 4, clock)
    requests(bucket, 10)
    clock.advance(0.25)
    assert requests(bucket, 2) == [True, False]
    clock.advance(1)
    assert requests(bucket, 5) == [True] * 4 + [False]


def test_the_clock_need_not_start_at_zero():
    clock = FakeClock(1_000_000.0)
    bucket = TokenBucket(2, 1, clock)
    assert requests(bucket, 3) == [True, True, False]
    clock.advance(1)
    assert requests(bucket, 2) == [True, False]
