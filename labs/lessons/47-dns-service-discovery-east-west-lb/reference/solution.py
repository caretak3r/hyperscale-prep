"""Reference solution for the Lesson 47 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def dns_queries(name, ndots, search_domains, cluster_suffixes=(".svc.cluster.local",)):
    if name.endswith("."):
        return 1
    if name.count(".") >= ndots:
        return 1
    return len(search_domains) + 1


from collections import OrderedDict


def cache_sim(queries, ttl, capacity=1000):
    cache = OrderedDict()
    hits = misses = 0
    for q in queries:
        n, t = q["name"], q["t"]
        if n in cache and t < cache[n]:
            hits += 1
            cache.move_to_end(n)
        else:
            misses += 1
            cache[n] = t + ttl
            cache.move_to_end(n)
            if len(cache) > capacity:
                cache.popitem(last=False)
    total = hits + misses
    return {"hits": hits, "misses": misses, "hit_rate": hits / total if total else 0.0, "upstream_queries": misses}


def endpoint_fanout(watchers, endpoint_changes_per_min, slice_kb, filtered=False, interested_fraction=1.0):
    updates = watchers * endpoint_changes_per_min * (interested_fraction if filtered else 1.0)
    return {"updates_per_min": updates, "bandwidth_mbps": updates * slice_kb * 8 / 1024 / 60}
