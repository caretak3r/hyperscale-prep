"""Reference solution for the Lesson 84 lab.

Run it with REFERENCE=1, for example make test-reference or make drill REFERENCE=1.
"""


def pad_to_bucket(batch, buckets):
    for b in sorted(buckets):
        if b >= batch:
            return b
    raise ValueError(f"no bucket fits batch {batch}")


def padding_waste(batch, buckets):
    padded = pad_to_bucket(batch, buckets)
    return (padded - batch) / padded


def decode_step_ms(gpu_ms, kernels, launch_overhead_us, mode):
    if mode == "eager":
        return gpu_ms + kernels * launch_overhead_us / 1000.0
    if mode == "graph":
        return gpu_ms + 0.03
    raise ValueError(f"unknown mode {mode}")


def cache_violations(mounts):
    return sorted(m["path"] for m in mounts if m.get("shared") and not m.get("read_only"))
