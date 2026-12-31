"""Reference solution for the Lesson 80 lab.

Run it with REFERENCE=1, for example make test-reference or make drill REFERENCE=1.
"""
import labkit


def sync_goodput(durations):
    if not durations:
        raise ValueError("no durations")
    return sum(durations) / (len(durations) * max(durations))


def partial_rollout_goodput(durations, cut_percentile):
    if not durations:
        raise ValueError("no durations")
    cut = labkit.percentile(durations, cut_percentile)
    return sum(min(d, cut) for d in durations) / (len(durations) * cut)


def staleness_ok(generated_step, consumed_step, max_staleness):
    if consumed_step < generated_step:
        raise ValueError("consumed before generated")
    return consumed_step - generated_step <= max_staleness


def weight_sync_seconds(size_gb, bandwidth_gbps):
    if bandwidth_gbps <= 0:
        raise ValueError("bandwidth must be positive")
    return size_gb / bandwidth_gbps


def sandbox_violations(pod):
    v = []
    if pod.get("runtime_class") not in ("gvisor", "kata", "firecracker"):
        v.append("runtime")
    if pod.get("egress"):
        v.append("egress")
    if pod.get("read_only_root") is not True:
        v.append("rootfs")
    if pod.get("automount_sa_token") is not False:
        v.append("sa-token")
    if pod.get("node_pool") != "cpu-sandbox":
        v.append("node-pool")
    if pod.get("bucket_iam") != "none":
        v.append("bucket-iam")
    if pod.get("tests_mount_read_only") is not True:
        v.append("tests-writable")
    for name in pod.get("env", []):
        if name.upper().endswith(("KEY", "TOKEN", "SECRET", "ANSWER")):
            v.append("secret-env")
            break
    return sorted(v)
