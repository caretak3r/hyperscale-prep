"""Scenarios for the Lesson 74 lab: adapter memory, residency and routing."""
import random

import labkit


def baseline(impl):
    """Adapter sizes and a stable workload."""
    labkit.heading("Baseline: adapter memory estimates (fp16)")
    rows = []
    for name, hidden, layers, rank in [("Qwen2.5-0.5B, rank 8, q and v", 896, 24, 8), ("7B-class, rank 16, q and v", 4096, 32, 16),
                                       ("70B-class, rank 16, q, k, v, o", 8192, 80, 16)]:
        targets = 4 if "70B" in name else 2
        rows.append([name, "%.2f MB" % impl.adapter_memory_mb(hidden, layers, rank, targets)])
    labkit.table(rows, ["adapter", "memory"])
    r = impl.simulate_residency(["a", "b", "a", "b", "a", "b"] * 10, slots=2)
    print("one replica, 2 slots, 2 adapters: loads %d, hits %d, load fraction %s" % (r["loads"], r["hits"], labkit.pct(r["load_fraction"])))


def drill(impl):
    """Break it: adapter churn and routing."""
    labkit.heading("Drill A: more distinct adapters than slots on one replica")
    rng = random.Random(3)
    rows = []
    for distinct in (2, 4, 8, 16):
        reqs = [rng.randrange(distinct) for _ in range(400)]
        for slots in (2, 4):
            r = impl.simulate_residency(reqs, slots)
            rows.append([distinct, slots, r["loads"], r["evictions"], labkit.pct(r["load_fraction"]), "%.0f" % r["added_latency_ms"]])
    labkit.table(rows, ["distinct adapters", "slots", "loads", "evictions", "load fraction", "added latency ms"])

    labkit.heading("Drill B: round robin vs adapter-affinity routing, 3 replicas, 4 slots each")
    rows = []
    for distinct in (6, 12, 24):
        reqs = [rng.randrange(distinct) for _ in range(600)]
        for policy in ("round_robin", "affinity"):
            r = impl.route_adapters(reqs, 3, 4, policy)
            rows.append([distinct, policy, r["loads"], labkit.pct(r["load_fraction"]), ", ".join(str(x) for x in r["per_replica_loads"])])
    labkit.table(rows, ["distinct adapters", "policy", "loads", "load fraction", "loads per replica"])

    labkit.heading("Drill C: skewed adapter popularity")
    reqs = [0 if rng.random() < 0.6 else rng.randrange(1, 12) for _ in range(600)]
    rows = []
    for policy in ("round_robin", "affinity"):
        r = impl.route_adapters(reqs, 3, 4, policy)
        rows.append([policy, r["loads"], labkit.pct(r["load_fraction"])])
    labkit.table(rows, ["policy", "loads", "load fraction"])


def security(impl):
    """Hardening: adapter serving."""
    labkit.heading("Security: multi-LoRA serving")
    rows = [("adapter upload", "validate format and size, scan for unsafe content", "ok"),
            ("adapter access", "tenant can use only its own adapters", "ok"),
            ("adapter access", "adapter ids guessable across tenants", "REVIEW"),
            ("adapter storage", "signed, digest-pinned, per-tenant encryption", "ok"),
            ("residency", "no cross-tenant adapter reuse without permission", "ok")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: per-adapter SLIs."""
    labkit.heading("SRE: SLIs from the lesson")
    rng = random.Random(5)
    reqs = [rng.randrange(12) for _ in range(600)]
    af = impl.route_adapters(reqs, 3, 4, "affinity")
    print("adapter load fraction with affinity routing: %s" % labkit.pct(af["load_fraction"]))
    labkit.table([["adapter-a", "420 ms", "18 ms", "0.2%"], ["adapter-b", "610 ms", "21 ms", "0.4%"], ["adapter-c (cold, often loaded)", "1,450 ms", "24 ms", "1.1%"]],
                 ["adapter", "TTFT p99", "TPOT p99", "error rate"])
    print("LoRA queue pressure: deferred requests 14 on the busiest pod")
    print("Example SLOs: per-adapter TTFT and TPOT within target; adapter load fraction kept low.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
