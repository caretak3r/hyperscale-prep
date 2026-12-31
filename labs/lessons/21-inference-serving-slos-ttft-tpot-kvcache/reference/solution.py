"""Reference solution for the Lesson 21 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


import labkit


def request_metrics(requests, ttft_slo_ms=1000, tpot_slo_ms=50):
    ttfts, tpots, good = [], [], 0
    for r in requests:
        ttft = r["first_token"] - r["arrival"]
        n = r["output_tokens"]
        tpot = (r["finish"] - r["first_token"]) / (n - 1) if n > 1 else 0.0
        ttfts.append(ttft)
        tpots.append(tpot)
        if ttft <= ttft_slo_ms and tpot <= tpot_slo_ms:
            good += 1
    return {
        "ttft_p50": labkit.percentile(ttfts, 50) if ttfts else None,
        "ttft_p99": labkit.percentile(ttfts, 99) if ttfts else None,
        "tpot_p99": labkit.percentile(tpots, 99) if tpots else None,
        "goodput": good / len(requests) if requests else 0.0,
    }


def kv_admit(waiting, running, kv_capacity, max_seqs):
    used = sum(r["tokens"] for r in running)
    seqs = len(running)
    admitted, left = [], []
    stopped = False
    for w in waiting:
        if not stopped and seqs < max_seqs and used + w["tokens"] <= kv_capacity:
            admitted.append(w["id"])
            used += w["tokens"]
            seqs += 1
        else:
            stopped = True
            left.append(w["id"])
    return {"admitted": admitted, "waiting": left, "kv_used": used}


def decode_step_ms(batch_size, base_ms=8.0, per_seq_ms=0.6):
    return base_ms + per_seq_ms * batch_size
