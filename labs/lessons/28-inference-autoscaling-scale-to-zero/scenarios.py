"""Scenarios for the Lesson 28 lab: autoscaling with cold starts and scale-to-zero."""
import labkit

DEMAND = [10] * 6 + [35] * 14 + [20] * 6 + [8] * 10


def series(xs):
    return " ".join("%2d" % x for x in xs)


def baseline(impl):
    """Desired replicas from queued tokens."""
    labkit.heading("Baseline: desired replicas for queued tokens, target 10,000 tokens per replica")
    labkit.table([[q, impl.desired_replicas(q, 10000), impl.desired_replicas(q, 10000, min_replicas=0)] for q in (0, 5000, 10000, 25000, 90000, 500000)],
                 ["queued tokens", "desired (min 1)", "desired (min 0)"])
    labkit.heading("Autoscaler over a traffic step, counting pending replicas")
    r = impl.simulate_autoscaler(DEMAND, 10, 4, True)
    print("demand:  " + series(DEMAND))
    print("ready:   " + series(r["ready"]))
    print("total:   " + series(r["replicas_series"]))
    print("steps over capacity: %d; scale events: %d" % (r["slo_miss_steps"], r["scale_events"]))


def drill(impl):
    """Break it: ignoring pending replicas, slow cold starts, and scale-to-zero."""
    labkit.heading("Drill A: pending replicas not counted during a 4-step cold start")
    rows = []
    for label, cp in (("count pending", True), ("ignore pending", False)):
        r = impl.simulate_autoscaler(DEMAND, 10, 4, cp)
        rows.append([label, max(r["replicas_series"]), r["scale_events"], r["slo_miss_steps"]])
        print("%-15s total: %s" % (label, series(r["replicas_series"])))
    labkit.table(rows, ["controller", "max replicas", "scale events", "steps over capacity"])

    labkit.heading("Drill B: cold start grows to 8 steps (node provisioning)")
    rows = []
    for cs in (2, 4, 8):
        r = impl.simulate_autoscaler(DEMAND, 10, cs, True)
        rows.append([cs, r["slo_miss_steps"], r["scale_events"]])
    labkit.table(rows, ["cold start steps", "steps over capacity", "scale events"])
    print("Long cold starts mean capacity arrives late; warm pools or pre-provisioned nodes shorten them.")

    labkit.heading("Drill C: scale-to-zero versus a warm pool")
    traffic = [4] * 4 + [0] * 12 + [3] * 3 + [0] * 12 + [6] * 4
    rows = []
    for label, warm in (("scale to zero", 0), ("warm pool of 1", 1)):
        z = impl.scale_to_zero(traffic, 4, 5, warm)
        rows.append([label, z["cold_delayed"], z["gpu_steps"], z["zero_steps"]])
    labkit.table(rows, ["policy", "requests delayed by cold start", "GPU-steps used", "steps at zero"])


def security(impl):
    """Hardening: autoscaler permissions and metric integrity."""
    labkit.heading("Security: autoscaling")
    rows = [("autoscaler identity", "scale own Deployments only", "ok"),
            ("autoscaler identity", "cluster-admin", "REVIEW"),
            ("metrics endpoint", "authenticated, NetworkPolicy", "ok"),
            ("external scaler", "signed or authenticated queries", "ok"),
            ("max replicas", "bounded to quota", "ok"),
            ("max replicas", "unbounded", "REVIEW: cost exhaustion"),
            ("scale-to-zero activation", "only from trusted request metrics", "ok")]
    labkit.table(rows, ["control", "configuration", "verdict"])
    print("\nAn attacker who can inflate metrics or remove max replica bounds can exhaust GPU quota and budget.")


def sre(impl):
    """SRE check: SLO burn during scale-up and cold-start delay."""
    labkit.heading("SRE: SLIs from the lesson (simulated)")
    rows = []
    for label, cp, cs in (("pending counted, cold start 4", True, 4), ("pending ignored, cold start 4", False, 4), ("pending counted, cold start 8", True, 8)):
        r = impl.simulate_autoscaler(DEMAND, 10, cs, cp)
        rows.append([label, labkit.pct(1 - r["slo_miss_steps"] / len(DEMAND)), r["scale_events"]])
    labkit.table(rows, ["controller", "steps within capacity", "scale events"])
    print("Example SLOs: TTFT within target for 99% of requests during scale-up; scale from zero to ready within the cold-start budget.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
