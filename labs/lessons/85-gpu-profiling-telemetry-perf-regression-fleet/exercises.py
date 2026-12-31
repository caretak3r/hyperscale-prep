"""Lesson 85 lab: functions you write.

Implement each TODO, then run make test. The reference implementation is in
reference/solution.py; make test-reference checks it.
"""


def classify_bottleneck(m):
    """TODO 1: Classify a GPU bottleneck from DCGM profiling counters.

    m has keys GR_ENGINE_ACTIVE, PIPE_TENSOR_ACTIVE, DRAM_ACTIVE, SM_ACTIVE (fractions 0-1).
    Rules, in order:
      GR_ENGINE_ACTIVE < 0.60                                  -> "host-bound"
      PIPE_TENSOR_ACTIVE > 0.60                                -> "compute-bound"
      DRAM_ACTIVE > 0.75                                       -> "hbm-bound"
      SM_ACTIVE > 0.60 and PIPE_TENSOR_ACTIVE < 0.15           -> "collective-straggler"
      otherwise                                                -> "mixed"
    """
    raise NotImplementedError("TODO 1: implement classify_bottleneck in exercises.py")


def profiling_allowed(tier, target):
    """TODO 2: Profiling blast-radius ladder.

    tier is "dcgm", "ebpf", "kineto", "nsys" or "ncu".
    target is "fleet", "canary" or "lab".
    dcgm and ebpf: allowed anywhere. kineto: only "canary" or "lab".
    nsys and ncu: only "lab". Unknown tier: False.
    """
    raise NotImplementedError("TODO 2: implement profiling_allowed in exercises.py")


def regression(baseline, candidate, threshold):
    """TODO 3: Return True if candidate is worse than baseline by more than threshold (fraction).

    For latency metrics higher is worse: (candidate - baseline) / baseline > threshold.
    """
    raise NotImplementedError("TODO 3: implement regression in exercises.py")


def profiling_config_violations(cfg):
    """TODO 4: Return a sorted list of profiling security violations.

    cfg keys: restrict_profiling_to_admin (0 or 1), capabilities (list),
    host_pid (bool), start_profile_public (bool), multi_tenant (bool).
      restrict_profiling_to_admin == 0 and multi_tenant -> "counters-unrestricted"
      any of CAP_SYS_ADMIN, SYS_PTRACE, CAP_SYS_PTRACE in capabilities -> "privileged-caps"
      host_pid True -> "host-pid"
      start_profile_public True -> "profile-endpoint-public"
    """
    raise NotImplementedError("TODO 4: implement profiling_config_violations in exercises.py")
