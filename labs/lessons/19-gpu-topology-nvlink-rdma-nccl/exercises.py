"""Lesson 19 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""


def link_bandwidth(a, b, topology):
    """TODO 1: bandwidth in GB/s between two GPUs based on topology."""
    raise NotImplementedError("TODO 1: implement link_bandwidth in exercises.py")


def collective_bandwidth(placement, topology):
    """TODO 2: minimum link bandwidth around the ring."""
    raise NotImplementedError("TODO 2: implement collective_bandwidth in exercises.py")


def best_placement(size, free_gpus, topology):
    """TODO 3: pick the placement with the highest collective bandwidth."""
    raise NotImplementedError("TODO 3: implement best_placement in exercises.py")
