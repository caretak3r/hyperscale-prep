"""Lesson 33 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""


def bundle_digest(bundle):
    """TODO 1: canonical digest of a catalog bundle."""
    raise NotImplementedError("TODO 1: implement bundle_digest in exercises.py")


def drift_report(pods, desired_by_cell):
    """TODO 2: detect config drift per pod and cell."""
    raise NotImplementedError("TODO 2: implement drift_report in exercises.py")


def rollback_plan(history, current, revert_bundle=True):
    """TODO 3: rollback plan for weights and catalog bundle."""
    raise NotImplementedError("TODO 3: implement rollback_plan in exercises.py")
