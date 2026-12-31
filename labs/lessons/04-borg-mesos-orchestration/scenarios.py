"""Scenarios for the Lesson 4 lab: a miniature priority and gang scheduler."""
import copy
import random

import labkit


def cluster(seed=2, fill=0.6):
    rng = random.Random(seed)
    nodes = []
    for i in range(1, 7):
        n = {"name": "node-%d" % i, "cpu": 16, "pods": []}
        used, k = 0, 0
        while used < fill * 16:
            cpu = rng.choice([2, 4])
            if used + cpu > 16:
                break
            band = rng.choice(["prod", "prod", "batch", "best-effort"])
            n["pods"].append({"name": "%s-%d-%d" % (band[:2], i, k), "cpu": cpu, "band": band})
            used += cpu
            k += 1
        nodes.append(n)
    return nodes


def show(nodes, title):
    labkit.heading(title)
    rows = []
    for n in nodes:
        used = sum(p["cpu"] for p in n["pods"])
        bands = {}
        for p in n["pods"]:
            bands[p["band"]] = bands.get(p["band"], 0) + p["cpu"]
        rows.append([n["name"], "%d/%d" % (used, n["cpu"]), ", ".join("%s:%d" % kv for kv in sorted(bands.items()))])
    labkit.table(rows, ["node", "cpu used", "cpu by band"])


def baseline(impl):
    """Place pods of different bands on a partly full cluster."""
    nodes = cluster()
    show(nodes, "Baseline: cluster before scheduling")
    rows = []
    for pod in ({"name": "batch-new", "cpu": 4, "band": "batch"}, {"name": "prod-new", "cpu": 2, "band": "prod"}, {"name": "be-new", "cpu": 2, "band": "best-effort"}):
        r = impl.schedule(pod, nodes)
        rows.append([pod["name"], pod["band"], pod["cpu"], r["node"], ", ".join(r["victims"]) or "-", r["pending"]])
    labkit.heading("Placements")
    labkit.table(rows, ["pod", "band", "cpu", "node", "victims", "pending"])
    show(nodes, "Cluster after scheduling")


def drill(impl):
    """Break it: fill the cluster, then submit prod work and two competing gangs."""
    nodes = cluster(fill=1.0)
    show(nodes, "Drill A: full cluster")
    rows = []
    for pod in ({"name": "prod-urgent", "cpu": 4, "band": "prod"}, {"name": "batch-late", "cpu": 4, "band": "batch"}, {"name": "be-late", "cpu": 2, "band": "best-effort"}):
        r = impl.schedule(pod, nodes)
        rows.append([pod["name"], pod["band"], r["node"], ", ".join(r["victims"]) or "-", r["pending"]])
    labkit.table(rows, ["pod", "band", "node", "victims", "pending"])
    victims = [v for row in rows for v in row[3].split(", ") if v != "-"]
    prod_victims = [v for v in victims if v.startswith("pr")]
    print("\npreemption victims: %d; prod victims: %d" % (len(victims), len(prod_victims)))

    nodes = [{"name": "g1", "cpu": 8, "pods": []}, {"name": "g2", "cpu": 8, "pods": []}, {"name": "g3", "cpu": 8, "pods": [{"name": "svc", "cpu": 4, "band": "prod"}]}]
    labkit.heading("Drill B: two gangs compete for 5 free slots of 4 CPU")
    for gang in ({"name": "train-a", "workers": 3, "cpu_each": 4}, {"name": "train-b", "workers": 3, "cpu_each": 4}):
        r = impl.gang_schedule(gang, nodes)
        print("%s: placed=%s assignments=%s" % (gang["name"], "yes" if r["placed"] else "no", ", ".join(r["assignments"]) or "-"))
    show(nodes, "After gang attempts")
    print("\nWith all-or-nothing placement, the gang that doesn't fit waits as a whole instead of holding partial capacity.")

    labkit.heading("Drill C: pending pods by queue")
    pods = [{"name": "p1", "gated": True}, {"name": "p2", "seconds_since_failure": 4}, {"name": "p3", "fits_somewhere": False}, {"name": "p4"}]
    labkit.table([[p["name"], impl.pending_queue(p)] for p in pods], ["pod", "queue"])


def security(impl):
    """Hardening: who may create high-priority pods."""
    labkit.heading("Security: PriorityClass access")
    rules = [
        {"subject": "ml-training-team", "priority_classes": "batch, best-effort", "resource_quota": "yes"},
        {"subject": "inference-platform", "priority_classes": "prod", "resource_quota": "yes"},
        {"subject": "notebook-users", "priority_classes": "prod, batch, best-effort", "resource_quota": "no"},
    ]
    rows = []
    for r in rules:
        risk = "prod" in r["priority_classes"] and r["subject"] == "notebook-users"
        rows.append([r["subject"], r["priority_classes"], r["resource_quota"], "REVIEW" if risk else "ok"])
    labkit.table(rows, ["subject", "allowed priority classes", "resource quota", "verdict"])
    print("\nIf any user can create prod-priority pods, they can preempt everyone else's work: a denial of service through the scheduler.")
    print("Restrict PriorityClasses with RBAC, and cap each tenant with ResourceQuota on priority classes.")


def sre(impl):
    """SRE check: scheduling latency per band, pending queues and preemption victims."""
    rng = random.Random(8)
    labkit.heading("SRE: SLIs from the lesson")
    lat = {"prod": [], "batch": [], "best-effort": []}
    for _ in range(500):
        lat["prod"].append(rng.expovariate(1 / 0.4))
        lat["batch"].append(rng.expovariate(1 / 3.0))
        lat["best-effort"].append(rng.expovariate(1 / 8.0))
    labkit.table([[b, len(v), labkit.percentile(v, 50), labkit.percentile(v, 99)] for b, v in lat.items()], ["band", "pods", "p50 s", "p99 s"])
    pending = [{"gated": True}] * 6 + [{"seconds_since_failure": 2}] * 3 + [{"fits_somewhere": False}] * 4 + [{}] * 2
    counts = {}
    for p in pending:
        q = impl.pending_queue(p)
        counts[q] = counts.get(q, 0) + 1
    print()
    labkit.table([[q, counts.get(q, 0)] for q in ("active", "backoff", "unschedulable", "gated")], ["queue", "pending pods"])
    print("\nExample SLOs: prod scheduling p99 under 5 s; prod preemption victims close to zero.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
