import pytest

from jobqueue.priority import PriorityQueue


def drain(queue):
    return [queue.pop() for _ in range(len(queue))]


def test_jobs_that_do_not_compare_can_share_a_priority():
    queue = PriorityQueue()
    for n in range(5):
        queue.push({"id": n}, 1)
    assert drain(queue) == [{"id": n} for n in range(5)]


def test_equal_priorities_keep_push_order_for_comparable_jobs_too():
    queue = PriorityQueue()
    for name in ["delta", "alpha", "charlie", "bravo"]:
        queue.push(name, 7)
    assert drain(queue) == ["delta", "alpha", "charlie", "bravo"]
    for number in [30, 10, 20]:
        queue.push(number, 0)
    assert drain(queue) == [30, 10, 20]


def test_priority_first_then_push_order():
    queue = PriorityQueue()
    jobs = [("e1", 3), ("a1", 1), ("e2", 3), ("c1", 2), ("a2", 1), ("c2", 2), ("e3", 3), ("a3", 1)]
    for name, priority in jobs:
        queue.push({"name": name}, priority)
    assert [job["name"] for job in drain(queue)] == ["a1", "a2", "a3", "c1", "c2", "e1", "e2", "e3"]


def test_push_order_holds_across_pops():
    queue = PriorityQueue()
    queue.push({"id": 1}, 4)
    queue.push({"id": 2}, 4)
    assert queue.pop() == {"id": 1}
    queue.push({"id": 3}, 4)
    queue.push({"id": 0}, 0)
    assert drain(queue) == [{"id": 0}, {"id": 2}, {"id": 3}]


def test_peek_returns_what_pop_would_return():
    queue = PriorityQueue()
    queue.push({"id": 1}, 2)
    queue.push({"id": 2}, 2)
    assert queue.peek() == {"id": 1}
    assert len(queue) == 2
    assert queue.pop() == {"id": 1}
    assert queue.peek() == {"id": 2}
    assert queue.pop() == {"id": 2}


def test_negative_priorities_are_more_urgent():
    queue = PriorityQueue()
    queue.push("routine", 0)
    queue.push("urgent", -5)
    assert queue.peek() == "urgent"
    assert queue.pop() == "urgent"


def test_empty_queue_raises_index_error():
    queue = PriorityQueue()
    with pytest.raises(IndexError):
        queue.pop()
    with pytest.raises(IndexError):
        queue.peek()
    queue.push({"id": 1}, 1)
    queue.pop()
    with pytest.raises(IndexError):
        queue.peek()
    with pytest.raises(IndexError):
        queue.pop()


def test_len_counts_the_jobs_waiting():
    queue = PriorityQueue()
    assert len(queue) == 0
    queue.push({"id": 1}, 1)
    queue.push({"id": 2}, 1)
    assert len(queue) == 2
    queue.pop()
    assert len(queue) == 1
