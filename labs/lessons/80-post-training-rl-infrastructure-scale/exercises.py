"""Lesson 80 lab: functions you write.

Implement each TODO, then run make test. The reference implementation is in
reference/solution.py; make test-reference checks it.
"""


def sync_goodput(durations):
    """TODO 1: Effective GPU goodput of one synchronous RL step.

    durations: rollout durations in seconds for one step. The step ends when the
    longest rollout finishes, so goodput = sum(durations) / (len(durations) * max(durations)).
    Raise ValueError if durations is empty.
    """
    raise NotImplementedError("TODO 1: implement sync_goodput in exercises.py")


def partial_rollout_goodput(durations, cut_percentile):
    """TODO 2: Goodput when rollouts are preempted at a percentile of their durations.

    Compute the cut time as the nearest-rank percentile of durations (see
    labkit.percentile). Every rollout longer than the cut is stopped at the cut
    and resumed in the next step, so its time in this step is the cut.
    Return sum(min(d, cut)) / (len(durations) * cut).
    """
    raise NotImplementedError("TODO 2: implement partial_rollout_goodput in exercises.py")


def staleness_ok(generated_step, consumed_step, max_staleness):
    """TODO 3: True if consumed_step - generated_step <= max_staleness.

    Raise ValueError if consumed_step < generated_step.
    """
    raise NotImplementedError("TODO 3: implement staleness_ok in exercises.py")


def weight_sync_seconds(size_gb, bandwidth_gbps):
    """TODO 4: Seconds to move size_gb at bandwidth_gbps (GB/s). Raise ValueError if bandwidth <= 0."""
    raise NotImplementedError("TODO 4: implement weight_sync_seconds in exercises.py")


def sandbox_violations(pod):
    """TODO 5: Return a sorted list of hardening violations for a verifier sandbox pod spec.

    pod keys: runtime_class, egress (list), read_only_root, automount_sa_token,
    node_pool, bucket_iam, tests_mount_read_only, env (list of env var names).
    Rules:
      runtime_class must be one of gvisor, kata, firecracker -> "runtime"
      egress must be empty                                  -> "egress"
      read_only_root must be True                           -> "rootfs"
      automount_sa_token must be False                      -> "sa-token"
      node_pool must be "cpu-sandbox"                       -> "node-pool"
      bucket_iam must be "none"                             -> "bucket-iam"
      tests_mount_read_only must be True                    -> "tests-writable"
      env must not contain names ending in KEY, TOKEN, SECRET or ANSWER -> "secret-env"
    """
    raise NotImplementedError("TODO 5: implement sandbox_violations in exercises.py")
