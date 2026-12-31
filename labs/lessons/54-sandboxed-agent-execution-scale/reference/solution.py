"""Reference solution for the Lesson 54 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def _p95(values):
    import math
    if not values:
        return 0
    s = sorted(values)
    return s[max(0, math.ceil(0.95 * len(s)) - 1)]


def simulate_pool(claims, pool_target, refill_per_step=1, warm_ms=200, cold_ms=40000):
    ready = pool_target
    results = []
    min_pool = pool_target
    for c in claims:
        if c.get("cold"):
            lt, lat = "cold", cold_ms
        elif ready > 0:
            ready -= 1
            lt, lat = "warm", warm_ms
        else:
            lt, lat = "cold", cold_ms
        min_pool = min(min_pool, ready)
        ready = min(pool_target, ready + refill_per_step)
        results.append({"id": c["id"], "launch_type": lt, "latency_ms": lat})
    warm = sum(1 for r in results if r["launch_type"] == "warm")
    return {"results": results, "warm": warm, "cold": len(results) - warm,
            "p95_ms": _p95([r["latency_ms"] for r in results]), "min_pool": min_pool}


def stale_members(members, template_hash, policy):
    stale = sorted(m["name"] for m in members if not m.get("claimed") and m.get("template_hash") != template_hash)
    known = policy in ("OnReplenish", "Recreate")
    return {"stale": stale,
            "replaced": stale if policy == "Recreate" else [],
            "served_stale_risk": stale if policy == "OnReplenish" else [],
            "unknown_policy": not known}


def pool_cost(strategy, claims_per_hour, idle_hours_cost, cold_cost, snapshot_cost=0.0, warm_pool_size=0, startup_s=0.0):
    if strategy == "cold":
        cost = claims_per_hour * cold_cost
    elif strategy == "snapshot":
        cost = claims_per_hour * snapshot_cost + warm_pool_size * idle_hours_cost * 0.2
    elif strategy == "warm":
        cost = warm_pool_size * idle_hours_cost
    else:
        raise ValueError("unknown strategy: %s" % strategy)
    return {"strategy": strategy, "cost_per_hour": cost, "startup_s": startup_s}
