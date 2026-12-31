"""Lesson 46 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""


def ipam_headroom(nodes, warn_fraction=0.15):
    """TODO 1: IP headroom per node."""
    raise NotImplementedError("TODO 1: implement ipam_headroom in exercises.py")


def rdma_path(pod, node):
    """TODO 2: RDMA or socket transport for a training pod."""
    raise NotImplementedError("TODO 2: implement rdma_path in exercises.py")


def find_leaks(allocations, live_pods):
    """TODO 3: secondary IPs held by pods that no longer exist."""
    raise NotImplementedError("TODO 3: implement find_leaks in exercises.py")
