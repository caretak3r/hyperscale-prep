"""Reference solution for the Lesson 25 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


import math


def allocate_fair(capacity, tenants):
    total_g = sum(t["guaranteed"] for t in tenants)
    alloc = {}
    for t in tenants:
        g = t["guaranteed"] if total_g <= capacity else math.floor(t["guaranteed"] * capacity / total_g)
        alloc[t["name"]] = min(g, t["demand"])
    left = capacity - sum(alloc.values())
    by_name = {t["name"]: t for t in tenants}
    while left > 0:
        needy = [n for n in alloc if alloc[n] < by_name[n]["demand"]]
        if not needy:
            break
        pick = min(needy, key=lambda n: (alloc[n] / max(by_name[n]["guaranteed"], 1), n))
        alloc[pick] += 1
        left -= 1
    return alloc


def noisy_neighbors(samples, spike_ratio=1.5, degrade_ratio=1.3):
    degraded = {s["tenant"] for s in samples if s["latency_p99"] > degrade_ratio * s["baseline_latency_p99"]}
    out = []
    for s in samples:
        if s["usage"] > spike_ratio * s["baseline_usage"] and (degraded - {s["tenant"]}):
            out.append(s["tenant"])
    return sorted(out)


def borrow_reclaim(allocations, tenants, newcomer):
    alloc = dict(allocations)
    g = {t["name"]: t["guaranteed"] for t in tenants}
    need = min(newcomer.get("guaranteed", 0), newcomer["demand"])
    got, reclaimed = 0, {}
    while got < need:
        donors = [n for n in alloc if n != newcomer["name"] and alloc[n] > g.get(n, 0)]
        if not donors:
            break
        d = min(donors, key=lambda n: (-(alloc[n] - g.get(n, 0)), n))
        alloc[d] -= 1
        reclaimed[d] = reclaimed.get(d, 0) + 1
        got += 1
    alloc[newcomer["name"]] = alloc.get(newcomer["name"], 0) + got
    return {"allocations": alloc, "reclaimed": reclaimed}
