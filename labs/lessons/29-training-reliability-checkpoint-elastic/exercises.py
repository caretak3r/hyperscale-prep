"""Lesson 29 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""


def optimal_interval(checkpoint_seconds, mtbf_seconds):
    """TODO 1: optimal checkpoint interval."""
    raise NotImplementedError("TODO 1: implement optimal_interval in exercises.py")


def training_goodput(total_seconds, failures, checkpoint_seconds, interval_seconds, restart_seconds):
    """TODO 2: training goodput after checkpoint overhead, lost work and restarts."""
    raise NotImplementedError("TODO 2: implement training_goodput in exercises.py")


def detect_stragglers(step_times, slow_ratio=1.3, timeout_ratio=5.0):
    """TODO 3: classify ranks as ok, straggler, timeout or failed."""
    raise NotImplementedError("TODO 3: implement detect_stragglers in exercises.py")
