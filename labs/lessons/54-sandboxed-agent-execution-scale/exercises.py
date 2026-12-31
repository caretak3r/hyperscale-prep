"""Lesson 54 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""


def simulate_pool(claims, pool_target, refill_per_step=1, warm_ms=200, cold_ms=40000):
    """TODO 1: warm pool simulation."""
    raise NotImplementedError("TODO 1: implement simulate_pool in exercises.py")


def stale_members(members, template_hash, policy):
    """TODO 2: stale warm pool members after a template change."""
    raise NotImplementedError("TODO 2: implement stale_members in exercises.py")


def pool_cost(strategy, claims_per_hour, idle_hours_cost, cold_cost, snapshot_cost=0.0, warm_pool_size=0, startup_s=0.0):
    """TODO 3: cost and startup latency per strategy."""
    raise NotImplementedError("TODO 3: implement pool_cost in exercises.py")
