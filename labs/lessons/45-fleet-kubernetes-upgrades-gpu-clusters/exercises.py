"""Lesson 45 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""


def skew_check(apiserver, kubelets, max_minor_skew=3):
    """TODO 1: kubelet skew relative to the API server."""
    raise NotImplementedError("TODO 1: implement skew_check in exercises.py")


def deprecated_apis(manifests, target_minor):
    """TODO 2: manifests blocked or warned for the target version."""
    raise NotImplementedError("TODO 2: implement deprecated_apis in exercises.py")


def drain_plan(nodes, checkpoint_interval_min):
    """TODO 3: drain actions that respect PDBs and large gangs."""
    raise NotImplementedError("TODO 3: implement drain_plan in exercises.py")
