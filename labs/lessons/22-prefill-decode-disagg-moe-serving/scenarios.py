"""Scenarios for the Lesson 22 lab: disaggregated serving pools, KV transfer and MoE balance."""
import random

import labkit


def baseline(impl):
    """Size pools for a target load."""
    labkit.heading("Baseline: pool sizing for 20 requests/s, 1000 prompt tokens, 200 output tokens")
    r = impl.size_pools(20, 1000, 200, 20000, 3000)
    print("prefill GPUs: %d; decode GPUs: %d (30%% headroom)" % (r["prefill_gpus"], r["decode_gpus"]))
    labkit.heading("KV transfer over RDMA at 400 Gbps")
    rows = [[p, impl.kv_transfer_ms(p, 131072, 400)] for p in (512, 2048, 8192, 32768)]
    labkit.table(rows, ["prompt tokens", "transfer ms"])
    labkit.heading("Expert load, balanced routing")
    rng = random.Random(22)
    counts = [rng.randint(900, 1100) for _ in range(8)]
    b = impl.expert_balance(counts)
    labkit.table([[i, c] for i, c in enumerate(counts)], ["expert", "tokens"])
    print("imbalance (max/mean): %.2f; hot experts: %s" % (b["imbalance"], b["hot_experts"] or "none"))


def drill(impl):
    """Break it: prefill under-provisioned, transfer fallback, and a hot expert."""
    labkit.heading("Drill A: traffic doubles, pools unchanged")
    base = impl.size_pools(20, 1000, 200, 20000, 3000)
    need = impl.size_pools(40, 1000, 200, 20000, 3000)
    labkit.table([["20 req/s", base["prefill_gpus"], base["decode_gpus"]], ["40 req/s", need["prefill_gpus"], need["decode_gpus"]]],
                 ["load", "prefill GPUs needed", "decode GPUs needed"])
    print("Scale each pool on its own signal: prefill on queue and TTFT, decode on TPOT and KV usage.")

    labkit.heading("Drill B: KV transfer falls back from RDMA (400 Gbps) to TCP (25 Gbps)")
    rows = []
    for p in (2048, 8192, 32768):
        rdma = impl.kv_transfer_ms(p, 131072, 400)
        tcp = impl.kv_transfer_ms(p, 131072, 25)
        rows.append([p, rdma, tcp, tcp / rdma])
    labkit.table(rows, ["prompt tokens", "RDMA ms", "TCP ms", "slowdown"])
    print("Transfer time is on the TTFT path, so a fallback shows up as TTFT regression after disaggregation.")

    labkit.heading("Drill C: routing skew creates a hot expert")
    counts = [4200, 800, 700, 900, 850, 750, 900, 900]
    b = impl.expert_balance(counts)
    labkit.table([[i, c] for i, c in enumerate(counts)], ["expert", "tokens"])
    print("imbalance (max/mean): %.2f; hot experts: %s" % (b["imbalance"], b["hot_experts"]))
    print("The hottest expert sets the step time for the whole MoE layer.")


def security(impl):
    """Hardening: per-role identities and network isolation between pools."""
    labkit.heading("Security: disaggregated serving")
    rows = [("prefill service account", "read-only GetObject on weights", "ok"),
            ("decode service account", "read-only GetObject on weights", "ok"),
            ("decode service account", "shared inference SA with PutObject", "REVIEW"),
            ("prefill to decode", "dedicated RDMA network, default-deny elsewhere", "ok"),
            ("prefill to training namespace", "open east-west", "REVIEW")]
    labkit.table(rows, ["component", "configuration", "verdict"])
    print("\nSign and pin images for both roles, and rate-limit at the gateway before requests reach either pool.")


def sre(impl):
    """SRE check: prefill TTFT, decode TPOT, KV transfer and expert balance."""
    rng = random.Random(5)
    labkit.heading("SRE: SLIs from the lesson (simulated)")
    rows = []
    for label, link in (("RDMA", 400), ("TCP fallback", 25)):
        ttft = [120 + impl.kv_transfer_ms(rng.randint(1000, 8000), 131072, link) + rng.random() * 40 for _ in range(500)]
        rows.append([label, labkit.percentile(ttft, 50), labkit.percentile(ttft, 99)])
    labkit.table(rows, ["KV transfer path", "TTFT p50 ms", "TTFT p99 ms"])
    itl = [18 + rng.random() * 6 for _ in range(500)]
    print("decode ITL p99: %.1f ms" % labkit.percentile(itl, 99))
    print("Example SLOs: TTFT p99 <= 1 s including transfer; ITL p99 <= 50 ms; failed KV transfers near zero.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
