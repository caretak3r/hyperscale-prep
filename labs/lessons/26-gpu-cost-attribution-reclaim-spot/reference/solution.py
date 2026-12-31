"""Reference solution for the Lesson 26 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def attribute_cost(records, prices):
    out = {}
    for r in records:
        if r.get("tenant") is None:
            out["reserved_idle"] = out.get("reserved_idle", 0.0) + r.get("reserved_idle_hours", 0) * prices["reserved"]
            continue
        if r.get("mig") and r.get("parent_metered"):
            continue
        out[r["tenant"]] = out.get(r["tenant"], 0.0) + r["gpu_hours"] * prices[r["purchase"]]
    return out


def restart_waste(interruptions, gpu_hours_used):
    lost = 0.0
    handled = 0
    for i in interruptions:
        lost += i["gpus"] * i["minutes_since_checkpoint"] / 60
        if i["checkpointed_before_deadline"]:
            handled += 1
        else:
            lost += 5 * i["gpus"] / 60
    n = len(interruptions)
    return {"lost_gpu_hours": lost, "waste_ratio": lost / gpu_hours_used if gpu_hours_used else 0.0,
            "notice_handled": handled / n if n else 1.0}


def spot_savings(on_demand_price, spot_price, gpu_hours, waste_ratio):
    od = on_demand_price * gpu_hours
    sp = spot_price * gpu_hours * (1 + waste_ratio)
    return {"on_demand_cost": od, "spot_cost": sp, "savings": od - sp, "use_spot": od - sp > 0}
