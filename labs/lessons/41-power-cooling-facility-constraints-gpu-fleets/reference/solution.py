"""Reference solution for the Lesson 41 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def rack_power(rack):
    draw = rack["draw_kw"]
    return {
        "utilization": draw / rack["budget_kw"],
        "over_budget": draw > rack["budget_kw"],
        "feed_redundant": rack["feed_a_capacity_kw"] >= draw and rack["feed_b_capacity_kw"] >= draw,
    }


def thermal_headroom(gpu_temp_c, memory_temp_c, slowdown_c=90, memory_slowdown_c=95):
    g = slowdown_c - gpu_temp_c
    m = memory_slowdown_c - memory_temp_c
    limiting = "gpu" if g <= m else "memory"
    smallest = min(g, m)
    status = "throttling" if smallest <= 0 else ("warning" if smallest < 5 else "ok")
    return {"gpu_headroom": g, "memory_headroom": m, "limiting": limiting, "status": status}


def throttle_cause(sample, expected_power_limit_w):
    r = set(sample.get("clocks_throttle_reasons", []))
    causes = []
    if r & {"hw_thermal_slowdown", "sw_thermal_slowdown"}:
        causes.append("thermal")
    if "sw_power_cap" in r:
        causes.append("power cap")
    if "hw_power_brake_slowdown" in r:
        causes.append("power brake")
    if sample.get("power_limit_w", expected_power_limit_w) < expected_power_limit_w:
        causes.append("stale power limit")
    return sorted(causes)
