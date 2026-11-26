import pytest

from jobqueue.priority import PriorityQueue


def test_lower_number_comes_out_first():
    queue = PriorityQueue()
    queue.push("nightly backup", 5)
    queue.push("page on-call", 1)
    queue.push("send report", 3)
    assert [queue.pop(), queue.pop(), queue.pop()] == ["page on-call", "send report", "nightly backup"]


def test_peek_does_not_remove():
    queue = PriorityQueue()
    queue.push("nightly backup", 5)
    queue.push("page on-call", 1)
    assert queue.peek() == "page on-call"
    assert len(queue) == 2


def test_pop_from_an_empty_queue_raises():
    with pytest.raises(IndexError):
        PriorityQueue().pop()


def test_equal_priorities_come_out_in_push_order():
    queue = PriorityQueue()
    queue.push({"job": "resize", "id": 1}, 2)
    queue.push({"job": "resize", "id": 2}, 2)
    assert queue.pop() == {"job": "resize", "id": 1}
    assert queue.pop() == {"job": "resize", "id": 2}
