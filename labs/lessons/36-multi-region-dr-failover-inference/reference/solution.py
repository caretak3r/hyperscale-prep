"""Reference solution for the Lesson 36 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def survivor_ready(survivor, release):
    reasons = []
    if survivor.get("warm_digest") != release["digest"]:
        reasons.append("digest not warm")
    if survivor.get("bundle_digest") != release["bundle_digest"]:
        reasons.append("bundle mismatch")
    if survivor.get("synthetic_ttft_p99_ms", 0) > release["ttft_slo_ms"]:
        reasons.append("synthetic TTFT above SLO")
    if survivor.get("pods_ready", 0) == 0:
        reasons.append("no ready pods")
    return {"ready": not reasons, "reasons": sorted(reasons)}


def shift_plan(survivor_capacity, survivor_load, failed_load):
    spare = max(0, survivor_capacity - survivor_load)
    shifted = min(spare, failed_load)
    shed = failed_load - shifted
    return {"spare": spare, "shifted": shifted, "shed": shed, "full": shed == 0}


def failover_rto(timeline, hysteresis=3):
    start = timeline[0]["t_min"]
    shift = next((e["t_min"] for e in timeline if e["shifted"]), None)
    restored = next((e["t_min"] for e in timeline if e["shifted"] and e["slo_met"]), None)
    tail = timeline[-hysteresis:]
    return {
        "shift_complete_min": None if shift is None else shift - start,
        "rto_min": None if restored is None else restored - start,
        "failback_allowed": len(tail) == hysteresis and all(e["slo_met"] for e in tail),
    }
