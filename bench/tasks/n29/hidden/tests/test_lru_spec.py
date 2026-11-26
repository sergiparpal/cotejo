import pytest

from memo.lru import LRUCache


def filled(maxsize, *keys):
    cache = LRUCache(maxsize)
    for key in keys:
        cache.put(key, key.upper())
    return cache


def test_a_hit_makes_the_key_the_most_recently_used():
    cache = filled(3, "a", "b", "c")
    assert cache.get("a") == "A"
    assert cache.get("b") == "B"
    cache.put("d", "D")
    assert cache.get("c") is None
    assert [cache.get(key) for key in "abd"] == ["A", "B", "D"]


def test_overwriting_a_key_makes_it_the_most_recently_used():
    cache = filled(2, "a", "b")
    cache.put("a", "new")
    cache.put("c", "C")
    assert cache.get("b") is None
    assert cache.get("a") == "new"
    assert cache.get("c") == "C"


def test_overwriting_a_key_in_a_full_cache_evicts_nothing():
    cache = filled(2, "a", "b")
    cache.put("b", "new")
    assert len(cache) == 2
    assert cache.get("a") == "A"
    assert cache.get("b") == "new"


def test_a_miss_changes_nothing():
    cache = filled(2, "a", "b")
    assert cache.get("z") is None
    assert cache.get("z", "default") == "default"
    assert len(cache) == 2
    cache.put("c", "C")
    assert cache.get("a") is None
    assert cache.get("b") == "B"


def test_a_mixed_sequence():
    cache = LRUCache(2)
    cache.put(1, "one")
    cache.put(2, "two")
    assert cache.get(1) == "one"
    cache.put(3, "three")
    assert cache.get(2) is None
    cache.put(4, "four")
    assert cache.get(1) is None
    assert cache.get(3) == "three"
    assert cache.get(4) == "four"


def test_size_never_goes_over_maxsize():
    cache = LRUCache(3)
    for n in range(10):
        cache.put(n, n)
        assert len(cache) == min(n + 1, 3)
    assert [cache.get(n) for n in (7, 8, 9)] == [7, 8, 9]


def test_maxsize_one_keeps_only_the_last_key():
    cache = filled(1, "a", "b")
    assert len(cache) == 1
    assert cache.get("a") is None
    assert cache.get("b") == "B"


def test_maxsize_zero_stores_nothing():
    cache = LRUCache(0)
    cache.put("a", 1)
    cache.put("b", 2)
    assert len(cache) == 0
    assert cache.get("a") is None


def test_negative_maxsize_raises():
    with pytest.raises(ValueError):
        LRUCache(-1)
