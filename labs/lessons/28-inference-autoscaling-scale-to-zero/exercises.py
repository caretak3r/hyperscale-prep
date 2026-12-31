"""Lesson 28 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""


def desired_replicas(queued_tokens, target_tokens_per_replica, min_replicas=1, max_replicas=20):
    """TODO 1: desired replicas from queued tokens."""
    raise NotImplementedError("TODO 1: implement desired_replicas in exercises.py")


def simulate_autoscaler(demand, per_replica_capacity, cold_start_steps, count_pending, scale_down_delay=3, initial=1):
    """TODO 2: simulate autoscaling with cold starts."""
    raise NotImplementedError("TODO 2: implement simulate_autoscaler in exercises.py")


def scale_to_zero(requests_per_step, idle_steps_before_zero, cold_start_steps, warm_pool):
    """TODO 3: scale-to-zero behavior and cold-start impact."""
    raise NotImplementedError("TODO 3: implement scale_to_zero in exercises.py")
