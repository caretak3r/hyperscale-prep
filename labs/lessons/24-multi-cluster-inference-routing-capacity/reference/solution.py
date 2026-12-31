"""Reference solution for the Lesson 24 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def cell_admit(cell):
    if not cell.get("fabric_ok", True) or cell["healthy_replicas"] == 0 or cell["ttft_p99_ms"] > 1000:
        return 0.0
    base = max(0, min(cell["kv_seats_free"], cell["queue_headroom"]))
    return base * cell["healthy_replicas"] / cell["total_replicas"]


def route_weights(cells, draining=()):
    admit = {c["name"]: (0.0 if c["name"] in draining else cell_admit(c)) for c in cells}
    total = sum(admit.values())
    return {n: (a / total if total else 0.0) for n, a in admit.items()}


import math


def failover_plan(cells, drain, demand, retry_ratio=0.1):
    w = route_weights(cells, draining=(drain,))
    remaining = sum(cell_admit(c) for c in cells if c["name"] != drain)
    return {"weights": w, "remaining_admit": remaining, "fits": remaining >= demand, "retry_budget": math.floor(retry_ratio * demand)}
