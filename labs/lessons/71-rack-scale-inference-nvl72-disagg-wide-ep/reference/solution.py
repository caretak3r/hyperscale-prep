"""Reference solution for the Lesson 71 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def size_pools(request_rate, input_tokens, output_tokens, prefill_tps, decode_tps, gpus_per_worker=4):
    import math
    pw = math.ceil(request_rate * input_tokens / prefill_tps)
    dw = math.ceil(request_rate * output_tokens / decode_tps)
    return {"prefill_workers": pw, "decode_workers": dw, "prefill_gpus": pw * gpus_per_worker,
            "decode_gpus": dw * gpus_per_worker, "total_gpus": (pw + dw) * gpus_per_worker}


BANDWIDTH = {"nvlink": 600.0, "rdma": 50.0, "ethernet": 12.5}


def kv_transfer_ms(tokens, kv_bytes_per_token, fabric, bandwidth_gbps=None, overhead_ms=0.5):
    b = tokens * kv_bytes_per_token
    bw = bandwidth_gbps if bandwidth_gbps else BANDWIDTH[fabric]
    return {"kv_mb": b / 1e6, "transfer_ms": overhead_ms + b / (bw * 1e9) * 1000, "fabric": fabric}


def replace_replicas(replicas, failed, spares, ttft_slo_replicas):
    replaced = min(failed, spares)
    after = replicas - failed + replaced
    return {"replaced": replaced, "serving_after": after, "capacity_fraction": after / replicas if replicas else 0.0,
            "meets_slo_capacity": after >= ttft_slo_replicas, "spares_left": spares - replaced}
