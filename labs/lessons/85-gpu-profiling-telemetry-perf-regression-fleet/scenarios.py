"""Scenarios for the Lesson 85 lab: reading DCGM profiling counters, the profiling ladder, and CI gates.

Uses synthetic counter samples shaped like the patterns in the lesson. The build
machine has no GPU, so nothing here reads real DCGM, CUPTI or Nsight data. On
your RTX 3090 you can compare with real dcgm-exporter output (optional step).
"""
import random
import statistics

import labkit

SAMPLES = {
    "healthy FP8 GEMM": {"GPU_UTIL": 100, "GR_ENGINE_ACTIVE": 0.97, "PIPE_TENSOR_ACTIVE": 0.72, "DRAM_ACTIVE": 0.55, "SM_ACTIVE": 0.96},
    "decode, bandwidth-bound": {"GPU_UTIL": 100, "GR_ENGINE_ACTIVE": 0.93, "PIPE_TENSOR_ACTIVE": 0.18, "DRAM_ACTIVE": 0.86, "SM_ACTIVE": 0.90},
    "Python launch bubbles": {"GPU_UTIL": 100, "GR_ENGINE_ACTIVE": 0.48, "PIPE_TENSOR_ACTIVE": 0.22, "DRAM_ACTIVE": 0.40, "SM_ACTIVE": 0.47},
    "NCCL straggler spin-wait": {"GPU_UTIL": 100, "GR_ENGINE_ACTIVE": 0.96, "PIPE_TENSOR_ACTIVE": 0.04, "DRAM_ACTIVE": 0.08, "SM_ACTIVE": 0.95},
}


def baseline(impl):
    """Classify synthetic counter samples."""
    labkit.heading("Baseline: GPU_UTIL vs DCGM profiling counters (synthetic samples)")
    rows = [[k, v["GPU_UTIL"], v["GR_ENGINE_ACTIVE"], v["PIPE_TENSOR_ACTIVE"], v["DRAM_ACTIVE"], v["SM_ACTIVE"],
             impl.classify_bottleneck(v)] for k, v in SAMPLES.items()]
    labkit.table(rows, ["sample", "GPU_UTIL %", "GR_ENGINE", "PIPE_TENSOR", "DRAM", "SM", "classification"])
    print()
    print("Every sample reports 100% GPU utilization. Only the profiling counters tell them apart.")


def drill(impl):
    """Break it: the observer effect, profiler placement, and a flaky CI gate."""
    labkit.heading("Drill A: the observer effect")
    rng = random.Random(85)
    truth = [24 + rng.gauss(0, 0.4) for _ in range(200)]
    stacked = [t * 1.3 + rng.gauss(0, 0.6) for t in truth]
    labkit.table([["with_stack=False (pass 1)", round(statistics.mean(truth), 2)],
                  ["with_stack=True + record_shapes", round(statistics.mean(stacked), 2)]],
                 ["profiler setting", "mean step ms (simulated)"])
    print("with_stack=True adds 20-40% Python overhead and creates fake host bubbles.")

    labkit.heading("Drill B: profiling blast-radius ladder")
    rows = []
    for tier in ("dcgm", "ebpf", "kineto", "nsys", "ncu"):
        rows.append([tier] + ["allowed" if impl.profiling_allowed(tier, t) else "blocked" for t in ("fleet", "canary", "lab")])
    labkit.table(rows, ["tier", "fleet", "canary", "lab"])

    labkit.heading("Drill C: CI performance gate, unlocked vs locked clocks")
    rows = []
    for label, noise in (("unlocked boost clocks", 0.05), ("locked clocks + 60 s warmup", 0.008)):
        rng = random.Random(4)
        base = [20 * (1 + rng.gauss(0, noise)) for _ in range(30)]
        same = [20 * (1 + rng.gauss(0, noise)) for _ in range(30)]
        slower = [21.2 * (1 + rng.gauss(0, noise)) for _ in range(30)]
        flags_same = sum(impl.regression(statistics.median(base), x, 0.04) for x in same)
        flags_slow = sum(impl.regression(statistics.median(base), x, 0.04) for x in slower)
        rows.append([label, f"{flags_same}/30", f"{flags_slow}/30"])
    labkit.table(rows, ["setup", "false alarms on identical commits", "caught 6% slower build"])
    print("Closed-loop benchmarks with unlocked clocks lie; the lesson's gate locks clocks.")


def security(impl):
    """Hardening: profiling configuration on multi-tenant nodes."""
    configs = {
        "hardened": {"restrict_profiling_to_admin": 1, "multi_tenant": True, "capabilities": [], "host_pid": False, "start_profile_public": False},
        "counters-open": {"restrict_profiling_to_admin": 0, "multi_tenant": True, "capabilities": [], "host_pid": False, "start_profile_public": False},
        "privileged-pod": {"restrict_profiling_to_admin": 1, "multi_tenant": True, "capabilities": ["CAP_SYS_PTRACE"], "host_pid": True, "start_profile_public": False},
        "public-endpoint": {"restrict_profiling_to_admin": 1, "multi_tenant": True, "capabilities": [], "host_pid": False, "start_profile_public": True},
    }
    labkit.heading("Security: profiling configuration checks")
    rows = [[k, ", ".join(impl.profiling_config_violations(c)) or "-",
             "ok" if not impl.profiling_config_violations(c) else "fix"] for k, c in configs.items()]
    labkit.table(rows, ["config", "violations", "verdict"])
    print()
    print("NVreg_RestrictProfilingToAdminUsers=0 on multi-tenant nodes reopens CVE-2018-6260.")
    print("Strip /start_profile at the proxy: it is a one-request latency and disk DoS.")


def sre(impl):
    """SRE check: TPOT and MFU regression against a baseline."""
    labkit.heading("SRE: regression check (simulated)")
    rows = []
    for label, tpot, mfu in (("baseline", 20.0, 0.46), ("router change", 23.6, 0.37), ("minor drift", 20.4, 0.455)):
        tpot_reg = impl.regression(20.0, tpot, 0.04)
        mfu_reg = impl.regression(mfu, 0.46, 0.04)
        rows.append([label, tpot, labkit.pct((tpot - 20.0) / 20.0, 1), mfu, "BLOCK" if (tpot_reg or mfu_reg) else "pass"])
    labkit.table(rows, ["build", "TPOT ms", "TPOT change", "MFU", "gate"])
    print("The lesson's incident: p99 TPOT up 18% and MFU from 46% to 37%, while GPU_UTIL stayed 100%.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
