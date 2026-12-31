"""Lesson 86 lab: functions you write.

Implement each TODO, then run make test. The reference implementation is in
reference/solution.py; make test-reference checks it.
"""


def rank_loads(routing, placement):
    """TODO 1: Tokens handled by each rank.

    routing maps expert id -> tokens routed to it.
    placement maps expert id -> list of ranks that hold a replica of it.
    Each expert's tokens are split evenly across its replicas.
    Return a dict rank -> load (float). Every rank in any placement list appears.
    """
    raise NotImplementedError("TODO 1: implement rank_loads in exercises.py")


def imbalance(loads):
    """TODO 2: max(load) / mean(load) across ranks. Raise ValueError if loads is empty."""
    raise NotImplementedError("TODO 2: implement imbalance in exercises.py")


def eplb_place(routing, num_experts, num_ranks, extra_slots):
    """TODO 3: Place experts with redundant slots for hot experts.

    Start with one replica of each expert, assigned round-robin: expert e on rank
    e % num_ranks. Then hand out extra_slots extra replicas one at a time: each
    time, replicate the expert with the highest tokens-per-replica
    (routing[e] / replicas[e]), and put the new replica on the rank with the
    fewest replicas so far (lowest rank id on ties).
    Return placement: dict expert -> list of ranks.
    """
    raise NotImplementedError("TODO 3: implement eplb_place in exercises.py")


def alltoall_overhead_ms(layers, per_hop_us):
    """TODO 4: Per-token all-to-all overhead in ms: layers * 2 hops * per_hop_us / 1000."""
    raise NotImplementedError("TODO 4: implement alltoall_overhead_ms in exercises.py")
