"""Scenarios for the Lesson 47 lab: ndots, DNS caching and EndpointSlice fan-out."""
import random

import labkit

SEARCH = ["ns.svc.cluster.local", "svc.cluster.local", "cluster.local"]


def baseline(impl):
    """Queries per lookup."""
    labkit.heading("Baseline: DNS queries per lookup")
    rows = []
    for name in ("api.example.com", "api.example.com.", "kubernetes.default.svc.cluster.local", "model-registry"):
        rows.append([name, name.count("."), impl.dns_queries(name, 5, SEARCH), impl.dns_queries(name, 2, SEARCH)])
    labkit.table(rows, ["name", "dots", "queries with ndots 5", "queries with ndots 2"])
    print("With ndots 5, external names are tried against each search domain first, and each failed attempt returns NXDOMAIN.")


def drill(impl):
    """Break it: NXDOMAIN storm, cache effectiveness, and EndpointSlice fan-out."""
    labkit.heading("Drill A: a job starts 2,000 pods that each resolve 3 external names")
    lookups = 2000 * 3
    rows = []
    for label, nd in (("ndots 5 (default)", 5), ("ndots 2", 2), ("FQDN with trailing dot", None)):
        q = lookups * (1 if nd is None else impl.dns_queries("registry.example.com", nd, SEARCH))
        rows.append([label, lookups, q, q - lookups])
    labkit.table(rows, ["setting", "lookups", "DNS queries", "NXDOMAIN search attempts"])

    labkit.heading("Drill B: node-local cache")
    rng = random.Random(47)
    names = ["registry.example.com", "weights.internal", "api.internal", "metrics.internal"] + ["rare-%d.example.com" % i for i in range(20)]
    weights = [40, 30, 20, 10] + [1] * 20
    queries = [{"t": i * 0.05, "name": rng.choices(names, weights=weights)[0]} for i in range(5000)]
    rows = []
    for ttl in (5, 30, 300):
        r = impl.cache_sim(queries, ttl)
        rows.append([ttl, r["hits"], r["misses"], labkit.pct(r["hit_rate"]), r["upstream_queries"]])
    labkit.table(rows, ["TTL s", "hits", "misses", "hit rate", "queries to CoreDNS"])

    labkit.heading("Drill C: EndpointSlice fan-out during job launch")
    rows = []
    for watchers in (1000, 10000):
        a = impl.endpoint_fanout(watchers, 600, 4)
        f = impl.endpoint_fanout(watchers, 600, 4, filtered=True, interested_fraction=0.02)
        rows.append([watchers, a["updates_per_min"], a["bandwidth_mbps"], f["updates_per_min"], f["bandwidth_mbps"]])
    labkit.table(rows, ["watchers", "updates/min unfiltered", "Mbit/s", "updates/min filtered", "Mbit/s filtered"])


def security(impl):
    """Hardening: DNS exposure."""
    labkit.heading("Security: DNS")
    rows = [("CoreDNS", "runs with minimal privileges, patched", "ok"),
            ("DNS egress", "pods resolve through cluster DNS only", "ok"),
            ("DNS egress", "pods can query arbitrary external resolvers", "REVIEW: exfiltration path"),
            ("query logs", "retained with access control", "ok"),
            ("NodeLocal DNSCache", "system-node-critical, monitored", "ok")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: DNS success, latency and upstream health."""
    labkit.heading("SRE: SLIs from the lesson (illustrative)")
    rows = [("DNS success (excluding NXDOMAIN)", "99.97%"), ("DNS latency p99", "12 ms"), ("upstream health check broken", "0"),
            ("conntrack insert_failed rate", "0.3/s at peak")]
    labkit.table(rows, ["SLI", "value"])
    print("Example SLOs: DNS success at least 99.9%; DNS latency p99 below 50 ms.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
