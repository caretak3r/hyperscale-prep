"""Lesson 36 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""


def survivor_ready(survivor, release):
    """TODO 1: readiness gate for a failover survivor."""
    raise NotImplementedError("TODO 1: implement survivor_ready in exercises.py")


def shift_plan(survivor_capacity, survivor_load, failed_load):
    """TODO 2: how much load the survivor can absorb."""
    raise NotImplementedError("TODO 2: implement shift_plan in exercises.py")


def failover_rto(timeline, hysteresis=3):
    """TODO 3: RTO to SLO and failback hysteresis."""
    raise NotImplementedError("TODO 3: implement failover_rto in exercises.py")
