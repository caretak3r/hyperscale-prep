"""Lesson 4 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""


BANDS = {"prod": 3, "batch": 2, "best-effort": 1}


def schedule(pod, nodes):
    """TODO 1: place the pod, preempting strictly lower bands only if needed."""
    raise NotImplementedError("TODO 1: implement schedule in exercises.py")


def gang_schedule(gang, nodes):
    """TODO 2: place every worker of the gang, or none of them."""
    raise NotImplementedError("TODO 2: implement gang_schedule in exercises.py")


def pending_queue(pod):
    """TODO 3: return gated, backoff, unschedulable or active."""
    raise NotImplementedError("TODO 3: implement pending_queue in exercises.py")
