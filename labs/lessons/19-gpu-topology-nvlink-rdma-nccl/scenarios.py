"""Scenarios for the Lesson 19 lab: topology-aware bandwidth and placement."""
import itertools
import random

import labkit

TOPO = {
    "gpus": {"a0": "node-a", "a1": "node-a", "a2": "node-a", "a3": "node-a",
             "b0": "node-b", "b1": "node-b", "b2": "node-b", "b3": "node-b",
             "c0": "node-c", "c1": "node-c"},
    "nvlink": [("a0", "a1"), ("a0", "a2"), ("a0", "a3"), ("a1", "a2"), ("a1", "a3"), ("a2", "a3"),
               ("b0", "b1"), ("b2", "b3")],
    "node_links": {("node-a", "node-b"): "rdma", ("node-a", "node-c"): "tcp", ("node-b", "node-c"): "tcp"},
}


def baseline(impl):
    """Bandwidth of each kind of link."""
    labkit.heading("Baseline: link bandwidth by path")
    pairs = [("a0", "a1"), ("a0", "b0"), ("b0", "b2"), ("a0", "c0"), ("b0", "c1")]
    labkit.table([[a, b, TOPO["gpus"][a], TOPO["gpus"][b], impl.link_bandwidth(a, b, TOPO)] for a, b in pairs],
                 ["gpu A", "gpu B", "node A", "node B", "GB/s"])
    print("\nValues are simplified model numbers, not measurements.")


def drill(impl):
    """Break it: NVLink missing between some GPUs, RDMA falling back to TCP, and naive placement."""
    labkit.heading("Drill A: placements for a 4-GPU job")
    placements = [("4 GPUs on node-a (full NVLink)", ["a0", "a1", "a2", "a3"]),
                  ("4 GPUs on node-b (partial NVLink)", ["b0", "b1", "b2", "b3"]),
                  ("2 on node-a, 2 on node-b (RDMA)", ["a0", "a1", "b0", "b1"]),
                  ("2 on node-a, 2 on node-c (TCP)", ["a0", "a1", "c0", "c1"])]
    labkit.table([[n, ", ".join(p), impl.collective_bandwidth(p, TOPO)] for n, p in placements], ["placement", "GPUs", "ring bandwidth GB/s"])

    labkit.heading("Drill B: RDMA link between node-a and node-b fails over to TCP")
    topo = dict(TOPO, node_links=dict(TOPO["node_links"]))
    before = impl.collective_bandwidth(["a0", "a1", "b0", "b1"], topo)
    topo["node_links"][("node-a", "node-b")] = "tcp"
    after = impl.collective_bandwidth(["a0", "a1", "b0", "b1"], topo)
    print("before: %s GB/s; after fallback: %s GB/s" % (before, after))

    labkit.heading("Drill C: topology-aware placement")
    free = ["b2", "b3", "c0", "a2", "a3", "c1"]
    naive = ["a2", "b2", "c0", "c1"]  # spread across nodes without checking links
    best = impl.best_placement(4, free, TOPO)
    print("naive (spread across nodes): %s -> %s GB/s" % (", ".join(naive), impl.collective_bandwidth(naive, TOPO)))
    print("best placement:          %s -> %s GB/s" % (", ".join(best), impl.collective_bandwidth(best, TOPO)))


def security(impl):
    """Hardening: RDMA fabric isolation."""
    labkit.heading("Security: the RDMA plane")
    rows = [("RDMA fabric shared across tenants", "REVIEW"), ("RDMA fabric per tenant or job with partitioning keys", "ok"),
            ("GPUDirect RDMA without IOMMU or access controls", "REVIEW"), ("NCCL debug logs exposing host paths in shared storage", "REVIEW")]
    labkit.table(rows, ["configuration", "verdict"])
    print("\nRDMA often bypasses kernel network policy. Isolate the fabric per tenant, and keep credentials off that plane.")


def sre(impl):
    """SRE check: NCCL bus bandwidth against a baseline."""
    rng = random.Random(19)
    labkit.heading("SRE: NCCL bus bandwidth vs baseline (simulated)")
    base = {"node-a NVLink": 235.0, "node-b NVLink": 180.0, "node-a to node-b RDMA": 45.0}
    rows = []
    for k, b in base.items():
        measured = b * (0.97 + rng.random() * 0.05)
        if k == "node-b NVLink":
            measured = b * 0.55
        ratio = measured / b
        rows.append([k, b, measured, labkit.pct(ratio), "ok" if ratio >= 0.85 else "REGRESSION"])
    labkit.table(rows, ["path", "baseline GB/s", "measured GB/s", "of baseline", "verdict"])
    print("\nExample SLO: NCCL bus bandwidth at least 85% of the baseline for each path class.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
