"""Scenarios for the Lesson 30 lab: loader throughput, stalls and cache hit rates."""
import random

import labkit

TIERS = [("object storage", 0.4), ("shared file system", 2.0), ("local NVMe cache", 6.0)]


def baseline(impl):
    """Throughput and stalls per tier."""
    labkit.heading("Baseline: batch 1.5 GB, compute 0.8 s per step, 8 workers at 0.3 GB/s, decode 5 GB/s")
    rows = []
    for name, bw in TIERS:
        t = impl.loader_throughput(bw, 8, 0.3, 5)
        s = impl.stall_fraction(1.5, t, 0.8)
        rows.append([name, bw, t, s["load_seconds"], s["wait_seconds"], labkit.pct(s["gpu_utilization"])])
    labkit.table(rows, ["tier", "tier GB/s", "loader GB/s", "load s", "wait s", "GPU utilization"])


def drill(impl):
    """Break it: too few workers, slow object storage, and a cache smaller than the working set."""
    labkit.heading("Drill A: worker count on local NVMe")
    rows = []
    for w in (1, 2, 4, 8, 16):
        t = impl.loader_throughput(6.0, w, 0.3, 5)
        s = impl.stall_fraction(1.5, t, 0.8)
        rows.append([w, t, labkit.pct(s["stall_fraction"])])
    labkit.table(rows, ["workers", "loader GB/s", "stall"])

    labkit.heading("Drill B: training reads directly from object storage")
    t = impl.loader_throughput(0.4, 8, 0.3, 5)
    s = impl.stall_fraction(1.5, t, 0.8)
    print("loader %.2f GB/s, wait %.2f s per step, GPU utilization %s" % (t, s["wait_seconds"], labkit.pct(s["gpu_utilization"])))

    labkit.heading("Drill C: cache size versus working set (10,000 samples, 3 epochs, shuffled)")
    rng = random.Random(30)
    trace = []
    for _ in range(3):
        epoch = list(range(10000))
        rng.shuffle(epoch)
        trace += epoch
    rows = []
    for size in (1000, 5000, 9000, 10000):
        rows.append([size, labkit.pct(size / 10000), labkit.pct(impl.cache_hit_rate(trace, size))])
    labkit.table(rows, ["cache samples", "share of dataset", "LRU hit rate"])
    print("With random shuffle, an LRU cache smaller than the dataset gets few hits across epochs.")


def security(impl):
    """Hardening: dataset access and caches."""
    labkit.heading("Security: training data")
    rows = [("dataset bucket", "read-only for training identities", "ok"),
            ("dataset bucket", "public or writable by jobs", "REVIEW"),
            ("node cache", "encrypted local disk, cleaned after job", "ok"),
            ("node cache", "left on shared nodes for other tenants", "REVIEW"),
            ("data in transit", "TLS to object storage", "ok"),
            ("dataset provenance", "checksums or signatures recorded", "ok")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: data wait time and cache hit rate."""
    labkit.heading("SRE: SLIs from the lesson (simulated)")
    rows = []
    for name, bw in TIERS:
        t = impl.loader_throughput(bw, 8, 0.3, 5)
        s = impl.stall_fraction(1.5, t, 0.8)
        rows.append([name, s["wait_seconds"], labkit.pct(s["stall_fraction"])])
    labkit.table(rows, ["tier", "data wait s/step", "stall fraction"])
    print("Example SLOs: data stall below 5% of step time; cache hit rate above 90% for cached datasets.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
