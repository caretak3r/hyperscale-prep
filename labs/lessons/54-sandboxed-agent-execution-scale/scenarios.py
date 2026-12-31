"""Scenarios for the Lesson 54 lab: warm pools, stale members and cost."""
import labkit


def _summary(label, r):
    return [label, r["warm"], r["cold"], r["p95_ms"], r["min_pool"]]


def baseline(impl):
    """Healthy warm pool."""
    labkit.heading("Baseline: 30 claims, pool target 10, refill 1 per claim")
    claims = [{"id": "claim-%02d" % i, "cold": False} for i in range(30)]
    r = impl.simulate_pool(claims, pool_target=10, refill_per_step=1)
    labkit.table([_summary("steady claims", r)], ["case", "warm", "cold", "p95 ms", "min pool"])


def drill(impl):
    """Break it: claims with env, burst, stale pool."""
    rows = []
    steady = [{"id": "c%02d" % i, "cold": False} for i in range(30)]
    rows.append(_summary("steady claims", impl.simulate_pool(steady, 10, 1)))
    env = [{"id": "c%02d" % i, "cold": i % 2 == 0} for i in range(30)]
    rows.append(_summary("half of claims set spec.env", impl.simulate_pool(env, 10, 1)))
    burst = [{"id": "b%02d" % i, "cold": False} for i in range(25)]
    rows.append(_summary("burst of 25 faster than refill", impl.simulate_pool(burst, 10, 0)))
    labkit.heading("Drill A: warm pool bypass and bursts")
    labkit.table(rows, ["case", "warm", "cold", "p95 ms", "min pool"])
    print("A full pool does not help claims that cannot adopt a warm sandbox.")

    labkit.heading("Drill B: template change with pool update policy")
    members = [{"name": "pool-%d" % i, "template_hash": "tmpl-v1" if i < 4 else "tmpl-v2", "claimed": False} for i in range(1, 7)]
    members.append({"name": "session-9", "template_hash": "tmpl-v1", "claimed": True})
    rows = []
    for policy in ["OnReplenish", "Recreate"]:
        s = impl.stale_members(members, "tmpl-v2", policy)
        rows.append([policy, ", ".join(s["stale"]), ", ".join(s["replaced"]) or "-", ", ".join(s["served_stale_risk"]) or "-"])
    labkit.table(rows, ["policy", "stale members", "replaced", "may be served stale"])

    labkit.heading("Drill C: cold-start economics, 600 claims per hour")
    rows = []
    for strat, kw in [("cold", dict(startup_s=40)), ("snapshot", dict(snapshot_cost=0.002, warm_pool_size=30, startup_s=1.5)),
                      ("warm", dict(warm_pool_size=30, startup_s=0.2))]:
        c = impl.pool_cost(strat, 600, 0.05, 0.004, **kw)
        rows.append([strat, "%.2f" % c["cost_per_hour"], c["startup_s"]])
    labkit.table(rows, ["strategy", "cost per hour (units)", "startup s"])


def security(impl):
    """Hardening: sandbox runtime."""
    labkit.heading("Security: sandbox isolation")
    rows = [("runtime", "gVisor or Kata for untrusted code", "ok"),
            ("runtime", "shared kernel containers for hostile code", "REVIEW"),
            ("egress", "default deny, allow-list per template", "ok"),
            ("credentials", "none in the sandbox unless scoped and short-lived", "ok"),
            ("reuse", "sandbox not reused across tenants", "ok"),
            ("pool members", "recreated after template or image change", "ok")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: claim latency and pool headroom."""
    labkit.heading("SRE: SLIs from the lesson")
    warm = [180, 190, 200, 210, 220, 240, 260, 300]
    cold = [32000, 38000, 40000, 41000, 45000]
    print("claim-to-ready warm p95 %d ms; cold p95 %d ms" % (labkit.percentile(warm, 95), labkit.percentile(cold, 95)))
    print("warm-pool headroom: 3 ready of target 10 (%s)" % labkit.pct(0.3))
    print("resume: 990 of 1,000 succeeded (%s)" % labkit.pct(0.99))
    print("Example SLOs: p95 warm claim under 1 s; warm-pool headroom above 20%; 99% resume success.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
