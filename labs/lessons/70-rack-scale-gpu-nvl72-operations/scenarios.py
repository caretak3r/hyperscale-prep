"""Scenarios for the Lesson 70 lab: rack domains, placement and cooling."""
import labkit


def trays(n=18, unhealthy=(), unschedulable=()):
    return [{"id": "tray-%02d" % i, "gpus": 4, "healthy": i not in unhealthy, "schedulable": i not in unschedulable} for i in range(1, n + 1)]


def switches(bad=()):
    return [{"id": "nvswitch-%d" % i, "healthy": i not in bad} for i in range(1, 10)]


def baseline(impl):
    """Healthy rack."""
    labkit.heading("Baseline: one healthy NVL72-style rack")
    d = impl.domain_health(trays(), switches())
    print("healthy trays %d, schedulable GPUs %d, fabric ok %s, capacity %s" % (d["healthy_trays"], d["schedulable_gpus"], d["fabric_ok"], labkit.pct(d["capacity_fraction"])))
    p = impl.power_cooling({"power_kw": 95, "power_limit_kw": 120, "inlet_c": 24, "coolant_flow_lpm": 110, "min_flow_lpm": 80})
    print("power and cooling: %s, headroom %.0f kW" % (p["status"], p["headroom_kw"]))


def drill(impl):
    """Break it: tray failures, switch failure, placement, cooling."""
    labkit.heading("Drill A: tray and switch failures")
    rows = []
    for label, t, s in [("healthy", trays(), switches()),
                        ("2 trays unhealthy", trays(unhealthy=(4, 9)), switches()),
                        ("1 tray cordoned", trays(unschedulable=(12,)), switches()),
                        ("NVLink switch failed", trays(), switches(bad=(3,)))]:
        d = impl.domain_health(t, s)
        rows.append([label, d["healthy_trays"], d["schedulable_gpus"], ", ".join(d["unhealthy_switches"]) or "-", d["fabric_ok"], labkit.pct(d["capacity_fraction"])])
    labkit.table(rows, ["case", "healthy trays", "schedulable GPUs", "unhealthy switches", "fabric ok", "capacity"])

    labkit.heading("Drill B: placement on full and partial racks")
    jobs = [{"id": "train-64", "gpus": 64}, {"id": "infer-4", "gpus": 4}, {"id": "train-16", "gpus": 16}, {"id": "infer-2", "gpus": 2}, {"id": "train-32", "gpus": 32}]
    cases = [("two healthy racks", [{"id": "rack-a", "free_gpus": 72, "fabric_ok": True}, {"id": "rack-b", "free_gpus": 72, "fabric_ok": True}]),
             ("rack-b fabric degraded, partial capacity", [{"id": "rack-a", "free_gpus": 40, "fabric_ok": True}, {"id": "rack-b", "free_gpus": 32, "fabric_ok": False}])]
    for label, racks in cases:
        r = impl.place_jobs(jobs, racks)
        print("%s:" % label)
        labkit.table([[j["id"], j["gpus"], r["placed"].get(j["id"], "unplaced")] for j in jobs] + [["free", "", ", ".join("%s %d" % kv for kv in sorted(r["free"].items()))]],
                     ["job", "GPUs", "rack"])

    labkit.heading("Drill C: power and cooling")
    base = {"power_kw": 95, "power_limit_kw": 120, "inlet_c": 24, "coolant_flow_lpm": 110, "min_flow_lpm": 80}
    cases = [("normal", base), ("near power limit", dict(base, power_kw=116)), ("hot inlet", dict(base, inlet_c=34)),
             ("coolant flow low", dict(base, coolant_flow_lpm=60)), ("leak detected", dict(base, leak_detected=True))]
    labkit.table([[n, (lambda p: p["status"])(impl.power_cooling(r)), ", ".join(impl.power_cooling(r)["actions"]) or "-", "%.0f" % impl.power_cooling(r)["headroom_kw"]] for n, r in cases],
                 ["case", "status", "actions", "headroom kW"])


def security(impl):
    """Hardening: shared fabric."""
    labkit.heading("Security: rack-scale fabric")
    rows = [("NVLink domain", "one tenant per ComputeDomain", "ok"),
            ("NVLink domain", "untrusted tenants sharing IMEX domain", "REVIEW"),
            ("BMC and Redfish", "isolated management network, rotated credentials", "ok"),
            ("firmware", "signed updates, measured boot", "ok"),
            ("RMA", "sanitize GPUs and trays before return", "ok")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: rack SLIs."""
    labkit.heading("SRE: SLIs from the lesson")
    d = impl.domain_health(trays(unhealthy=(4,), unschedulable=(9,)), switches())
    print("rack capacity: %d schedulable healthy trays of 18 (%s)" % (d["healthy_trays"], labkit.pct(d["capacity_fraction"])))
    print("fabric health summary: OK on 71 of 72 GPUs; NVLink recovery events 2, recovery failed 0")
    print("ComputeDomains ready: 15 of 15; creation to Ready p95 40 s")
    print("cooling: inlet 24 C, leak sensors clear")
    print("Example SLOs: >= 97% of GPUs healthy and schedulable; ComputeDomains ready within target.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
