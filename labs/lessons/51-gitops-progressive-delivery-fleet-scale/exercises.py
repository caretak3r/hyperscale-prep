"""Lesson 51 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""


def generate_apps(clusters, selector, previous_apps=(), prune=True):
    """TODO 1: ApplicationSet generation, pruning and mass deletion detection."""
    raise NotImplementedError("TODO 1: implement generate_apps in exercises.py")


def detect_drift(desired, live):
    """TODO 2: drift between desired and live resources."""
    raise NotImplementedError("TODO 2: implement detect_drift in exercises.py")


def promote(rings, analysis):
    """TODO 3: SLO-gated promotion across rings."""
    raise NotImplementedError("TODO 3: implement promote in exercises.py")
