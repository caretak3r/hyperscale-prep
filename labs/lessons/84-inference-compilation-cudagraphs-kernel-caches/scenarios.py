"""Scenarios for the Lesson 84 lab: CUDA Graph buckets, launch overhead and compile caches.

Arithmetic and CPU simulation. Kernel counts, GPU step time and launch overheads
are assumptions within the lesson's ranges (hundreds of kernels, 10-40 us each,
5-15 ms eager overhead). No GPU, torch.compile or CUDA Graph runs here.
"""
import random

import labkit

POW2 = [1, 2, 4, 8, 16, 32, 64, 128, 256]
SHAPED = [1, 2, 4, 8, 12, 16, 24, 32, 40, 48, 64, 96, 128, 256]
FINE = sorted(set(list(range(1, 33)) + list(range(36, 129, 4)) + [160, 192, 256]))


def traffic(n=5000, seed=84):
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        if rng.random() < 0.6:
            out.append(rng.randint(1, 16))
        else:
            out.append(rng.randint(17, 128))
    return out


def baseline(impl):
    """Eager vs CUDA Graph decode step time."""
    labkit.heading("Baseline: decode step time, eager vs CUDA Graph (arithmetic)")
    rows = []
    for kernels in (200, 400, 800):
        e = impl.decode_step_ms(12, kernels, 10, "eager")
        g = impl.decode_step_ms(12, kernels, 10, "graph")
        rows.append([kernels, round(e, 2), round(g, 2), round(e / g, 2)])
    labkit.table(rows, ["kernels per step", "eager ms", "graph ms", "eager/graph"])
    print()
    print("The lesson: eager dispatch adds 5-15 ms per token, turning a 12 ms step into 25+ ms.")


def drill(impl):
    """Break it: padding waste by bucket layout, and enforce-eager as a startup fix."""
    batches = traffic()
    labkit.heading("Drill A: padding waste and capture cost by bucket layout")
    rows = []
    for label, buckets in (("power-of-2", POW2), ("14 traffic-shaped", SHAPED), (f"{len(FINE)} fine-grained", FINE)):
        waste = [impl.padding_waste(b, buckets) for b in batches]
        rows.append([label, len(buckets), labkit.pct(sum(waste) / len(waste), 1), labkit.pct(max(waste), 1),
                     round(len(buckets) * 1.0, 0)])
    labkit.table(rows, ["buckets", "count", "mean padding waste", "max padding waste", "capture s (1 s/bucket assumed)"])
    print("Batch 35 with power-of-2 buckets pads to 64:")
    print(f"  waste = {labkit.pct(impl.padding_waste(35, POW2), 1)} (lesson: 45% of GEMM FLOPs on dummy tokens)")

    labkit.heading("Drill B: someone passes --enforce-eager to fix slow startup")
    g = impl.decode_step_ms(12, 400, 10, "graph")
    e = impl.decode_step_ms(12, 400, 10, "eager")
    labkit.table([["CUDA Graphs", round(g, 2), "slow first start unless caches are warm"],
                  ["--enforce-eager", round(e, 2), "fast start, permanent decode regression"]],
                 ["mode", "decode step ms", "startup"])
    print(f"Decode step ratio eager/graph: {e / g:.2f}x. Pre-bake signed AOT kernel bundles in CI instead.")


def security(impl):
    """Hardening: compile-cache mounts."""
    mounts_before = [
        {"path": "/root/.cache/vllm", "shared": False, "read_only": False},
        {"path": "/shared/inductor", "shared": True, "read_only": False},
        {"path": "/shared/triton", "shared": True, "read_only": False},
        {"path": "/root/.cache/flashinfer", "shared": True, "read_only": True},
    ]
    mounts_after = [dict(m, read_only=True) if m["shared"] else m for m in mounts_before]
    labkit.heading("Security: compile-cache mounts before hardening")
    labkit.table([[m["path"], m["shared"], m["read_only"]] for m in mounts_before], ["path", "shared", "read_only"])
    print("violations:", impl.cache_violations(mounts_before) or "none")
    labkit.heading("After hardening: shared caches mounted read-only")
    print("violations:", impl.cache_violations(mounts_after) or "none")
    print()
    print("TorchInductor, Triton and FlashInfer dlopen compiled artifacts from these directories.")
    print("Pin all five cache layers, set FLASHINFER_DISABLE_JIT=1, and mount caches read-only.")


def sre(impl):
    """SRE check: cold-start latency, cache hit rate and eager fallback."""
    labkit.heading("SRE: compilation SLIs across a rollout (simulated)")
    rows = [
        ["before patch bump", 50, 0.99, 0.00, 24.1],
        ["after patch bump, cold caches", 560, 0.02, 0.00, 24.3],
        ["after patch bump, pre-baked", 58, 0.98, 0.00, 24.0],
        ["enforce-eager workaround", 35, 0.00, 1.00, 41.5],
    ]
    labkit.table(rows, ["state", "pod-to-Ready s", "AOT cache hit", "eager fallback", "decode ITL p99 ms"])
    print()
    print("Alert on cold-start latency, AOT cache hit rate, graph replay vs eager fallback, and ITL delta.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
