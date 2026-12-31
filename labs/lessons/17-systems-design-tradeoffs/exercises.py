"""Lesson 17 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""


def score_options(options, weights):
    """TODO 1: return options ranked by weighted score."""
    raise NotImplementedError("TODO 1: implement score_options in exercises.py")


def error_budget(slo, window_days, downtime_minutes, cells=1, shared_failure_fraction=0.0):
    """TODO 2: error budget, consumption and fleet availability."""
    raise NotImplementedError("TODO 2: implement error_budget in exercises.py")


def canary_gate(canary, baseline, limits):
    """TODO 3: decide whether to promote a canary."""
    raise NotImplementedError("TODO 3: implement canary_gate in exercises.py")
