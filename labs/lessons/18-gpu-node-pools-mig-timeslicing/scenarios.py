"""Scenarios for the Lesson 18 lab: GPU allocation modes, SKU isolation and pool health."""
import random

import labkit


def cluster():
    return [
        {"name": "a100-1", "sku": "a100", "gpus": [
            {"id": "g0", "healthy": True, "mig": [{"profile": "1g.6gb", "used": False} for _ in range(7)], "shared_slots": 0, "shared_used": 0},
            {"id": "g1", "healthy": True, "mig": [], "shared_slots": 0, "shared_used": 0}]},
        {"name": "rtx-1", "sku": "rtx3090", "gpus": [
            {"id": "g0", "healthy": True, "mig": [], "shared_slots": 4, "shared_used": 0}]},
    ]


def show_nodes(nodes, title):
    labkit.heading(title)
    rows = []
    for n in nodes:
        for g in n["gpus"]:
            mig = g.get("mig", [])
            rows.append([n["name"], n["sku"], g["id"], g.get("healthy", True),
                         "%d/%d used" % (sum(1 for s in mig if s["used"]), len(mig)) if mig else "-",
                         "%d/%d" % (g.get("shared_used", 0), g.get("shared_slots", 0)), g.get("whole_used", False)])
    labkit.table(rows, ["node", "sku", "gpu", "healthy", "MIG slices", "shared slots", "whole used"])


def run_requests(impl, nodes, reqs):
    rows = []
    for name, req in reqs:
        r = impl.allocate_gpu(req, nodes)
        rows.append([name, req["mode"], req.get("count", 1), req.get("sku", "-"), r["node"], ", ".join(r["devices"]) or "-"])
    labkit.table(rows, ["pod", "mode", "count", "sku", "node", "devices"])


def baseline(impl):
    """Allocate whole GPUs, MIG slices and shared slots."""
    nodes = cluster()
    show_nodes(nodes, "Baseline: cluster")
    run_requests(impl, nodes, [
        ("mig-notebook-1", {"mode": "mig", "count": 2, "profile": "1g.6gb"}),
        ("serve-3090", {"mode": "whole", "count": 1, "sku": "rtx3090"}),
        ("train-a100", {"mode": "whole", "count": 1, "sku": "a100"}),
    ])
    show_nodes(nodes, "After allocation")


def drill(impl):
    """Break it: capacity runs out, a GPU fails, and SKU isolation is missing."""
    nodes = cluster()
    labkit.heading("Drill A: more MIG requests than slices")
    run_requests(impl, nodes, [("mig-%d" % i, {"mode": "mig", "count": 3, "profile": "1g.6gb"}) for i in range(1, 4)])
    print("Seven 1g.6gb slices fit two pods of 3; the third pod stays pending.")

    nodes = cluster()
    nodes[1]["gpus"][0]["healthy"] = False
    labkit.heading("Drill B: the RTX 3090 reports unhealthy")
    run_requests(impl, nodes, [("serve-3090", {"mode": "whole", "count": 1, "sku": "rtx3090"}),
                               ("shared-notebooks", {"mode": "shared", "count": 2, "sku": "rtx3090"})])

    labkit.heading("Drill C: SKU isolation")
    a100 = {"labels": {"sku": "a100"}, "taints": ["sku=a100:NoSchedule"]}
    rtx = {"labels": {"sku": "rtx3090"}, "taints": []}
    pods = [("latency-serving", {"required_sku": "a100", "tolerations": ["sku=a100:NoSchedule"]}),
            ("batch-notebook", {"required_sku": None, "tolerations": []}),
            ("mislabelled-serving", {"required_sku": "a100", "tolerations": []})]
    rows = []
    for pn, p in pods:
        rows.append([pn, impl.sku_allowed(p, a100), impl.sku_allowed(p, rtx)])
    labkit.table(rows, ["pod", "allowed on a100 node", "allowed on rtx3090 node"])
    print("\nmislabelled-serving requires a100 but lacks the toleration, so it can't schedule anywhere: check taints and tolerations together.")


def security(impl):
    """Hardening: isolation differences between sharing modes."""
    labkit.heading("Security: sharing modes and isolation")
    rows = [
        ("whole GPU", "dedicated", "memory isolated", "strongest; use for untrusted tenants"),
        ("MIG", "hardware partitioned", "memory and fault isolated per slice", "good for multi-tenant inference on supported GPUs"),
        ("time-slicing", "shared by switching", "no memory isolation", "only within one trust domain"),
    ]
    labkit.table(rows, ["mode", "compute", "memory", "guidance"])
    print("\nThe RTX 3090 does not support MIG, so on your machine the choice is whole GPU or time-slicing.")
    print("Don't time-slice GPUs across hostile tenants, and keep device plugin DaemonSets pinned and restricted.")


def sre(impl):
    """SRE check: healthy-GPU ratio and GPU wait time."""
    rng = random.Random(18)
    labkit.heading("SRE: SLIs from the lesson")
    rows = []
    for pool, n, bad, scale in (("a100", 32, 1, 20), ("rtx3090", 8, 1, 60)):
        gpus = [{"healthy": i >= bad} for i in range(n)]
        waits = [rng.expovariate(1 / scale) for _ in range(200)]
        h = impl.gpu_pool_health(gpus, waits)
        rows.append([pool, n, labkit.pct(h["healthy_ratio"]), h["wait_p50"], h["wait_p99"]])
    labkit.table(rows, ["pool", "GPUs", "healthy-GPU ratio", "wait p50 s", "wait p99 s"])
    print("\nExample SLOs: healthy-GPU ratio at least 98% per pool; GPU wait p99 under 5 minutes for serving. Values are simulated.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
