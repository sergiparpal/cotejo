from jobqueue.priority import PriorityQueue
from jobqueue.worker import run_all


def test_run_all_hands_every_job_to_the_handler_by_priority():
    queue = PriorityQueue()
    queue.push("thumbnail", 2)
    queue.push("invoice", 1)
    assert run_all(queue, str.upper) == ["INVOICE", "THUMBNAIL"]
    assert len(queue) == 0
