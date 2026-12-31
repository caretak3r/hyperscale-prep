"""Lesson 31 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""


def paired_diff(baseline, candidate, z=1.96):
    """TODO 1: paired difference, standard error and confidence interval."""
    raise NotImplementedError("TODO 1: implement paired_diff in exercises.py")


def gate(result, margin=0.02):
    """TODO 2: release gate decision from the confidence interval."""
    raise NotImplementedError("TODO 2: implement gate in exercises.py")


def canary_check(stable, canary, max_latency_ratio=1.1, max_error_increase=0.005):
    """TODO 3: canary versus stable serving metrics."""
    raise NotImplementedError("TODO 3: implement canary_check in exercises.py")
