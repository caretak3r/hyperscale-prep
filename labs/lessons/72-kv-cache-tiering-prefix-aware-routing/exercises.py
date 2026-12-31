"""Lesson 72 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""


def tier_lookup(prefix, tiers, tier_latency_ms, recompute_ms):
    """TODO 1: tiered KV lookup."""
    raise NotImplementedError("TODO 1: implement tier_lookup in exercises.py")


def route_prefix(requests, replicas, policy, cache_slots=4):
    """TODO 2: prefix-aware routing with per-replica LRU caches."""
    raise NotImplementedError("TODO 2: implement route_prefix in exercises.py")


def simulate_tiers(accesses, sizes, tier_latency_ms, recompute_ms):
    """TODO 3: tiered KV cache simulation."""
    raise NotImplementedError("TODO 3: implement simulate_tiers in exercises.py")
