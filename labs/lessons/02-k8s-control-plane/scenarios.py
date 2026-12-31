"""Scenarios for the Lesson 2 lab: a simulated API server with APF and etcd."""
import random

import labkit

LEVELS = {
    "workload-high": {"concurrency": 20, "queue_limit": 50},
    "global-default": {"concurrency": 10, "queue_limit": 20},
    "catch-all": {"concurrency": 2, "queue_limit": 2},
}


def requests(seed=3, n=400):
    rng = random.Random(seed)
    kinds = [("GET", "resource", 0.45), ("LIST", "namespace", 0.2), ("LIST", "cluster", 0.05),
             ("WATCH", "cluster", 0.1), ("PATCH", "resource", 0.1), ("PUT", "resource", 0.05), ("POST", "namespace", 0.05)]
    out = []
    for _ in range(n):
        x = rng.random()
        acc = 0
        for verb, scope, p in kinds:
            acc += p
            if x <= acc:
                break
        base = {"GET": 3, "WATCH": 1, "PATCH": 12, "PUT": 14, "POST": 15}.get(verb, 20)
        if verb == "LIST" and scope == "cluster":
            base = 900
        elif verb == "LIST":
            base = 40
        out.append({"verb": verb, "scope": scope, "latency_ms": round(base * (0.6 + rng.random()), 1)})
    return out


def summarize(impl, reqs, title):
    labkit.heading(title)
    groups = {}
    for r in reqs:
        groups.setdefault(impl.classify_request(r), []).append(r["latency_ms"])
    rows = []
    for k in ("read", "list_namespace", "list_cluster", "mutating"):
        v = groups.get(k, [])
        rows.append([k, len(v), labkit.percentile(v, 50), labkit.percentile(v, 99)])
    labkit.table(rows, ["SLI class", "requests", "p50 ms", "p99 ms"])
    return groups


def baseline(impl):
    """Normal traffic mix."""
    summarize(impl, requests(), "Baseline: API latency by SLI class")
    print("\nNote how cluster-scoped LISTs dominate the tail. One p99 over all requests would hide the difference between classes.")


def simulate_apf(impl, arrivals):
    state = {k: {"executing": 0, "queued": 0} for k in LEVELS}
    counts = {k: {"executing": 0, "queued": 0, "rejected": 0} for k in LEVELS}
    for i, level in enumerate(arrivals):
        decision = impl.apf_admit(level, state, LEVELS)
        counts[level][decision] += 1
        if decision == "executing":
            state[level]["executing"] += 1
        elif decision == "queued":
            state[level]["queued"] += 1
        # every few requests, executing requests finish and queued ones start
        if i % 3 == 2:
            for k in LEVELS:
                done = min(state[k]["executing"], 1 if k == "catch-all" else 4)
                state[k]["executing"] -= done
                moved = min(state[k]["queued"], LEVELS[k]["concurrency"] - state[k]["executing"])
                state[k]["queued"] -= moved
                state[k]["executing"] += moved
    return counts


def drill(impl):
    """Break it: a noisy client floods catch-all with cluster-wide LISTs."""
    rng = random.Random(5)
    normal = [rng.choice(["workload-high"] * 4 + ["global-default"] * 3 + ["catch-all"]) for _ in range(300)]
    labkit.heading("Drill A: normal mix through priority and fairness")
    c = simulate_apf(impl, normal)
    labkit.table([[k, v["executing"], v["queued"], v["rejected"]] for k, v in c.items()], ["priority level", "executed", "queued", "rejected"])
    flood = []
    for lvl in normal:
        flood.append(lvl)
        flood.extend(["catch-all"] * 3)  # noisy client
    labkit.heading("Drill B: noisy client in catch-all")
    c = simulate_apf(impl, flood)
    labkit.table([[k, v["executing"], v["queued"], v["rejected"]] for k, v in c.items()], ["priority level", "executed", "queued", "rejected"])
    wh = c["workload-high"]["rejected"]
    print("\nworkload-high rejections: %d. %s" % (wh, "Controllers kept their share." if wh == 0 else "Controllers were starved: check TODO 2."))
    reqs = requests()
    for r in reqs:
        if r["verb"] == "LIST" and r["scope"] == "cluster":
            r["latency_ms"] *= 4
    summarize(impl, reqs, "Drill C: cluster LIST latency x4 during the flood")


def security(impl):
    """Hardening: flow schemas decide which clients land in which priority level."""
    labkit.heading("Security: flow schemas and priority levels")
    schemas = [
        {"name": "system-leader-election", "subjects": "kube-controller-manager, kube-scheduler", "level": "leader-election"},
        {"name": "workload-controllers", "subjects": "system:nodes, controllers", "level": "workload-high"},
        {"name": "ci-deployer", "subjects": "ci-bot", "level": "global-default"},
        {"name": "debug-tool", "subjects": "group system:authenticated", "level": "workload-high"},
    ]
    rows = []
    for s in schemas:
        risk = s["subjects"].startswith("group system:authenticated") and s["level"] == "workload-high"
        rows.append([s["name"], s["subjects"], s["level"], "REVIEW" if risk else "ok"])
    labkit.table(rows, ["flow schema", "subjects", "priority level", "verdict"])
    print("\nA flow schema that puts every authenticated user into workload-high lets one user or leaked token starve controllers.")
    print("Also check: anonymous access disabled, audit logging on for secret reads, and APF config writable only by cluster admins.")


def sre(impl):
    """SRE check: APF rejections, mutating latency and etcd health."""
    labkit.heading("SRE: SLIs from the lesson")
    groups = {}
    for r in requests(seed=9):
        groups.setdefault(impl.classify_request(r), []).append(r["latency_ms"])
    rows = [[k, labkit.percentile(v, 99)] for k, v in sorted(groups.items())]
    labkit.table(rows, ["SLI class", "p99 ms"])
    for label, stats in (
        ("healthy etcd", {"wal_fsync_p99_ms": 4.2, "leader_changes_1h": 0, "db_bytes": 2.1e9, "quota_bytes": 8e9, "has_leader": True}),
        ("slow disk", {"wal_fsync_p99_ms": 31.0, "leader_changes_1h": 2, "db_bytes": 6.9e9, "quota_bytes": 8e9, "has_leader": True}),
    ):
        p = impl.etcd_health(stats)
        print("\n%s: quota used %s; problems: %s" % (label, labkit.pct(stats["db_bytes"] / stats["quota_bytes"]), ", ".join(p) or "none"))
    print("\nExample SLOs: mutating p99 under 1 s, no rejections in workload-high, etcd WAL fsync p99 under 10 ms.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
