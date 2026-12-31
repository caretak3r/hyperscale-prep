"""Reference solution for the Lesson 46 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def ipam_headroom(nodes, warn_fraction=0.15):
    out = {}
    for n in nodes:
        free = n["block_size"] - n["used"]
        usable = free
        frac = usable / n["block_size"]
        status = "exhausted" if usable <= 0 else ("low" if frac < warn_fraction else "ok")
        out[n["node"]] = {"free": free, "leaked": n.get("leaked", 0), "usable_free": usable + n.get("leaked", 0),
                          "free_fraction": frac, "status": status}
    for n in nodes:
        o = out[n["node"]]
        if o["usable_free"] <= 0:
            o["status"] = "exhausted"
        elif o["usable_free"] / n["block_size"] < warn_fraction:
            o["status"] = "low"
        else:
            o["status"] = "ok"
    return out


def rdma_path(pod, node):
    if not pod.get("requests_rdma"):
        return {"transport": "socket", "reasons": []}
    reasons = []
    if node.get("rdma_devices", 0) == 0:
        reasons.append("no RDMA device")
    if pod.get("needs_ipc_lock") and not node.get("ipc_lock_allowed"):
        reasons.append("IPC_LOCK missing")
    if reasons:
        return {"transport": "socket", "reasons": sorted(reasons)}
    if node.get("mtu", 9000) < 9000:
        reasons.append("MTU below 9000")
    if not node.get("same_numa", True):
        reasons.append("cross-NUMA NIC")
    return {"transport": "rdma", "reasons": sorted(reasons)}


def find_leaks(allocations, live_pods):
    live = set(live_pods)
    return sorted(a["ip"] for a in allocations if a["pod"] not in live)
