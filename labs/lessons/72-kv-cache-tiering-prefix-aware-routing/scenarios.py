"""Scenarios for the Lesson 72 lab: tiered KV cache and prefix-aware routing."""
import random

import labkit

LAT = {"gpu": 0, "host": 8, "nvme": 40, "object": 150}


def baseline(impl):
    """Warm GPU cache."""
    labkit.heading("Baseline: repeated prefixes that fit in GPU memory")
    sizes = {"gpu": 8, "host": 16, "nvme": 32, "object": 64}
    accesses = ["p%d" % (i % 6) for i in range(60)]
    r = impl.simulate_tiers(accesses, sizes, LAT, 300)
    print("hits by tier: %s; recomputes: %d; mean TTFT cost %.1f ms" % (r["hits"], r["recomputes"], r["mean_ttft_ms"]))


def drill(impl):
    """Break it: thrashing and routing."""
    labkit.heading("Drill A: working set grows beyond GPU memory")
    sizes = {"gpu": 4, "host": 8, "nvme": 16, "object": 32}
    rows = []
    for distinct in (4, 8, 16, 32, 80):
        accesses = ["p%d" % (i % distinct) for i in range(distinct * 4)]
        r = impl.simulate_tiers(accesses, sizes, LAT, 300)
        rows.append([distinct, r["hits"]["gpu"], r["hits"]["host"], r["hits"]["nvme"], r["hits"]["object"], r["recomputes"], r["dropped"], "%.1f" % r["mean_ttft_ms"]])
    labkit.table(rows, ["distinct prefixes", "gpu hits", "host hits", "nvme hits", "object hits", "recomputes", "dropped", "mean TTFT cost ms"])
    print("Tier capacities: gpu 4, host 8, nvme 16, object 32 prefixes. Latencies: gpu 0, host 8, nvme 40, object 150, recompute 300 ms.")

    labkit.heading("Drill B: round robin vs prefix-aware routing, 3 replicas with 4 cache slots each")
    rng = random.Random(7)
    popular = ["hot-%d" % i for i in range(6)]
    reqs = [rng.choice(popular) if rng.random() < 0.7 else "cold-%d" % rng.randrange(30) for _ in range(300)]
    rows = []
    for policy in ("round_robin", "prefix"):
        r = impl.route_prefix(reqs, 3, policy, cache_slots=4)
        rows.append([policy, r["hits"], labkit.pct(r["hit_rate"]), ", ".join(str(x) for x in r["per_replica_hits"])])
    labkit.table(rows, ["policy", "hits", "hit rate", "hits per replica"])

    labkit.heading("Drill C: prefix routing with many distinct prefixes per replica")
    rows = []
    for distinct in (6, 12, 24, 48):
        reqs = ["p%d" % rng.randrange(distinct) for _ in range(400)]
        for policy in ("round_robin", "prefix"):
            r = impl.route_prefix(reqs, 3, policy, cache_slots=4)
            rows.append([distinct, policy, labkit.pct(r["hit_rate"])])
    labkit.table(rows, ["distinct prefixes", "policy", "hit rate"])


def security(impl):
    """Hardening: KV cache isolation."""
    labkit.heading("Security: KV cache tiers")
    rows = [("prefix cache", "cache keys include tenant or adapter identity", "ok"),
            ("prefix cache", "shared across tenants without isolation (timing side channel)", "REVIEW"),
            ("host and NVMe tiers", "encrypted at rest", "ok"),
            ("object tier", "per-tenant keys, lifecycle deletion", "ok"),
            ("KV transfer", "authenticated connections between nodes", "ok")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: hit ratios."""
    labkit.heading("SRE: SLIs from the lesson")
    sizes = {"gpu": 4, "host": 8, "nvme": 16, "object": 32}
    accesses = ["p%d" % (i % 12) for i in range(120)]
    r = impl.simulate_tiers(accesses, sizes, LAT, 300)
    n = len(accesses)
    ext = r["hits"]["host"] + r["hits"]["nvme"] + r["hits"]["object"]
    print("GPU-tier hit ratio: %s" % labkit.pct(r["hits"]["gpu"] / n))
    print("external-tier hit ratio: %s" % labkit.pct(ext / n))
    print("recompute ratio: %s" % labkit.pct(r["recomputes"] / n))
    print("The outcome SLI is TTFT for follow-up turns; hit ratios are the levers.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
