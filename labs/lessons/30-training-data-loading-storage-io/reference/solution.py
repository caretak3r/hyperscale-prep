"""Reference solution for the Lesson 30 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def loader_throughput(tier_gbps, workers, per_worker_limit_gbps, decode_limit_gbps):
    return min(tier_gbps, workers * per_worker_limit_gbps, decode_limit_gbps)


def stall_fraction(batch_gb, throughput_gbps, compute_seconds):
    load = batch_gb / throughput_gbps
    wait = max(0.0, load - compute_seconds)
    return {"load_seconds": load, "wait_seconds": wait, "stall_fraction": wait / (wait + compute_seconds),
            "gpu_utilization": compute_seconds / (wait + compute_seconds)}


from collections import OrderedDict


def cache_hit_rate(accesses, cache_samples):
    cache = OrderedDict()
    hits = 0
    for a in accesses:
        if a in cache:
            hits += 1
            cache.move_to_end(a)
        else:
            cache[a] = True
            if len(cache) > cache_samples:
                cache.popitem(last=False)
    return hits / len(accesses) if accesses else 0.0
