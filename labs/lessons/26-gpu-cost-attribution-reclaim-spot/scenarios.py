"""Scenarios for the Lesson 26 lab: cost attribution, restart waste and spot economics."""
import labkit

PRICES = {"reserved": 2.10, "on_demand": 3.20, "spot": 1.05}

RECORDS = [
    {"tenant": "team-a", "gpu_hours": 2400, "purchase": "reserved"},
    {"tenant": "team-b", "gpu_hours": 900, "purchase": "on_demand"},
    {"tenant": "team-c", "gpu_hours": 1500, "purchase": "spot"},
    {"tenant": "team-a", "gpu_hours": 600, "purchase": "reserved", "mig": True, "parent_metered": True},
    {"tenant": None, "reserved_idle_hours": 700},
]


def baseline(impl):
    """Attribute cost by allocation."""
    labkit.heading("Baseline: chargeback from allocation records")
    c = impl.attribute_cost(RECORDS, PRICES)
    labkit.table([[k, v] for k, v in sorted(c.items())], ["tenant", "cost"])
    print("The MIG records for team-a are skipped because the parent GPU hours are already counted.")
    print("Reserved idle is shown separately so finance sees capacity that was paid for but not allocated.")


def drill(impl):
    """Break it: double counting, utilization billing, and spot restart waste."""
    labkit.heading("Drill A: counting MIG and parent GPUs")
    doubled = [dict(r, parent_metered=False) for r in RECORDS]
    a = impl.attribute_cost(RECORDS, PRICES)
    b = impl.attribute_cost(doubled, PRICES)
    labkit.table([["correct", a["team-a"]], ["MIG counted twice", b["team-a"]]], ["method", "team-a cost"])

    labkit.heading("Drill B: billing by utilization hides idle reserved GPUs")
    allocated = 2400 + 700
    util = 0.55
    labkit.table([["allocation", allocated * PRICES["reserved"]], ["utilization (55%)", allocated * util * PRICES["reserved"]]],
                 ["billing basis", "reserved pool cost shown"])
    print("Utilization-based billing makes the bill look smaller than what was reserved.")

    labkit.heading("Drill C: spot interruptions and checkpoint age")
    good = [{"gpus": 64, "minutes_since_checkpoint": 10, "checkpointed_before_deadline": True}] * 6
    bad = [{"gpus": 64, "minutes_since_checkpoint": 55, "checkpointed_before_deadline": False}] * 6
    rows = []
    for label, ints in (("frequent checkpoints, notices handled", good), ("hourly checkpoints, missed notices", bad)):
        w = impl.restart_waste(ints, 20000)
        s = impl.spot_savings(PRICES["on_demand"], PRICES["spot"], 20000, w["waste_ratio"])
        rows.append([label, w["lost_gpu_hours"], labkit.pct(w["waste_ratio"]), labkit.pct(w["notice_handled"]), s["savings"], s["use_spot"]])
    labkit.table(rows, ["case", "lost GPU-hours", "waste ratio", "notices handled", "spot savings", "use spot"])
    mid = [{"gpus": 64, "minutes_since_checkpoint": 50, "checkpointed_before_deadline": i % 2 == 0} for i in range(20)]
    w = impl.restart_waste(mid, 6000)
    s = impl.spot_savings(PRICES["on_demand"], 2.9, 6000, w["waste_ratio"])
    print("small discount (spot 2.90 vs on-demand 3.20), waste ratio %s: savings %.0f, use spot: %s" % (labkit.pct(w["waste_ratio"]), s["savings"], s["use_spot"]))


def security(impl):
    """Hardening: cost data and labels."""
    labkit.heading("Security: cost attribution")
    rows = [("cost labels", "tenant, SKU, purchase option; no user names", "ok"),
            ("cost labels", "user emails or prompt text", "REVIEW"),
            ("billing export bucket", "private, encrypted, finance and platform only", "ok"),
            ("billing export bucket", "readable by every tenant", "REVIEW"),
            ("chargeback reports", "each tenant sees only its own", "ok"),
            ("label contract", "admission requires tenant label", "ok")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: restart waste, notices handled, serving on spot, idle reserved."""
    labkit.heading("SRE: SLIs from the lesson")
    ints = [{"gpus": 64, "minutes_since_checkpoint": 12, "checkpointed_before_deadline": i != 3} for i in range(10)]
    w = impl.restart_waste(ints, 30000)
    print("restart waste: %s of training GPU-hours" % labkit.pct(w["waste_ratio"]))
    print("reclaim notices handled: %s" % labkit.pct(w["notice_handled"]))
    print("tier-1 inference replicas on spot: 0")
    print("idle reserved capacity: 700 GPU-hours of 3100 reserved (%s)" % labkit.pct(700 / 3100))
    print("Example SLOs: at least 95% of spot reclaims checkpoint before termination; restart waste <= 5% of training GPU-hours per week; zero tier-1 inference replicas on spot.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
