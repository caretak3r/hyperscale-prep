"""Scenarios for the Lesson 23 lab: GPU health, remediation and roofline."""
import labkit

PEAK_FLOPS = 35.6e12   # RTX 3090 FP32 peak, approximate
PEAK_BW = 936e9        # RTX 3090 memory bandwidth, approximate


def s(gpu, **kw):
    d = {"gpu": gpu, "temperature_c": 62, "xid_count_1h": 0, "uncorrectable_remapped_rows": 0, "remap_failure": False, "throttled": False, "ecc_uncorrected": 0}
    d.update(kw)
    return d


SAMPLES = [s("gpu-0"), s("gpu-1", temperature_c=87), s("gpu-2", throttled=True), s("gpu-3", xid_count_1h=1),
           s("gpu-4", xid_count_1h=5), s("gpu-5", uncorrectable_remapped_rows=3), s("gpu-6", remap_failure=True)]


def show(impl, samples, title):
    labkit.heading(title)
    rows = []
    for x in samples:
        h = impl.gpu_health(x)
        rows.append([x["gpu"], x["temperature_c"], x["xid_count_1h"], h["state"], "; ".join(h["reasons"]) or "-", impl.remediation(h)])
    labkit.table(rows, ["gpu", "temp C", "XID 1h", "state", "reasons", "remediation"])


def baseline(impl):
    """Healthy fleet with a few warnings."""
    show(impl, SAMPLES[:3], "Baseline: healthy GPUs and mild warnings")
    labkit.heading("Roofline on an RTX 3090 (approximate peaks)")
    rows = []
    for name, f, b in (("decode, batch 1", 0.4e12, 700e9), ("decode, batch 32", 6e12, 800e9), ("prefill, long prompt", 28e12, 300e9), ("training matmul", 32e12, 250e9)):
        r = impl.roofline(f, b, PEAK_FLOPS, PEAK_BW)
        rows.append([name, r["intensity"], r["ridge"], r["bound"], r["attainable"] / 1e12])
    labkit.table(rows, ["workload", "intensity FLOP/byte", "ridge", "bound", "attainable TFLOP/s"])


def drill(impl):
    """Break it: repeated XID errors, memory remap failures, and a fault that returns after reboot."""
    show(impl, SAMPLES, "Drill A: fleet with XID and memory errors")
    labkit.heading("Drill B: gpu-3 had one XID, rebooted, and the XID returned")
    h = impl.gpu_health(SAMPLES[3])
    print("before reboot: %s -> %s" % (h["state"], impl.remediation(h)))
    print("after reboot, XID returned: %s" % impl.remediation(h, xid_after_reboot=1))
    print("A fault that returns after reboot is likely hardware; stop reset loops and start RMA.")

    labkit.heading("Drill C: low SM utilization, slow decode")
    r = impl.roofline(0.4e12, 700e9, PEAK_FLOPS, PEAK_BW)
    print("decode batch 1: intensity %.2f FLOP/byte, bound: %s" % (r["intensity"], r["bound"]))
    print("Low compute utilization during decode is expected when the workload waits on memory bandwidth.")


def security(impl):
    """Hardening: metrics exposure and observability identities."""
    labkit.heading("Security: GPU observability")
    rows = [("dcgm-exporter :9400", "scrape-path NetworkPolicy, only Prometheus", "ok"),
            ("dcgm-exporter :9400", "reachable from every pod", "REVIEW"),
            ("metrics labels", "pod and GPU UUID only", "ok"),
            ("metrics labels", "tenant or user IDs", "REVIEW"),
            ("observability DaemonSet", "dedicated service account", "ok"),
            ("observability DaemonSet", "runs as train-sa", "REVIEW"),
            ("dcgm-exporter image", ":latest, unsigned", "REVIEW")]
    labkit.table(rows, ["component", "configuration", "verdict"])
    print("\nKeep long-term metrics in private, encrypted buckets.")


def sre(impl):
    """SRE check: healthy schedulable GPUs, XID events and fabric canaries."""
    labkit.heading("SRE: SLIs from the lesson")
    states = [impl.gpu_health(x)["state"] for x in SAMPLES]
    healthy = states.count("healthy")
    print("healthy GPUs: %d of %d (%s)" % (healthy, len(SAMPLES), labkit.pct(healthy / len(SAMPLES))))
    print("GPUs with XID events in the last hour: %d" % sum(1 for x in SAMPLES if x["xid_count_1h"] > 0))
    rows = [("node-a", 235, 232), ("node-b", 235, 140)]
    labkit.table([[n, b, m, labkit.pct(m / b), "ok" if m / b >= 0.85 else "REGRESSION"] for n, b, m in rows],
                 ["fabric canary", "baseline busBW", "measured busBW", "of baseline", "verdict"])
    print("\nExample SLOs: healthy schedulable GPUs at least 98% of capacity; fabric canary at least 85% of baseline.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
