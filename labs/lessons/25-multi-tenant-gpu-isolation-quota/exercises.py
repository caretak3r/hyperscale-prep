"""Lesson 25 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""


def allocate_fair(capacity, tenants):
    """TODO 1: guarantees plus fair sharing of idle capacity."""
    raise NotImplementedError("TODO 1: implement allocate_fair in exercises.py")


def noisy_neighbors(samples, spike_ratio=1.5, degrade_ratio=1.3):
    """TODO 2: tenants whose spike coincides with others' degradation."""
    raise NotImplementedError("TODO 2: implement noisy_neighbors in exercises.py")


def borrow_reclaim(allocations, tenants, newcomer):
    """TODO 3: reclaim borrowed capacity for a tenant returning to its guarantee."""
    raise NotImplementedError("TODO 3: implement borrow_reclaim in exercises.py")
