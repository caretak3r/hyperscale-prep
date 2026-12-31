"""Reference solution for the Lesson 37 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def steady_state(sample, hypothesis):
    v = []
    if sample["availability"] < hypothesis["min_availability"]:
        v.append("availability")
    if sample["ttft_p99_ms"] > hypothesis["max_ttft_p99_ms"]:
        v.append("ttft")
    return {"ok": not v, "violations": sorted(v)}


def run_drill(samples, hypothesis, max_duration_min, abort_delay_min=1):
    start = samples[0]["t_min"]
    for s in samples:
        if s["t_min"] - start >= max_duration_min:
            return {"outcome": "completed", "abort_triggered_min": None, "fault_removed_min": s["t_min"] - start,
                    "abort_latency_min": None, "violations": []}
        r = steady_state(s, hypothesis)
        if not r["ok"]:
            t = s["t_min"] - start
            return {"outcome": "aborted", "abort_triggered_min": t, "fault_removed_min": t + abort_delay_min,
                    "abort_latency_min": abort_delay_min, "violations": r["violations"]}
    end = samples[-1]["t_min"] - start
    return {"outcome": "completed", "abort_triggered_min": None, "fault_removed_min": end, "abort_latency_min": None, "violations": []}


def budget_spent(samples, slo=0.999, window_min=43200, allowed_fraction=0.1):
    err = sum(1 - s["availability"] for s in samples)
    budget = (1 - slo) * window_min
    frac = err / budget if budget else 0.0
    return {"error_minutes": err, "budget_minutes": budget, "fraction_of_budget": frac, "within_allowance": frac <= allowed_fraction}
