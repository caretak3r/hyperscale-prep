"""Reference solution for the Lesson 72 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def tier_lookup(prefix, tiers, tier_latency_ms, recompute_ms):
    for t in ("gpu", "host", "nvme", "object"):
        if prefix in tiers.get(t, ()):
            return {"tier": t, "load_ms": tier_latency_ms[t], "hit": True}
    return {"tier": "recompute", "load_ms": recompute_ms, "hit": False}


def route_prefix(requests, replicas, policy, cache_slots=4):
    caches = [[] for _ in range(replicas)]
    assignment, hits = [], 0
    per = [0] * replicas
    for i, p in enumerate(requests):
        if policy == "round_robin":
            r = i % replicas
        else:
            owners = [j for j in range(replicas) if p in caches[j]]
            if owners:
                r = owners[0]
            else:
                r = min(range(replicas), key=lambda j: (len(caches[j]), j))
        if p in caches[r]:
            hits += 1
            per[r] += 1
            caches[r].remove(p)
        caches[r].append(p)
        if len(caches[r]) > cache_slots:
            caches[r].pop(0)
        assignment.append(r)
    return {"assignment": assignment, "hits": hits, "hit_rate": hits / len(requests) if requests else 0.0, "per_replica_hits": per}


ORDER = ["gpu", "host", "nvme", "object"]


def _insert(store, sizes, tier_idx, prefix):
    dropped = 0
    tier = ORDER[tier_idx]
    if prefix in store[tier]:
        store[tier].remove(prefix)
    store[tier].append(prefix)
    while len(store[tier]) > sizes.get(tier, 0):
        victim = store[tier].pop(0)
        if tier_idx + 1 < len(ORDER):
            dropped += _insert(store, sizes, tier_idx + 1, victim)
        else:
            dropped += 1
    return dropped


def simulate_tiers(accesses, sizes, tier_latency_ms, recompute_ms):
    store = {t: [] for t in ORDER}
    hits = {t: 0 for t in ORDER}
    recomputes, dropped = 0, 0
    ttft = []
    for p in accesses:
        found = None
        for t in ORDER:
            if p in store[t]:
                found = t
                break
        if found:
            hits[found] += 1
            store[found].remove(p)
            ttft.append(tier_latency_ms[found])
        else:
            recomputes += 1
            ttft.append(recompute_ms)
        dropped += _insert(store, sizes, 0, p)
    return {"hits": hits, "recomputes": recomputes, "dropped": dropped, "ttft_ms": ttft,
            "mean_ttft_ms": sum(ttft) / len(ttft) if ttft else 0.0}
