"""Lesson 27 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""


def hydrate_time(nodes, size_gb, origin_gbps, node_gbps, mode, fanout=4):
    """TODO 1: seconds until every node has the artifact."""
    raise NotImplementedError("TODO 1: implement hydrate_time in exercises.py")


def disk_plan(disk_gb, artifacts, keep_old=1):
    """TODO 2: disk usage, pressure and eviction plan."""
    raise NotImplementedError("TODO 2: implement disk_plan in exercises.py")


def restorable(checkpoints):
    """TODO 3: latest checkpoint safe to restore."""
    raise NotImplementedError("TODO 3: implement restorable in exercises.py")
