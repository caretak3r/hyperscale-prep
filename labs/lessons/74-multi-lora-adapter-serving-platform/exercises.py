"""Lesson 74 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""


def adapter_memory_mb(hidden, layers, rank, targets=2, bytes_per_param=2):
    """TODO 1: LoRA adapter memory estimate."""
    raise NotImplementedError("TODO 1: implement adapter_memory_mb in exercises.py")


def simulate_residency(requests, slots, load_ms=50, hit_ms=0):
    """TODO 2: adapter residency with LRU eviction."""
    raise NotImplementedError("TODO 2: implement simulate_residency in exercises.py")


def route_adapters(requests, replicas, slots, policy):
    """TODO 3: adapter-affinity routing."""
    raise NotImplementedError("TODO 3: implement route_adapters in exercises.py")
