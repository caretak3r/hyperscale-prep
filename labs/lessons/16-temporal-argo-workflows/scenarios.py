"""Scenarios for the Lesson 16 lab: a miniature durable workflow engine."""
import random

import labkit


def baseline(impl):
    """Activities that fail transiently and then succeed."""
    labkit.heading("Baseline: retries with backoff")
    rng = random.Random(3)
    rows = []
    for name, fail_until in (("fetch-weights", 1), ("validate", 2), ("notify", 0)):
        r = impl.run_with_retries(lambda attempt, f=fail_until: "ok" if attempt > f else (_ for _ in ()).throw(RuntimeError("transient")))
        rows.append([name, r["ok"], r["attempts"], r["elapsed"]])
    labkit.table(rows, ["activity", "ok", "attempts", "simulated seconds"])
    print("\nBackoff doubles the wait after each failure: 1 s, 2 s, 4 s.")


def drill(impl):
    """Break it: an activity that never succeeds, a repeated side effect, and promotion after failed validation."""
    labkit.heading("Drill A: dependency down, retries without and with limits")
    def always_fails(attempt):
        raise RuntimeError("registry unavailable")
    rows = []
    for label, kw in (("max 5 attempts, deadline 60 s", dict(max_attempts=5, deadline=60)),
                      ("max 100 attempts, deadline 30 s", dict(max_attempts=100, deadline=30)),
                      ("max 100 attempts, deadline 100000 s", dict(max_attempts=100, deadline=100000))):
        r = impl.run_with_retries(always_fails, **kw)
        rows.append([label, r["attempts"], r["elapsed"], r.get("reason")])
    labkit.table(rows, ["retry policy", "attempts", "simulated seconds", "stopped by"])
    print("Without tight limits a failing activity keeps retrying and can burn GPU quota or hammer a dependency.")

    labkit.heading("Drill B: activity retried after a timeout, although the first attempt succeeded")
    store = {"applied": {}, "log": []}
    promotions = []
    for i in range(3):
        impl.idempotent_apply(store, "promote-model-v2", lambda: promotions.append("v2") or "promoted")
    print("promote called 3 times; promotions applied: %d; log: %s" % (len(promotions), store["log"]))

    labkit.heading("Drill C: promotion gate")
    cases = [
        ("validation passed", [{"step": "validate", "status": "Succeeded"}]),
        ("validation failed", [{"step": "validate", "status": "Failed"}]),
        ("validation never ran", [{"step": "download", "status": "Succeeded"}]),
        ("already promoted", [{"step": "validate", "status": "Succeeded"}, {"step": "promote", "status": "Succeeded"}]),
    ]
    labkit.table([[n, impl.promotion_gate(h)] for n, h in cases], ["history", "gate decision"])


def security(impl):
    """Hardening: payload contents and activity permissions."""
    labkit.heading("Security: what goes into workflow payloads")
    payloads = [
        ("activity arg", "secret_ref: vault://models/registry-token", "ok"),
        ("activity arg", "token=hf_EXAMPLE_PLAINTEXT_VALUE", "REVIEW"),
        ("visibility field", "model=v2 tenant=team-a", "ok"),
    ]
    rows = []
    for where, value, _ in payloads:
        risk = "token=" in value or "password" in value.lower()
        rows.append([where, value, "REVIEW" if risk else "ok"])
    labkit.table(rows, ["where", "value", "verdict"])
    print("\nHistory and visibility stores keep payloads. Pass secret references, not values, and encrypt payloads with a codec.")
    print("Use mTLS between clients, workers and frontend, authorize per namespace, and give activity workers scoped roles.")


def sre(impl):
    """SRE check: workflow outcomes and schedule-to-start latency."""
    rng = random.Random(16)
    labkit.heading("SRE: SLIs from the lesson")
    outcomes = {"completed": 0, "failed": 0}
    waits = {"gpu-queue": [], "cpu-queue": []}
    for i in range(300):
        q = "gpu-queue" if i % 3 == 0 else "cpu-queue"
        waits[q].append(rng.expovariate(1 / (8.0 if q == "gpu-queue" else 0.5)))
        def act(attempt):
            if rng.random() < 0.25:
                raise RuntimeError("transient")
            return "ok"
        r = impl.run_with_retries(act, max_attempts=4, deadline=30)
        outcomes["completed" if r["ok"] else "failed"] += 1
    total = sum(outcomes.values())
    print("workflows: %d; completed %d (%s); failed %d" % (total, outcomes["completed"], labkit.pct(outcomes["completed"] / total), outcomes["failed"]))
    labkit.table([[q, len(v), labkit.percentile(v, 50), labkit.percentile(v, 99)] for q, v in waits.items()], ["task queue", "activities", "schedule-to-start p50 s", "p99 s"])
    print("\nA growing schedule-to-start latency means workers aren't polling fast enough for that queue.")
    print("Example SLOs: workflow success 99%; schedule-to-start p99 under 5 s. Values here are simulated.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
