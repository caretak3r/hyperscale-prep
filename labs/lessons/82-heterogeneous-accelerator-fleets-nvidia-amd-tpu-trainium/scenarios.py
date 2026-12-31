"""Scenarios for the Lesson 82 lab: heterogeneous accelerator placement, FP8 formats, compile caches.

A CPU simulation of scheduling decisions across silicon pools. It does not run
AMD, TPU or Trainium hardware, compilers or kernels.
"""
import random

import labkit

POOLS = [
    {"name": "nvidia-h100", "free": 3, "ready": True, "isolation": "mig", "needs_aot_cache": False},
    {"name": "amd-mi300x", "free": 6, "ready": True, "isolation": "partition", "needs_aot_cache": False},
    {"name": "tpu-v6e", "free": 4, "ready": True, "isolation": "partition", "needs_aot_cache": True, "compiler_version": "2.1"},
    {"name": "trainium2", "free": 2, "ready": False, "isolation": "time-slicing", "needs_aot_cache": True, "compiler_version": "2.1"},
]


def baseline(impl):
    """Place requests by certification and session affinity."""
    labkit.heading("Baseline: placement across silicon pools (simulated)")
    reqs = [
        ("chat-new", {"certified": ["nvidia-h100", "amd-mi300x"], "session_pool": None}),
        ("chat-followup", {"certified": ["nvidia-h100", "amd-mi300x"], "session_pool": "amd-mi300x"}),
        ("batch-embed", {"certified": ["tpu-v6e", "trainium2"], "session_pool": None}),
        ("uncertified", {"certified": ["trainium2"], "session_pool": None}),
    ]
    rows = [[name, ",".join(r["certified"]), r["session_pool"] or "-", impl.place(r, POOLS) or "pending"] for name, r in reqs]
    labkit.table(rows, ["request", "certified on", "session pool", "placed on"])
    print()
    print("Fallback to secondary silicon happens only when the model is certified on both.")


def drill(impl):
    """Break it: FP8 format mismatch, cross-vendor session routing and compile-cache misses."""
    labkit.heading("Drill A: FP8 checkpoint formats")
    rows = []
    for ck, dev, recal in (("E4M3FN", "E4M3FN", False), ("E4M3FN", "E4M3FNUZ", False), ("E4M3FN", "E4M3FNUZ", True)):
        ok = impl.fp8_compatible(ck, dev, recal)
        rows.append([ck, dev, recal, "run" if ok else "BLOCK: recalibrate first"])
    labkit.table(rows, ["checkpoint", "device", "recalibrated", "decision"])
    print("Deploying an H100 E4M3FN checkpoint on MI300X (E4M3FNUZ) without recalibration silently degrades accuracy.")

    labkit.heading("Drill B: prefix-cache hits when follow-up turns are routed across vendors")
    rng = random.Random(82)
    rows = []
    for label, pinned in (("round-robin across NVIDIA and AMD", False), ("session pinned to one pool", True)):
        hits = 0
        turns = 2000
        for _ in range(turns):
            same_pool = True if pinned else rng.random() < 0.5
            hits += 1 if (same_pool and rng.random() < 0.8) else (1 if rng.random() < 0.05 else 0)
        rows.append([label, labkit.pct(hits / turns, 1)])
    labkit.table(rows, ["routing", "prefix-cache hit rate (simulated)"])
    print("The lesson reports a collapse from 75% to 20% under multi-silicon round-robin.")

    labkit.heading("Drill C: autoscale readiness for TPU/Trainium compile caches")
    rows = []
    pool = POOLS[2]
    for label, cache in (("warm, read-only, same compiler", {"warm": True, "read_only": True, "compiler_version": "2.1"}),
                         ("compiler patch bump", {"warm": True, "read_only": True, "compiler_version": "2.2"}),
                         ("cold cache", {"warm": False, "read_only": True, "compiler_version": "2.1"}),
                         ("writable cache", {"warm": True, "read_only": False, "compiler_version": "2.1"})):
        ok = impl.compile_cache_ready(pool, cache)
        rows.append([label, "scale out (~30 s)" if ok else "compile storm (~15 min)"])
    labkit.table(rows, ["cache state", "scale-out"])


def security(impl):
    """Hardening: tenant isolation on every silicon pool."""
    labkit.heading("Security: isolation per pool for multi-tenant serving")
    rows = []
    for p in POOLS:
        ok = impl.isolation_ok(p, True)
        rows.append([p["name"], p["isolation"], "ok" if ok else "NOT ALLOWED for multi-tenant"])
    labkit.table(rows, ["pool", "isolation", "multi-tenant verdict"])
    print()
    print("Security is only as strong as the weakest silicon pool: hardware MIG on NVIDIA doesn't")
    print("protect tenants if failover drops them onto unisolated time-sliced GPUs elsewhere.")


def sre(impl):
    """SRE check: per-silicon parity and compile-cache hit ratio."""
    rng = random.Random(5)
    labkit.heading("SRE: per-silicon SLIs (simulated)")
    rows = []
    for name, ttft, tpot, drift, hit in (("nvidia-h100", 180, 22, 0.000, 1.0), ("amd-mi300x", 195, 21, 0.012, 1.0),
                                         ("tpu-v6e", 210, 24, 0.018, 0.97), ("trainium2", 240, 26, 0.041, 0.62)):
        ttft_p95 = ttft * rng.uniform(0.95, 1.05)
        verdict = "ok" if drift < 0.03 and hit > 0.9 else "investigate"
        rows.append([name, round(ttft_p95, 1), tpot, drift, hit, verdict])
    labkit.table(rows, ["silicon_pool", "TTFT p95 ms", "TPOT ms", "golden-set drift", "AOT cache hit", "verdict"])
    print()
    print("Normalize vendor metrics into accel_* recording rules. Promise statistical quality")
    print("equivalence, never bit-exact identical outputs across vendors.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
