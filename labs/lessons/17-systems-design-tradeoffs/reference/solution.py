"""Reference solution for the Lesson 17 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def score_options(options, weights):
    total = sum(weights.values()) or 1
    ranked = []
    for name, scores in options.items():
        s = sum(scores.get(c, 0) * w for c, w in weights.items()) / total
        ranked.append((name, round(s, 4)))
    return sorted(ranked, key=lambda x: (-x[1], x[0]))


def error_budget(slo, window_days, downtime_minutes, cells=1, shared_failure_fraction=0.0):
    window_minutes = window_days * 24 * 60
    budget = (1 - slo) * window_minutes
    availability = 1 - downtime_minutes / window_minutes
    fleet_unavail = (1 - availability) * (shared_failure_fraction + (1 - shared_failure_fraction) / cells)
    return {
        "budget_minutes": budget,
        "consumed": downtime_minutes / budget if budget else float("inf"),
        "remaining": 1 - downtime_minutes / budget if budget else float("-inf"),
        "fleet_availability": 1 - fleet_unavail,
    }


def canary_gate(canary, baseline, limits):
    reasons = []
    if baseline["success_rate"] - canary["success_rate"] > limits["max_success_drop"]:
        reasons.append("success drop")
    if canary["p99_ms"] / baseline["p99_ms"] > limits["max_p99_ratio"]:
        reasons.append("latency regression")
    base_err = 1 - baseline["success_rate"]
    can_err = 1 - canary["success_rate"]
    burn = can_err / base_err if base_err > 0 else (1.0 if can_err == 0 else float("inf"))
    if burn > limits["max_burn"]:
        reasons.append("burn too high")
    return {"promote": not reasons, "reasons": sorted(reasons)}
