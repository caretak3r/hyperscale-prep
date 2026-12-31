"""Reference solution for the Lesson 23 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def gpu_health(sample):
    reasons, critical = [], False
    if sample.get("remap_failure"):
        reasons.append("remap failure")
        critical = True
    if sample.get("uncorrectable_remapped_rows", 0) > 0:
        reasons.append("uncorrectable remapped rows")
        critical = True
    if sample.get("ecc_uncorrected", 0) > 0:
        reasons.append("uncorrected ECC")
        critical = True
    xid = sample.get("xid_count_1h", 0)
    if xid >= 3:
        reasons.append("repeated XID")
        critical = True
    elif xid > 0:
        reasons.append("XID")
    if sample.get("temperature_c", 0) >= 85:
        reasons.append("high temperature")
    if sample.get("throttled"):
        reasons.append("throttled")
    if critical:
        state = "critical"
    elif reasons:
        state = "warning"
    else:
        state = "healthy"
    return {"state": state, "reasons": sorted(reasons)}


def remediation(health, xid_after_reboot=0):
    if xid_after_reboot >= 1 and health["state"] != "healthy":
        return "drain_and_rma"
    return {"healthy": "none", "warning": "monitor", "critical": "drain_and_rma"}[health["state"]]


def roofline(flops_per_s, bytes_per_s, peak_flops, peak_bandwidth):
    intensity = flops_per_s / bytes_per_s if bytes_per_s else float("inf")
    ridge = peak_flops / peak_bandwidth
    return {
        "intensity": intensity,
        "ridge": ridge,
        "bound": "compute" if intensity >= ridge else "memory",
        "attainable": min(peak_flops, intensity * peak_bandwidth),
    }
