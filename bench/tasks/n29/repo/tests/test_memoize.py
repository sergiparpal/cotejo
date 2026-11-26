from memo.lru import LRUCache
from memo.memoize import memoize


def test_memoize_computes_each_argument_once():
    calls = []

    @memoize(LRUCache(10))
    def square(n):
        calls.append(n)
        return n * n

    assert [square(3), square(3), square(4)] == [9, 9, 16]
    assert calls == [3, 4]
