"""Lesson 30 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""


def loader_throughput(tier_gbps, workers, per_worker_limit_gbps, decode_limit_gbps):
    """TODO 1: effective data loader throughput in GB/s."""
    raise NotImplementedError("TODO 1: implement loader_throughput in exercises.py")


def stall_fraction(batch_gb, throughput_gbps, compute_seconds):
    """TODO 2: GPU stall caused by data loading."""
    raise NotImplementedError("TODO 2: implement stall_fraction in exercises.py")


def cache_hit_rate(accesses, cache_samples):
    """TODO 3: LRU cache hit rate for a sample access trace."""
    raise NotImplementedError("TODO 3: implement cache_hit_rate in exercises.py")
