"""Lesson 3 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""


def cluster_ready(c):
    """TODO 1: Ready only if control plane, CNI, DNS, CSI and probe pass and nodes are ready."""
    raise NotImplementedError("TODO 1: implement cluster_ready in exercises.py")


def provisioning_stats(records):
    """TODO 2: success rate, p95 lead time and success rate per template."""
    raise NotImplementedError("TODO 2: implement provisioning_stats in exercises.py")


def upgrade_pool(nodes, wave_size, fail_nodes=()):
    """TODO 3: upgrade in waves; stop after a wave that leaves a node NotReady."""
    raise NotImplementedError("TODO 3: implement upgrade_pool in exercises.py")
