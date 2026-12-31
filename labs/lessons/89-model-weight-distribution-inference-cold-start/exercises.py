"""Lesson 89 lab: functions you write.

Implement each TODO, then run make test. The reference implementation is in
reference/solution.py; make test-reference checks it.
"""


def download_seconds(size_gb, bandwidth_gbps, peers=1):
    """TODO 1: Seconds to fetch size_gb from a source.

    bandwidth_gbps is the source link speed in gigabits per second, shared by
    peers concurrent downloaders. Convert GB to gigabits by multiplying by 8.
    Raise ValueError if bandwidth_gbps <= 0 or peers < 1.
    """
    raise NotImplementedError("TODO 1: implement download_seconds in exercises.py")


def cold_start_seconds(size_gb, source, bandwidth_gbps, peers, load_gbps):
    """TODO 2: Cold-start time = transfer time + load time into GPU memory.

    source is "registry", "cache" or "peer" (kept for reporting; the bandwidth
    argument already describes the source). bandwidth_gbps is shared by peers
    concurrent downloaders. load_gbps is the host-to-GPU load speed in GB/s.
    """
    raise NotImplementedError("TODO 2: implement cold_start_seconds in exercises.py")


def plan_waves(nodes, wave_size, source_capacity):
    """TODO 3: Split a rollout into waves that the source can serve.

    Return a list of wave sizes. Each wave is at most wave_size nodes and at
    most source_capacity concurrent pulls. The last wave may be smaller.
    Raise ValueError if wave_size < 1 or source_capacity < 1.
    """
    raise NotImplementedError("TODO 3: implement plan_waves in exercises.py")


def verify_artifact(manifest, blobs, trusted_signers):
    """TODO 4: Check a model artifact before loading it.

    manifest is a dict with keys signer, signature_ok (bool) and files
    (dict filename -> expected sha256). blobs maps filename -> actual sha256.
    Return a list of problems, in this order:
    - "untrusted-signer" if signer not in trusted_signers
    - "bad-signature" if signature_ok is False
    - "missing:<file>" for each manifest file absent from blobs
    - "digest-mismatch:<file>" for each file whose digest differs
    An empty list means the artifact is safe to load.
    """
    raise NotImplementedError("TODO 4: implement verify_artifact in exercises.py")
