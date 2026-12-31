"""Reference solution for the Lesson 86 lab.

Run it with REFERENCE=1, for example make test-reference or make drill REFERENCE=1.
"""


def rank_loads(routing, placement):
    loads = {}
    for e, ranks in placement.items():
        for r in ranks:
            loads.setdefault(r, 0.0)
        share = routing.get(e, 0) / len(ranks)
        for r in ranks:
            loads[r] += share
    return loads


def imbalance(loads):
    if not loads:
        raise ValueError("no loads")
    vals = list(loads.values())
    mean = sum(vals) / len(vals)
    return max(vals) / mean if mean else 1.0


def eplb_place(routing, num_experts, num_ranks, extra_slots):
    placement = {e: [e % num_ranks] for e in range(num_experts)}
    count = [0] * num_ranks
    for e in range(num_experts):
        count[e % num_ranks] += 1
    for _ in range(extra_slots):
        hot = max(range(num_experts), key=lambda e: (routing.get(e, 0) / len(placement[e]), -e))
        target = min(range(num_ranks), key=lambda r: (count[r], r))
        placement[hot].append(target)
        count[target] += 1
    return placement


def alltoall_overhead_ms(layers, per_hop_us):
    return layers * 2 * per_hop_us / 1000.0
