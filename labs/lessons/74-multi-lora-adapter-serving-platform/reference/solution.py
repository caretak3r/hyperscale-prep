"""Reference solution for the Lesson 74 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def adapter_memory_mb(hidden, layers, rank, targets=2, bytes_per_param=2):
    params = layers * targets * 2 * hidden * rank
    return params * bytes_per_param / 1e6


def simulate_residency(requests, slots, load_ms=50, hit_ms=0):
    lru = []
    hits = loads = evictions = 0
    cost = 0.0
    for a in requests:
        if a in lru:
            hits += 1
            lru.remove(a)
            cost += hit_ms
        else:
            loads += 1
            cost += load_ms
            if len(lru) >= slots:
                lru.pop(0)
                evictions += 1
        lru.append(a)
    n = len(requests)
    return {"hits": hits, "loads": loads, "evictions": evictions, "load_fraction": loads / n if n else 0.0, "added_latency_ms": cost}


def route_adapters(requests, replicas, slots, policy):
    caches = [[] for _ in range(replicas)]
    loads_per = [0] * replicas
    count = [0] * replicas
    hits = loads = 0
    for i, a in enumerate(requests):
        if policy == "round_robin":
            r = i % replicas
        else:
            owners = [j for j in range(replicas) if a in caches[j]]
            if owners:
                r = min(owners, key=lambda j: (count[j], j))
            else:
                r = min(range(replicas), key=lambda j: (loads_per[j], count[j], j))
        count[r] += 1
        if a in caches[r]:
            hits += 1
            caches[r].remove(a)
        else:
            loads += 1
            loads_per[r] += 1
            if len(caches[r]) >= slots:
                caches[r].pop(0)
        caches[r].append(a)
    n = len(requests)
    return {"loads": loads, "hits": hits, "load_fraction": loads / n if n else 0.0, "per_replica_loads": loads_per}
