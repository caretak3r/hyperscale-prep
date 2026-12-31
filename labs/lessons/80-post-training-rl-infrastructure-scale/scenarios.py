"""Scenarios for the Lesson 80 lab: RL rollout stragglers, weight sync and verifier sandboxes.

Rollout durations are synthetic draws from a log-normal distribution, the shape
the lesson uses for chain-of-thought trajectories. This is a simulation: no
model, trainer or GPU runs here.
"""
import math
import random

import labkit


def rollouts(n=4096, seed=80, sigma=0.7, stuck_fraction=0.002):
    rng = random.Random(seed)
    ds = []
    for _ in range(n):
        d = rng.lognormvariate(math.log(40), sigma)
        if rng.random() < stuck_fraction:
            d = rng.uniform(600, 900)  # a 16K-token straggler, ~50 tok/s (assumed)
        ds.append(min(d, 900.0))
    return ds


def baseline(impl):
    """Synchronous GRPO step: durations, straggler ratio and goodput."""
    ds = rollouts()
    labkit.heading("Baseline: one synchronous step of 4,096 rollouts (simulated)")
    p50 = labkit.percentile(ds, 50)
    p95 = labkit.percentile(ds, 95)
    p99 = labkit.percentile(ds, 99)
    rows = [[len(ds), round(p50, 1), round(p95, 1), round(p99, 1), round(max(ds), 1),
             round(p99 / p50, 2), labkit.pct(impl.sync_goodput(ds), 1)]]
    labkit.table(rows, ["rollouts", "p50 s", "p95 s", "p99 s", "max s", "p99/p50", "sync goodput"])
    print()
    print("The step waits for the longest rollout. The lesson's example: 310.1 s step vs 69.1 s ideal, 22.3% goodput.")
    print("A p99/p50 ratio above 3x signals a synchronous straggler bubble.")


def drill(impl):
    """Break it: stragglers, partial-rollout preemption, staleness and a stuck weight sync."""
    ds = rollouts()
    labkit.heading("Drill A: partial-rollout preemption at different percentiles")
    rows = [["none (synchronous)", round(max(ds), 1), labkit.pct(impl.sync_goodput(ds), 1)]]
    for p in (99, 95, 90, 80):
        cut = labkit.percentile(ds, p)
        rows.append([f"cut at p{p}", round(cut, 1), labkit.pct(impl.partial_rollout_goodput(ds, p), 1)])
    labkit.table(rows, ["policy", "step length s", "goodput"])
    print("Cutting earlier raises goodput, but more rollouts are paused and resumed later.")

    labkit.heading("Drill B: policy staleness of consumed trajectories")
    rng = random.Random(3)
    rows = []
    lags = [max(0, int(rng.expovariate(1 / 1.2))) for _ in range(2000)]
    for cap in (1, 2, 4):
        stale = sum(1 for lag in lags if not impl.staleness_ok(0, lag, cap))
        rows.append([cap, stale, labkit.pct(stale / len(lags), 1)])
    labkit.table(rows, ["max staleness (steps)", "too stale", "share"])
    print("Async rollouts trade the straggler wall for staleness; the lesson keeps it at 1-2 steps.")

    labkit.heading("Drill C: weight sync over RDMA vs reloading from object storage")
    rows = []
    for name, size in (("70B FP8", 70), ("671B MoE FP8", 671)):
        rows.append([name, size, round(impl.weight_sync_seconds(size, 300), 2), round(impl.weight_sync_seconds(size, 4), 1)])
    labkit.table(rows, ["model", "GB", "RDMA s (300 GB/s assumed)", "S3 s (4 GB/s)"])
    print("Bandwidths are assumptions chosen to match the lesson's order of magnitude; measure your own fabric.")


def security(impl):
    """Hardening: check verifier sandbox pod specs."""
    good = {"runtime_class": "gvisor", "egress": [], "read_only_root": True, "automount_sa_token": False,
            "node_pool": "cpu-sandbox", "bucket_iam": "none", "tests_mount_read_only": True, "env": ["TASK_ID"]}
    pods = {
        "hardened": good,
        "default-runtime": dict(good, runtime_class="runc"),
        "open-egress": dict(good, egress=["0.0.0.0/0"]),
        "gpu-node": dict(good, node_pool="gpu"),
        "writable-tests": dict(good, tests_mount_read_only=False),
        "leaky-env": dict(good, env=["TASK_ID", "REWARD_API_TOKEN", "EXPECTED_ANSWER"]),
        "bucket-reader": dict(good, bucket_iam="read"),
        "sa-token": dict(good, automount_sa_token=True),
    }
    labkit.heading("Security: verifier sandbox checks")
    rows = [[name, ", ".join(impl.sandbox_violations(p)) or "-", "admit" if not impl.sandbox_violations(p) else "reject"]
            for name, p in pods.items()]
    labkit.table(rows, ["pod", "violations", "admission"])
    print()
    print("Generated code is hostile multi-tenant code execution. Grade outputs in a separate trusted")
    print("grader outside the sandbox, and sign reward responses.")


def sre(impl):
    """SRE check: straggler ratio, goodput and verifier timeouts across steps."""
    labkit.heading("SRE: per-step SLIs (simulated)")
    rows = []
    for step, stuck in enumerate((0.0, 0.002, 0.01, 0.03)):
        ds = rollouts(seed=100 + step, stuck_fraction=stuck)
        p50 = labkit.percentile(ds, 50)
        p99 = labkit.percentile(ds, 99)
        rows.append([step, stuck, round(p99 / p50, 2), labkit.pct(impl.sync_goodput(ds), 1),
                     labkit.pct(impl.partial_rollout_goodput(ds, 95), 1), "page" if p99 / p50 > 3 else "ok"])
    labkit.table(rows, ["step", "stuck fraction", "p99/p50", "sync goodput", "p95-cut goodput", "straggler alert"])
    print()
    print("Platform SLOs cover step completion, weight-sync latency, rollout goodput, staleness and")
    print("verifier availability, never reward curves.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
