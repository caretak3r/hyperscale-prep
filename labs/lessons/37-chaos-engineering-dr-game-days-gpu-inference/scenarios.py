"""Scenarios for the Lesson 37 lab: game-day drills with stop conditions."""
import labkit

H = {"min_availability": 0.999, "max_ttft_p99_ms": 1000}


def drill_samples(bad_from=None, bad_until=None, avail=0.9999, ttft=650, bad_avail=0.97, bad_ttft=2400, n=40):
    out = []
    for t in range(n):
        bad = bad_from is not None and bad_from <= t < bad_until
        out.append({"t_min": t, "availability": bad_avail if bad else avail, "ttft_p99_ms": bad_ttft if bad else ttft})
    return out


def show(impl, label, samples, max_dur=30, delay=1):
    r = impl.run_drill(samples, H, max_dur, delay)
    b = impl.budget_spent([s for s in samples if s["t_min"] < r["fault_removed_min"]])
    return [label, r["outcome"], r["abort_triggered_min"] if r["abort_triggered_min"] is not None else "-",
            r["fault_removed_min"], ", ".join(r["violations"]) or "-", "%.2f" % b["error_minutes"], labkit.pct(b["fraction_of_budget"])]


HEAD = ["drill", "outcome", "abort at min", "fault removed min", "violations", "error minutes", "budget share"]


def baseline(impl):
    """A drill that stays within steady state."""
    labkit.heading("Baseline: region blackhole drill, failover absorbs the fault")
    labkit.table([show(impl, "healthy failover", drill_samples(bad_from=2, bad_until=4, bad_avail=0.9992, bad_ttft=900))], HEAD)
    print("A short dip that stays inside the hypothesis lets the drill complete.")


def drill(impl):
    """Break it: failover too slow, stop conditions missing, and slow abort."""
    labkit.heading("Drill A: survivor cold, SLO violated from minute 3")
    bad = drill_samples(bad_from=3, bad_until=40)
    labkit.table([show(impl, "automatic stop", bad), show(impl, "slow abort (5 min)", bad, delay=5)], HEAD)
    no_stop = impl.budget_spent(bad[:30])
    print("without stop conditions, 30 min drill: %.2f error minutes, %s of monthly budget" % (no_stop["error_minutes"], labkit.pct(no_stop["fraction_of_budget"])))

    labkit.heading("Drill B: TTFT violation only")
    ttft_only = drill_samples(bad_from=6, bad_until=40, bad_avail=0.9999, bad_ttft=3000)
    labkit.table([show(impl, "TTFT burn", ttft_only)], HEAD)
    print("Stop conditions must include latency, not only errors.")

    labkit.heading("Drill C: budget allowance")
    for label, s in (("healthy failover", drill_samples(bad_from=2, bad_until=4, bad_avail=0.9992, bad_ttft=900)), ("no stop conditions", bad[:30])):
        b = impl.budget_spent(s)
        print("%-20s %s of budget, within 10%% allowance: %s" % (label, labkit.pct(b["fraction_of_budget"]), b["within_allowance"]))


def security(impl):
    """Hardening: chaos tooling permissions."""
    labkit.heading("Security: chaos engineering")
    rows = [("chaos controller", "scoped to drill namespaces and clusters", "ok"),
            ("chaos controller", "cluster-admin on production", "REVIEW"),
            ("fault injection", "approved change window, audited", "ok"),
            ("stop conditions", "automatic revert independent of controller", "ok"),
            ("drill targets", "exclude regulated data paths unless approved", "ok"),
            ("credentials", "short-lived, per drill", "ok")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: steady state, budget and abort latency."""
    labkit.heading("SRE: SLIs from the lesson")
    bad = drill_samples(bad_from=3, bad_until=40)
    r = impl.run_drill(bad, H, 30, 1)
    print("drill outcome: %s; abort latency: %s min" % (r["outcome"], r["abort_latency_min"]))
    b = impl.budget_spent([s for s in bad if s["t_min"] < r["fault_removed_min"]])
    print("budget spent: %.2f error minutes (%s of monthly budget)" % (b["error_minutes"], labkit.pct(b["fraction_of_budget"])))
    print("Example SLOs: abort latency within 2 min; each drill spends at most 10% of monthly error budget; steady-state availability 99.9%.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
