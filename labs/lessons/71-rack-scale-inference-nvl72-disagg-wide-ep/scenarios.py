"""Scenarios for the Lesson 71 lab: disaggregated pools, KV transfer and replica replacement."""
import labkit

KV_PER_TOKEN = 327680  # bytes, example for a large model with grouped-query attention


def baseline(impl):
    """Pool sizing."""
    labkit.heading("Baseline: 20 requests/s, 4,000 input and 500 output tokens")
    r = impl.size_pools(20, 4000, 500, 40000, 3000)
    labkit.table([["prefill", r["prefill_workers"], r["prefill_gpus"]], ["decode", r["decode_workers"], r["decode_gpus"]],
                  ["total", r["prefill_workers"] + r["decode_workers"], r["total_gpus"]]], ["pool", "workers", "GPUs"])
    t = impl.kv_transfer_ms(4000, KV_PER_TOKEN, "nvlink")
    print("KV transfer for 4,000 tokens over NVLink: %.0f MB in %.2f ms" % (t["kv_mb"], t["transfer_ms"]))


def drill(impl):
    """Break it: long prompts, slower fabrics, failed replicas."""
    labkit.heading("Drill A: input length changes pool balance")
    rows = []
    for inp in (1000, 4000, 16000, 64000):
        r = impl.size_pools(20, inp, 500, 40000, 3000)
        rows.append([inp, r["prefill_workers"], r["decode_workers"], r["total_gpus"]])
    labkit.table(rows, ["input tokens", "prefill workers", "decode workers", "total GPUs"])

    labkit.heading("Drill B: KV transfer by fabric")
    rows = []
    for tokens in (1000, 4000, 16000, 64000):
        row = [tokens, "%.0f" % impl.kv_transfer_ms(tokens, KV_PER_TOKEN, "nvlink")["kv_mb"]]
        for fabric in ("nvlink", "rdma", "ethernet"):
            row.append("%.1f" % impl.kv_transfer_ms(tokens, KV_PER_TOKEN, fabric)["transfer_ms"])
        rows.append(row)
    labkit.table(rows, ["prompt tokens", "KV MB", "NVLink ms", "RDMA ms", "Ethernet ms"])
    print("Assumed effective bandwidths: NVLink 600 GB/s, RDMA 50 GB/s, Ethernet 12.5 GB/s, plus 0.5 ms overhead.")

    labkit.heading("Drill C: replica failures and spare partitions, 8 replicas, need 7 to hold the TTFT SLO")
    rows = []
    for failed, spares in [(1, 1), (2, 1), (2, 2), (3, 0)]:
        r = impl.replace_replicas(8, failed, spares, 7)
        rows.append([failed, spares, r["replaced"], r["serving_after"], labkit.pct(r["capacity_fraction"]), "yes" if r["meets_slo_capacity"] else "no"])
    labkit.table(rows, ["failed", "spares", "replaced", "serving after", "capacity", "meets SLO capacity"])


def security(impl):
    """Hardening: KV transfer and replica groups."""
    labkit.heading("Security: rack-scale inference")
    rows = [("KV transfer", "within one tenant's NVLink domain or encrypted RDMA", "ok"),
            ("KV transfer", "plaintext across shared fabric", "REVIEW"),
            ("replica groups", "one tenant per replica group", "ok"),
            ("weights", "loaded from signed, digest-pinned artifacts", "ok"),
            ("router", "authenticated, per-tenant quotas", "ok")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: transfer and replica SLIs."""
    labkit.heading("SRE: SLIs from the lesson")
    lat = [2.1, 2.3, 2.4, 2.6, 2.8, 3.0, 3.5, 4.2, 6.0]
    print("KV transfer p50 %.1f ms, p99 %.1f ms (NVLink)" % (labkit.percentile(lat, 50), labkit.percentile(lat, 99)))
    print("failed transfers 3 of 200,000; expired KV requests 12")
    print("replica availability: 8 of 8 ready replica groups")
    print("spare whole partitions: 1 per cell")
    print("Example SLOs: TTFT within target including transfer; at least 1 spare partition per cell.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
