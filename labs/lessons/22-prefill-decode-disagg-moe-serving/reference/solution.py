"""Reference solution for the Lesson 22 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


import math


def size_pools(rps, prefill_tokens, output_tokens, prefill_tps_per_gpu, decode_tps_per_gpu, headroom=0.3):
    p = math.ceil(rps * prefill_tokens * (1 + headroom) / prefill_tps_per_gpu)
    d = math.ceil(rps * output_tokens * (1 + headroom) / decode_tps_per_gpu)
    return {"prefill_gpus": max(1, p), "decode_gpus": max(1, d)}


def kv_transfer_ms(prompt_tokens, kv_bytes_per_token, bandwidth_gbps, overhead_ms=2.0):
    bits = prompt_tokens * kv_bytes_per_token * 8
    return overhead_ms + bits / (bandwidth_gbps * 1e9) * 1000


def expert_balance(tokens_per_expert):
    n = len(tokens_per_expert)
    mean = sum(tokens_per_expert) / n if n else 0
    mx = max(tokens_per_expert) if tokens_per_expert else 0
    hot = [i for i, c in enumerate(tokens_per_expert) if mean and c > 1.5 * mean]
    return {"max": mx, "mean": mean, "imbalance": mx / mean if mean else 0.0, "hot_experts": hot}
