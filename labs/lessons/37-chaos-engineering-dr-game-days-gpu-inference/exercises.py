"""Lesson 37 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""


def steady_state(sample, hypothesis):
    """TODO 1: check whether a sample meets the steady-state hypothesis."""
    raise NotImplementedError("TODO 1: implement steady_state in exercises.py")


def run_drill(samples, hypothesis, max_duration_min, abort_delay_min=1):
    """TODO 2: run a drill with automatic stop conditions."""
    raise NotImplementedError("TODO 2: implement run_drill in exercises.py")


def budget_spent(samples, slo=0.999, window_min=43200, allowed_fraction=0.1):
    """TODO 3: error budget consumed by drill samples."""
    raise NotImplementedError("TODO 3: implement budget_spent in exercises.py")
