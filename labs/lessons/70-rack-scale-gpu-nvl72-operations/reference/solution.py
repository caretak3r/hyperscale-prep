"""Reference solution for the Lesson 70 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def domain_health(trays, switches):
    ok = [t for t in trays if t.get("healthy", True) and t.get("schedulable", True)]
    total = sum(t.get("gpus", 4) for t in trays)
    sched = sum(t.get("gpus", 4) for t in ok)
    bad_sw = sorted(s["id"] for s in switches if not s.get("healthy", True))
    return {"healthy_trays": len(ok), "schedulable_gpus": sched, "unhealthy_switches": bad_sw, "fabric_ok": not bad_sw,
            "capacity_fraction": sched / total if total else 0.0}


def place_jobs(jobs, racks):
    free = {r["id"]: r["free_gpus"] for r in racks}
    fabric = {r["id"]: r.get("fabric_ok", True) for r in racks}
    placed, unplaced = {}, []
    for j in jobs:
        need_fabric = j["gpus"] > 4
        cands = [rid for rid in free if free[rid] >= j["gpus"] and (fabric[rid] or not need_fabric)]
        if not cands:
            unplaced.append(j["id"])
            continue
        rid = sorted(cands, key=lambda x: (-free[x], x))[0]
        free[rid] -= j["gpus"]
        placed[j["id"]] = rid
    return {"placed": placed, "unplaced": sorted(unplaced), "free": free}


def power_cooling(rack):
    actions = []
    if rack.get("power_kw", 0) > 0.95 * rack.get("power_limit_kw", 1e9):
        actions.append("power cap")
    if rack.get("inlet_c", 0) > 32:
        actions.append("throttle")
    if rack.get("coolant_flow_lpm", 1e9) < rack.get("min_flow_lpm", 0):
        actions.append("low coolant flow")
    leak = bool(rack.get("leak_detected"))
    if leak:
        actions.append("leak: shut down rack")
    status = "critical" if leak else ("degraded" if actions else "ok")
    return {"actions": sorted(actions), "status": status, "headroom_kw": rack.get("power_limit_kw", 0) - rack.get("power_kw", 0)}
