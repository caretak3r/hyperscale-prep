"""Scenarios for the Lesson 29 lab: checkpoint interval, goodput and straggler detection."""
import labkit

DAY = 86400


def baseline(impl):
    """Optimal checkpoint interval and goodput."""
    labkit.heading("Baseline: checkpoint takes 120 s, job MTBF 4 h")
    o = impl.optimal_interval(120, 4 * 3600)
    print("Young interval: %.0f s (%.1f min); Daly: %.0f s" % (o["young"], o["young"] / 60, o["daly"]))
    rows = []
    for minutes in (5, 15, 30, 60, 120):
        g = impl.training_goodput(DAY, 6, 120, minutes * 60, 600)
        rows.append([minutes, g["overhead_seconds"] / 60, g["lost_seconds"] / 60, g["goodput"]])
    labkit.table(rows, ["interval min", "overhead min/day", "lost min/day", "goodput"])


def drill(impl):
    """Break it: too frequent checkpoints, slow restarts, and stragglers."""
    labkit.heading("Drill A: checkpoint every 2 minutes")
    for minutes in (2, 30):
        g = impl.training_goodput(DAY, 6, 120, minutes * 60, 600)
        print("interval %3d min: overhead %.0f min/day, goodput %.3f" % (minutes, g["overhead_seconds"] / 60, g["goodput"]))

    labkit.heading("Drill B: restart time grows from 10 to 60 minutes (cold hydrate, reschedule)")
    rows = []
    for restart in (10, 30, 60):
        g = impl.training_goodput(DAY, 6, 120, 1800, restart * 60)
        rows.append([restart, g["restart_total_seconds"] / 60, g["goodput"]])
    labkit.table(rows, ["restart min", "restart min/day", "goodput"])
    print("Elastic training with spare nodes and warm caches cuts restart time.")

    labkit.heading("Drill C: step times per rank")
    st = {0: [2.0, 2.1, 2.0], 1: [2.0, 2.0, 2.1], 2: [2.1, 2.0, 2.0], 3: [2.9, 3.0, 2.8],
          4: [2.0, 2.1, 2.0], 5: [14, 15, 14], 6: None, 7: [2.0, 2.0, 2.1]}
    d = impl.detect_stragglers(st)
    labkit.table([[r, "-" if not v else "%.1f" % sorted(v)[len(v) // 2], d[r]] for r, v in st.items()], ["rank", "median step s", "status"])
    print("Every synchronous step waits for rank 3; rank 5 is stuck and rank 6 stopped reporting.")


def security(impl):
    """Hardening: checkpoint storage and restart."""
    labkit.heading("Security: training reliability")
    rows = [("checkpoint bucket", "encrypted, training identity write, restore read", "ok"),
            ("checkpoint bucket", "world readable", "REVIEW"),
            ("checkpoint integrity", "checksums verified on restore", "ok"),
            ("restart code", "loads only signed or trusted checkpoints", "ok"),
            ("restart code", "pickle from untrusted path", "REVIEW"),
            ("job identity", "namespace scoped", "ok")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: goodput, time to recover and failure detection."""
    labkit.heading("SRE: SLIs from the lesson")
    o = impl.optimal_interval(120, 4 * 3600)
    g = impl.training_goodput(DAY, 6, 120, o["young"], 600)
    print("goodput at the optimal interval: %.3f" % g["goodput"])
    rows = [("warm restart from local cache", 8), ("restart with reschedule and hydrate", 35)]
    labkit.table(rows, ["recovery path", "time to resume training, min"])
    print("Example SLOs: training goodput at least 95%; resume within 15 min for 90% of failures; straggler detected within 5 min.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
