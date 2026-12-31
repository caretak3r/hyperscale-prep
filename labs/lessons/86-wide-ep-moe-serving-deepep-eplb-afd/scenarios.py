"""Scenarios for the Lesson 86 lab: expert skew, EPLB placement and all-to-all overhead.

CPU simulation of MoE routing. Tokens per expert follow a skewed distribution
like real coding and reasoning traffic. It does not run DeepEP, RDMA, IBGDA or
any GPU; per-hop latencies are the lesson's figures or assumptions.
"""
import random

import labkit

EXPERTS = 256
RANKS = 32


def routing(skew=1.1, seed=86, tokens=200_000):
    rng = random.Random(seed)
    weights = [1.0 / (i + 1) ** skew for i in range(EXPERTS)]
    rng.shuffle(weights)
    total = sum(weights)
    return {e: tokens * w / total for e, w in enumerate(weights)}


def base_placement():
    return {e: [e % RANKS] for e in range(EXPERTS)}


def baseline(impl):
    """Uniform vs skewed routing without load balancing."""
    labkit.heading("Baseline: rank load imbalance without EPLB (simulated routing)")
    rows = []
    for label, skew in (("uniform-ish routing", 0.0), ("moderate skew", 0.6), ("coding/reasoning skew", 1.1)):
        loads = impl.rank_loads(routing(skew), base_placement())
        hot = max(routing(skew).values()) / (sum(routing(skew).values()) / EXPERTS)
        rows.append([label, round(hot, 1), round(impl.imbalance(loads), 2)])
    labkit.table(rows, ["traffic", "hottest expert / average", "max rank load / mean"])
    print()
    print("Uniform routing only exists in benchmarks. The lesson: real traffic routes 8x-25x more")
    print("tokens to a handful of hot experts.")


def drill(impl):
    """Break it: EPLB redundant slots, silent IBGDA fallback, and low-concurrency overlap."""
    r = routing()
    labkit.heading("Drill A: EPLB with extra physical slots")
    rows = []
    for extra in (0, 16, 32, 64):
        p = base_placement() if extra == 0 else impl.eplb_place(r, EXPERTS, RANKS, extra)
        loads = impl.rank_loads(r, p)
        rows.append([EXPERTS + extra, round(impl.imbalance(loads), 2), round(max(loads.values()))])
    labkit.table(rows, ["physical slots", "max rank load / mean", "hottest rank tokens"])
    print("The lesson maps 256 logical experts onto 288-320 physical slots.")

    labkit.heading("Drill B: all-to-all overhead per token, 61 layers = 122 hops")
    rows = []
    for label, us in (("IBGDA, GPU rings NIC doorbells", 100), ("IBGDA low end", 150),
                      ("CPU proxy fallback, low", 600), ("CPU proxy fallback, high", 1500)):
        rows.append([label, us, round(impl.alltoall_overhead_ms(61, us), 1)])
    labkit.table(rows, ["path", "per-hop us", "per-token overhead ms"])
    print("A silent fallback adds about 40-90 ms per token without a single pod error.")

    labkit.heading("Drill C: dual-batch overlap by concurrency (illustrative model)")
    rows = []
    for batch in (8, 16, 32, 64, 128):
        compute = 20.0 * (1 + batch / 256.0)
        comm = 12.0
        plain = compute + comm
        if batch >= 32:
            dbo = max(compute, comm) * 1.05 + 1.0
        else:
            dbo = compute * 1.3 + comm * 0.5 + 2.0
        rows.append([batch, round(plain, 1), round(dbo, 1), "helps" if dbo < plain else "hurts"])
    labkit.table(rows, ["decode batch", "no overlap ms", "DBO ms", "effect"])
    print("DBO hides RDMA behind compute at batch >= 32, but starves Tensor Cores at batch < 16.")


def security(impl):
    """Hardening: gang tenancy and signed placement maps."""
    import hashlib
    import json
    labkit.heading("Security: EP gang tenancy")
    gangs = [{"gang": "ep32-a", "tenants": ["tenant-a"]}, {"gang": "ep32-b", "tenants": ["tenant-a", "tenant-b"]},
             {"gang": "ep32-c", "tenants": ["internal"]}]
    rows = [[g["gang"], ",".join(g["tenants"]), "ok" if len(g["tenants"]) == 1 else "REJECT: shared across tenants"] for g in gangs]
    labkit.table(rows, ["gang", "tenants", "verdict"])
    print("All-to-all transfers raw token hidden states across every GPU in the gang.")

    labkit.heading("Signed router weights and eplb-map.json")
    approved = {"experts": 256, "slots": 288, "map_version": 7}
    digest = hashlib.sha256(json.dumps(approved, sort_keys=True).encode()).hexdigest()
    changed = dict(approved, map_version=8)
    for label, m in (("approved map", approved), ("modified map", changed)):
        h = hashlib.sha256(json.dumps(m, sort_keys=True).encode()).hexdigest()
        print(f"{label}: {h[:16]} -> {'load' if h == digest else 'REJECT'}")


def sre(impl):
    """SRE check: TPOT with skew, and gang availability."""
    labkit.heading("SRE: decode TPOT under skew (simulated)")
    r = routing()
    rows = []
    for label, extra in (("no EPLB", 0), ("EPLB +32 slots", 32), ("EPLB +64 slots", 64)):
        p = base_placement() if extra == 0 else impl.eplb_place(r, EXPERTS, RANKS, extra)
        imb = impl.imbalance(impl.rank_loads(r, p))
        tpot = 28.0 * (0.6 + 0.4 * imb)
        rows.append([label, round(imb, 2), round(tpot, 1)])
    labkit.table(rows, ["placement", "imbalance", "TPOT ms (illustrative)"])
    labkit.heading("Gang blast radius")
    per_gpu = 0.0005
    rows = []
    for label, size in (("TP=8", 8), ("EP32", 32), ("EP64", 64)):
        rows.append([label, size, labkit.pct(1 - (1 - per_gpu) ** size, 3)])
    labkit.table(rows, ["group", "GPUs", "chance any GPU fails per interval (0.05%/GPU assumed)"])
    print("Size to N+1 EP32 gangs and recreate the group on pod restart.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
