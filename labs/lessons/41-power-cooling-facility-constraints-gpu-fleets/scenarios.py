"""Scenarios for the Lesson 41 lab: rack power, thermal headroom and throttling."""
import labkit

RACKS = [
    {"rack": "r1", "draw_kw": 28, "budget_kw": 40, "feed_a_capacity_kw": 40, "feed_b_capacity_kw": 40},
    {"rack": "r2", "draw_kw": 36, "budget_kw": 40, "feed_a_capacity_kw": 40, "feed_b_capacity_kw": 40},
    {"rack": "r3", "draw_kw": 33, "budget_kw": 40, "feed_a_capacity_kw": 30, "feed_b_capacity_kw": 40},
    {"rack": "r4", "draw_kw": 42, "budget_kw": 40, "feed_a_capacity_kw": 45, "feed_b_capacity_kw": 45},
]


def baseline(impl):
    """Rack budgets."""
    labkit.heading("Baseline: rack power")
    rows = []
    for r in RACKS:
        p = impl.rack_power(r)
        rows.append([r["rack"], r["draw_kw"], r["budget_kw"], labkit.pct(p["utilization"]), p["over_budget"], p["feed_redundant"]])
    labkit.table(rows, ["rack", "draw kW", "budget kW", "utilization", "over budget", "feed redundant"])
    labkit.heading("Thermal headroom")
    rows = []
    for label, g, m in (("idle", 40, 42), ("training", 72, 78), ("memory-bound inference", 68, 91)):
        h = impl.thermal_headroom(g, m)
        rows.append([label, g, m, h["gpu_headroom"], h["memory_headroom"], h["limiting"], h["status"]])
    labkit.table(rows, ["state", "GPU C", "memory C", "GPU headroom", "memory headroom", "limiting", "status"])


def drill(impl):
    """Break it: feed maintenance, CDU failure, and a stale power cap."""
    labkit.heading("Drill A: feed A maintenance")
    for r in RACKS:
        p = impl.rack_power(r)
        if not p["feed_redundant"]:
            print("%s draws %d kW but feed A alone carries %d kW: loses power if feed B fails during maintenance" % (r["rack"], r["draw_kw"], r["feed_a_capacity_kw"]))
    print("Per-feed capacity must cover the full rack draw.")

    labkit.heading("Drill B: CDU pump failure in one cooling domain")
    rows = []
    for minute, g, m in ((0, 72, 78), (5, 80, 86), (10, 87, 93), (15, 91, 97)):
        h = impl.thermal_headroom(g, m)
        rows.append([minute, g, m, h["gpu_headroom"], h["memory_headroom"], h["status"]])
    labkit.table(rows, ["minute", "GPU C", "memory C", "GPU headroom", "memory headroom", "status"])
    print("Many GPUs in the same cooling domain slow down together; correlate throttling with the cooling domain.")

    labkit.heading("Drill C: one node always slower")
    samples = [("node-a", {"clocks_throttle_reasons": [], "power_limit_w": 400}),
               ("node-b", {"clocks_throttle_reasons": ["sw_power_cap"], "power_limit_w": 250}),
               ("node-c", {"clocks_throttle_reasons": ["hw_thermal_slowdown"], "power_limit_w": 400})]
    labkit.table([[n, s["power_limit_w"], ", ".join(s["clocks_throttle_reasons"]) or "-", ", ".join(impl.throttle_cause(s, 400)) or "none"] for n, s in samples],
                 ["node", "power limit W", "throttle reasons", "causes"])
    print("A stale power limit from an earlier emergency keeps node-b capped.")


def security(impl):
    """Hardening: facility and BMC access."""
    labkit.heading("Security: power and cooling controls")
    rows = [("BMC and CDU controllers", "isolated management network, unique credentials", "ok"),
            ("BMC and CDU controllers", "reachable from tenant pods", "REVIEW"),
            ("power cap changes", "audited, approved", "ok"),
            ("DCGM metrics", "scraped by monitoring only", "ok"),
            ("facility access", "least privilege, logged", "ok")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: throttle time, headroom and power vs budget."""
    labkit.heading("SRE: SLIs from the lesson")
    rows = [("node-a", 0, 0), ("node-b", 1800, 0), ("node-c", 0, 600)]
    labkit.table([[n, p, t] for n, p, t in rows], ["node", "power violation s/h", "thermal violation s/h"])
    h = impl.thermal_headroom(72, 78)
    print("thermal headroom: GPU %d C, memory %d C" % (h["gpu_headroom"], h["memory_headroom"]))
    total = sum(r["draw_kw"] for r in RACKS)
    budget = sum(r["budget_kw"] for r in RACKS)
    print("row power vs budget: %d / %d kW (%s)" % (total, budget, labkit.pct(total / budget)))
    print("Example SLOs: throttle time below 1% of GPU time; thermal headroom at least 5 C; rack power within budget.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
