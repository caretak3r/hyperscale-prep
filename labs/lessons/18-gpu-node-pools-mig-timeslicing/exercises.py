"""Lesson 18 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""


def allocate_gpu(request, nodes):
    """TODO 1: allocate whole GPUs, MIG slices or shared slots."""
    raise NotImplementedError("TODO 1: implement allocate_gpu in exercises.py")


def sku_allowed(pod, node):
    """TODO 2: True if the pod may run on this node's SKU and tolerates its taints."""
    raise NotImplementedError("TODO 2: implement sku_allowed in exercises.py")


def gpu_pool_health(gpus, waits):
    """TODO 3: healthy-GPU ratio and GPU wait percentiles."""
    raise NotImplementedError("TODO 3: implement gpu_pool_health in exercises.py")
