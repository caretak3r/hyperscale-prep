"""Reference solution for the Lesson 19 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


import itertools


def link_bandwidth(a, b, topology):
    if a == b:
        return 0
    na, nb = topology["gpus"][a], topology["gpus"][b]
    if na == nb:
        pairs = [set(p) for p in topology.get("nvlink", [])]
        return 300 if {a, b} in pairs else 25
    link = topology.get("node_links", {}).get(tuple(sorted((na, nb))), "tcp")
    return 50 if link == "rdma" else 5


def collective_bandwidth(placement, topology):
    if len(placement) < 2:
        return 0
    links = [link_bandwidth(placement[i], placement[(i + 1) % len(placement)], topology) for i in range(len(placement))]
    return min(links)


import itertools


def best_placement(size, free_gpus, topology):
    free = sorted(free_gpus)
    if len(free) < size:
        return []
    best, best_bw = None, -1
    for combo in itertools.combinations(free, size):
        bw = collective_bandwidth(list(combo), topology)
        if bw > best_bw:
            best, best_bw = list(combo), bw
    return best
