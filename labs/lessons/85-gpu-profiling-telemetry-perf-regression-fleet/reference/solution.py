"""Reference solution for the Lesson 85 lab.

Run it with REFERENCE=1, for example make test-reference or make drill REFERENCE=1.
"""


def classify_bottleneck(m):
    if m["GR_ENGINE_ACTIVE"] < 0.60:
        return "host-bound"
    if m["PIPE_TENSOR_ACTIVE"] > 0.60:
        return "compute-bound"
    if m["DRAM_ACTIVE"] > 0.75:
        return "hbm-bound"
    if m["SM_ACTIVE"] > 0.60 and m["PIPE_TENSOR_ACTIVE"] < 0.15:
        return "collective-straggler"
    return "mixed"


def profiling_allowed(tier, target):
    if tier in ("dcgm", "ebpf"):
        return target in ("fleet", "canary", "lab")
    if tier == "kineto":
        return target in ("canary", "lab")
    if tier in ("nsys", "ncu"):
        return target == "lab"
    return False


def regression(baseline, candidate, threshold):
    return (candidate - baseline) / baseline > threshold


def profiling_config_violations(cfg):
    v = []
    if cfg.get("restrict_profiling_to_admin") == 0 and cfg.get("multi_tenant"):
        v.append("counters-unrestricted")
    caps = set(cfg.get("capabilities", []))
    if caps & {"CAP_SYS_ADMIN", "SYS_PTRACE", "CAP_SYS_PTRACE"}:
        v.append("privileged-caps")
    if cfg.get("host_pid"):
        v.append("host-pid")
    if cfg.get("start_profile_public"):
        v.append("profile-endpoint-public")
    return sorted(v)
