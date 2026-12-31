"""Reference solution for the Lesson 27 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def hydrate_time(nodes, size_gb, origin_gbps, node_gbps, mode, fanout=4):
    if mode == "direct":
        rate = min(node_gbps, origin_gbps / nodes)
        return size_gb * 8 / rate
    if mode == "p2p":
        have = 1
        t = size_gb * 8 / min(node_gbps, origin_gbps)
        while have < nodes:
            have *= (1 + fanout)
            t += size_gb * 8 / node_gbps
        return t
    raise ValueError(mode)


def disk_plan(disk_gb, artifacts, keep_old=1):
    kept = list(artifacts[-(keep_old + 1):])
    size = lambda a: a["compressed_gb"] + a["unpacked_gb"]
    used = sum(size(a) for a in kept)
    limit = 0.85 * disk_gb
    evict = []
    while used > limit and len(kept) > 1:
        old = kept.pop(0)
        evict.append(old["name"])
        used -= size(old)
    return {"used_gb": used, "free_gb": disk_gb - used, "disk_pressure": used > limit, "evict": evict}


def restorable(checkpoints):
    ok = [c["step"] for c in checkpoints if c.get("committed") and c["shards_written"] == c["shards_expected"]]
    return max(ok) if ok else None
