"""Scenarios for the Lesson 44 lab: watch fan-out, APF and etcd capacity."""
import labkit

LEVELS = {"leader-election": {"share": 0.2, "queue_limit": 50}, "workload": {"share": 0.5, "queue_limit": 100}, "batch": {"share": 0.3, "queue_limit": 20}}


def baseline(impl):
    """Watch fan-out for a large cluster."""
    labkit.heading("Baseline: watch fan-out")
    rows = []
    for watchers in (1000, 10000, 50000):
        r = impl.watch_fanout(watchers, 5000, 3, 120)
        rows.append([watchers, r["events_per_min"], r["relist_mb"] / 1024])
    labkit.table(rows, ["watchers", "watch events/min at 120 changes/min", "full relist GB"])
    labkit.heading("etcd usage")
    e = impl.etcd_capacity([{"name": "pods", "count": 150000, "avg_kb": 8}, {"name": "events", "count": 100000, "avg_kb": 2},
                            {"name": "leases", "count": 12000, "avg_kb": 0.3}, {"name": "custom resources", "count": 50000, "avg_kb": 6}])
    print("used %.2f GB of 8 GB (%s); largest: %s; alarm: %s" % (e["used_gb"], labkit.pct(e["utilization"]), e["top"], e["alarm"]))


def show_apf(impl, reqs, title):
    labkit.heading(title)
    s = impl.apf_simulate(reqs, LEVELS, 100)
    labkit.table([[l, v["executed"], v["queued"], v["rejected"]] for l, v in s.items()], ["priority level", "executed", "queued", "rejected"])
    return s


def drill(impl):
    """Break it: LIST storm, relist after restart, and runaway events."""
    normal = []
    for i in range(600):
        normal.append({"level": "workload", "cost": 1})
        if i % 5 == 0:
            normal.append({"level": "leader-election", "cost": 1})
    show_apf(impl, normal, "Drill A: normal traffic")
    storm = []
    for i in range(600):
        storm += [{"level": "batch", "cost": 2}] * 3
        storm.append({"level": "workload", "cost": 1})
        if i % 5 == 0:
            storm.append({"level": "leader-election", "cost": 1})
    show_apf(impl, storm, "Drill A: LIST storm from batch clients")
    print("Reserved shares keep leader-election requests, such as node heartbeats, from being starved.")

    labkit.heading("Drill B: relist storm after API server restart")
    rows = []
    for watchers in (10000, 50000, 100000):
        r = impl.watch_fanout(watchers, 20000, 3, 0)
        rows.append([watchers, r["relist_mb"] / 1024])
    labkit.table(rows, ["watchers reconnecting", "data read if all relist GB"])
    print("Watch caches and paginated lists reduce relist cost; roll API servers one at a time.")

    labkit.heading("Drill C: runaway Events fill etcd")
    for events in (100000, 1000000, 3000000):
        e = impl.etcd_capacity([{"name": "pods", "count": 150000, "avg_kb": 8}, {"name": "events", "count": events, "avg_kb": 2},
                                {"name": "custom resources", "count": 50000, "avg_kb": 6}])
        print("events %8d: used %.2f GB (%s), largest %s, NOSPACE alarm: %s" % (events, e["used_gb"], labkit.pct(e["utilization"]), e["top"], e["alarm"]))


def security(impl):
    """Hardening: control-plane access."""
    labkit.heading("Security: control plane")
    rows = [("etcd", "TLS, client certs, disk encryption", "ok"),
            ("etcd", "plaintext peer traffic", "REVIEW"),
            ("LIST permissions", "scoped RBAC, no broad list for workloads", "ok"),
            ("APF", "separate priority levels for system and tenants", "ok"),
            ("admission webhooks", "failurePolicy chosen deliberately, monitored", "ok"),
            ("audit logs", "enabled and shipped", "ok")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: API latency, APF rejections and watch load."""
    labkit.heading("SRE: SLIs from the lesson (simulated)")
    storm = []
    for i in range(600):
        storm += [{"level": "batch", "cost": 2}] * 3 + [{"level": "workload", "cost": 1}]
        if i % 5 == 0:
            storm.append({"level": "leader-election", "cost": 1})
    s = impl.apf_simulate(storm, LEVELS, 100)
    labkit.table([[l, v["rejected"], v["queued"]] for l, v in s.items()], ["priority level", "rejected", "queued"])
    e = impl.etcd_capacity([{"name": "pods", "count": 150000, "avg_kb": 8}, {"name": "events", "count": 100000, "avg_kb": 2}])
    print("etcd utilization: %s" % labkit.pct(e["utilization"]))
    print("Example SLOs: API read latency p99 within 1 s; zero leader-election rejections; etcd utilization below 80%.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
