"""Lesson 47 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""


def dns_queries(name, ndots, search_domains, cluster_suffixes=(".svc.cluster.local",)):
    """TODO 1: number of DNS queries for one lookup."""
    raise NotImplementedError("TODO 1: implement dns_queries in exercises.py")


def cache_sim(queries, ttl, capacity=1000):
    """TODO 2: DNS cache hit rate."""
    raise NotImplementedError("TODO 2: implement cache_sim in exercises.py")


def endpoint_fanout(watchers, endpoint_changes_per_min, slice_kb, filtered=False, interested_fraction=1.0):
    """TODO 3: EndpointSlice update fan-out."""
    raise NotImplementedError("TODO 3: implement endpoint_fanout in exercises.py")
