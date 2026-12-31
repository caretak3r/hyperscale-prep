"""Lesson 38 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""


def gpus_needed(demand_tokens_per_s, tokens_per_s_per_gpu_at_slo, headroom=0.2):
    """TODO 1: GPUs needed to serve demand at SLO with headroom."""
    raise NotImplementedError("TODO 1: implement gpus_needed in exercises.py")


def forecast_plan(forecast, reserve_for_failover=0.0):
    """TODO 2: reserved floor, planned capacity and burst capacity."""
    raise NotImplementedError("TODO 2: implement forecast_plan in exercises.py")


def mix_cost(plan, prices, hours=730):
    """TODO 3: monthly cost of reservation strategies."""
    raise NotImplementedError("TODO 3: implement mix_cost in exercises.py")
