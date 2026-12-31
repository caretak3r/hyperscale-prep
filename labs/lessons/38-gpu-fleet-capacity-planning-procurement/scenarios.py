"""Scenarios for the Lesson 38 lab: capacity at SLO, forecasts and reservation mix."""
import labkit

F = {"p50": 80000, "p90": 110000, "p99": 150000, "tokens_per_s_per_gpu_at_slo": 1400}
PRICES = {"reserved": 2.10, "on_demand": 3.20, "spot": 1.05}


def baseline(impl):
    """Plan from forecast percentiles."""
    labkit.heading("Baseline: forecast and plan at 1,400 tokens/s per GPU at SLO")
    p = impl.forecast_plan(F)
    labkit.table([[k, F[k]] for k in ("p50", "p90", "p99")], ["forecast", "demand tokens/s"])
    labkit.table([[k, v] for k, v in p.items()], ["plan", "GPUs"])
    c = impl.mix_cost(p, PRICES)
    labkit.table([[k, v] for k, v in c.items()], ["strategy", "monthly cost"])


def drill(impl):
    """Break it: sizing from peak throughput, failover reserve, and forecast bias."""
    labkit.heading("Drill A: peak throughput vs goodput at SLO")
    peak = 2600
    rows = []
    for label, t in (("peak throughput 2,600 tokens/s/GPU", peak), ("goodput at SLO 1,400 tokens/s/GPU", F["tokens_per_s_per_gpu_at_slo"])):
        rows.append([label, impl.gpus_needed(F["p90"], t, 0.2)])
    labkit.table(rows, ["sizing basis", "GPUs for p90 + 20%"])
    print("Sizing from peak throughput under-provisions and misses the latency SLO.")

    labkit.heading("Drill B: failover reserve")
    rows = []
    for r in (0.0, 0.5, 1.0):
        p = impl.forecast_plan(F, r)
        rows.append([labkit.pct(r), p["planned"]])
    labkit.table(rows, ["failover reserve", "planned GPUs"])
    print("A DR survivor that relies on on-demand capacity may find none available during a regional event.")

    labkit.heading("Drill C: forecast biased high by 30%")
    high = dict(F, p50=F["p50"] * 1.3, p90=F["p90"] * 1.3)
    p = impl.forecast_plan(high)
    actual = impl.gpus_needed(F["p50"], F["tokens_per_s_per_gpu_at_slo"], 0.0)
    print("reserved floor from biased forecast: %d GPUs; GPUs needed at actual p50: %d" % (p["reserved"], actual))
    print("Idle reserved GPUs can be lent to preemptible batch work through scheduler cohorts.")


def security(impl):
    """Hardening: capacity data and procurement."""
    labkit.heading("Security: capacity planning")
    rows = [("capacity ledger", "access controlled, change audited", "ok"),
            ("demand data", "aggregated, no customer prompts", "ok"),
            ("procurement approvals", "separation of duties", "ok"),
            ("cloud quota changes", "restricted role", "ok"),
            ("vendor access", "least privilege", "ok")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: capacity at SLO, demand vs capacity and reserve."""
    labkit.heading("SRE: SLIs from the lesson")
    p = impl.forecast_plan(F, 0.5)
    capacity = p["planned"] * F["tokens_per_s_per_gpu_at_slo"]
    print("planned capacity at SLO: %d tokens/s; p90 demand %d tokens/s; utilization at p90: %s" % (capacity, F["p90"], labkit.pct(F["p90"] / capacity)))
    print("reserve SLI: healthy allocatable GPUs 118 / planned reserve 120 = %s" % labkit.pct(118 / 120))
    print("Example SLOs: demand within capacity at SLO; reserve at least 95% healthy and allocatable.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
