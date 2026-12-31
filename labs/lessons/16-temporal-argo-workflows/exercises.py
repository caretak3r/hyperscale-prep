"""Lesson 16 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""


def run_with_retries(activity, max_attempts=5, initial_interval=1.0, backoff=2.0, deadline=60.0):
    """TODO 1: run an activity with retries, exponential backoff and a deadline."""
    raise NotImplementedError("TODO 1: implement run_with_retries in exercises.py")


def idempotent_apply(store, key, effect):
    """TODO 2: apply effect once per idempotency key."""
    raise NotImplementedError("TODO 2: implement idempotent_apply in exercises.py")


def promotion_gate(history):
    """TODO 3: PROMOTE, BLOCK or ALREADY_PROMOTED."""
    raise NotImplementedError("TODO 3: implement promotion_gate in exercises.py")
