"""Scenarios for the Lesson 25 lab: fair allocation, noisy neighbors and reclamation."""
import labkit

TENANTS = [
    {"name": "team-a", "guaranteed": 4, "demand": 4},
    {"name": "team-b", "guaranteed": 4, "demand": 2},
    {"name": "team-c", "guaranteed": 4, "demand": 10},
]


def show(impl, capacity, tenants, title):
    labkit.heading(title)
    a = impl.allocate_fair(capacity, tenants)
    labkit.table([[t["name"], t["guaranteed"], t["demand"], a[t["name"]]] for t in tenants], ["tenant", "guaranteed", "demand", "allocated"])
    return a


def baseline(impl):
    """Fair sharing on a 12-GPU pool."""
    show(impl, 12, TENANTS, "Baseline: 12 GPUs, team-b uses 2, team-c borrows the idle share")


def drill(impl):
    """Break it: a bursty tenant, a returning tenant, and detection."""
    burst = [dict(t) for t in TENANTS]
    show(impl, 12, burst, "Drill A: team-c demands 10 GPUs and borrows team-b idle share")
    tight = [dict(t) for t in TENANTS]
    tight[1]["demand"] = 4
    show(impl, 12, tight, "Drill A2: team-b now wants its full guarantee of 4")

    labkit.heading("Drill B: team-b returns and wants its guaranteed 4")
    a = impl.allocate_fair(12, burst)
    r = impl.borrow_reclaim(a, burst, {"name": "team-b", "guaranteed": 4, "demand": 4})
    labkit.table([[n, a.get(n, 0), r["allocations"][n]] for n in sorted(r["allocations"])], ["tenant", "before", "after reclaim"])
    print("reclaimed: %s" % r["reclaimed"])
    print("Borrowed capacity must be reclaimable, or guarantees are meaningless.")

    labkit.heading("Drill C: detect noisy neighbors")
    samples = [
        {"tenant": "team-a", "usage": 4, "baseline_usage": 4, "latency_p99": 210, "baseline_latency_p99": 100},
        {"tenant": "team-b", "usage": 4, "baseline_usage": 4, "latency_p99": 150, "baseline_latency_p99": 100},
        {"tenant": "team-c", "usage": 10, "baseline_usage": 4, "latency_p99": 105, "baseline_latency_p99": 100},
    ]
    labkit.table([[s["tenant"], s["usage"], s["baseline_usage"], s["latency_p99"], s["baseline_latency_p99"]] for s in samples],
                 ["tenant", "usage", "baseline usage", "p99 ms", "baseline p99 ms"])
    print("noisy neighbors: %s" % (impl.noisy_neighbors(samples) or "none"))


def security(impl):
    """Hardening: namespace isolation controls."""
    labkit.heading("Security: tenant isolation")
    rows = [("namespace per tenant", "yes", "ok"),
            ("ResourceQuota and LimitRange", "per tenant namespace", "ok"),
            ("NetworkPolicy", "default deny, allow same tenant", "ok"),
            ("NetworkPolicy", "none", "REVIEW"),
            ("RBAC", "tenant roles scoped to namespace", "ok"),
            ("RBAC", "tenant group bound to cluster-admin", "REVIEW"),
            ("Pod Security", "restricted", "ok"),
            ("GPU sharing", "MIG or dedicated GPUs for sensitive tenants", "ok")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: guarantee fulfillment and per-tenant latency."""
    labkit.heading("SRE: SLIs from the lesson")
    a = impl.allocate_fair(12, TENANTS)
    fulfilled = sum(1 for t in TENANTS if a[t["name"]] >= min(t["guaranteed"], t["demand"]))
    print("tenants receiving their guaranteed share: %d of %d" % (fulfilled, len(TENANTS)))
    rows = [("team-a", 100, 210), ("team-b", 100, 150), ("team-c", 100, 105)]
    labkit.table([[t, b, p, labkit.pct(p / b - 1)] for t, b, p in rows], ["tenant", "baseline p99", "p99", "degradation"])
    print("Example SLOs: every tenant gets its guaranteed share 99.9% of the time; no tenant's p99 degrades more than 30% because of another tenant.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
