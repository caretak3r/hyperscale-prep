"""Reference solution for the Lesson 39 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def acceptance(result):
    reject, incomplete = [], []
    if not result.get("diagnostics_passed", False):
        reject.append("diagnostics failed")
    if result.get("memory_errors", 0) > 0:
        reject.append("memory errors")
    if not result.get("pcie_link_ok", True):
        reject.append("PCIe link")
    ratio = result.get("nccl_busbw_ratio")
    if ratio is None:
        incomplete.append("fabric test missing")
    elif ratio < 0.9:
        reject.append("fabric bandwidth low")
    if result.get("burn_in_hours", 0) < 24:
        incomplete.append("burn-in too short")
    if result.get("xid_during_burn_in", 0) > 0:
        reject.append("XID during burn-in")
    if reject:
        return {"verdict": "reject", "reasons": sorted(reject + incomplete)}
    if incomplete:
        return {"verdict": "incomplete", "reasons": sorted(incomplete)}
    return {"verdict": "accept", "reasons": []}


KEYS = ("driver", "fabric_manager", "firmware", "kernel")


def tuple_compatible(node, matrix):
    return any(all(node.get(k) == m.get(k) for k in KEYS) for m in matrix)


def rollout_waves(nodes, wave_size, unhealthy_by_wave, max_unhealthy_fraction=0.05):
    out = []
    paused = False
    for i in range(0, len(nodes), wave_size):
        idx = i // wave_size
        wave = nodes[i:i + wave_size]
        if paused:
            out.append({"wave": idx, "nodes": wave, "unhealthy": 0, "status": "not_started"})
            continue
        bad = unhealthy_by_wave.get(idx, 0)
        status = "done"
        if bad / len(wave) > max_unhealthy_fraction:
            status = "paused"
            paused = True
        out.append({"wave": idx, "nodes": wave, "unhealthy": bad, "status": status})
    return out
