"""Reference solution for the Lesson 89 lab.

Run it with REFERENCE=1, for example make test-reference or make drill REFERENCE=1.
"""


def download_seconds(size_gb, bandwidth_gbps, peers=1):
    if bandwidth_gbps <= 0 or peers < 1:
        raise ValueError("bad bandwidth or peers")
    return size_gb * 8 / (bandwidth_gbps / peers)


def cold_start_seconds(size_gb, source, bandwidth_gbps, peers, load_gbps):
    return download_seconds(size_gb, bandwidth_gbps, peers) + size_gb / load_gbps


def plan_waves(nodes, wave_size, source_capacity):
    if wave_size < 1 or source_capacity < 1:
        raise ValueError("bad wave size or capacity")
    step = min(wave_size, source_capacity)
    waves = []
    left = nodes
    while left > 0:
        waves.append(min(step, left))
        left -= step
    return waves


def verify_artifact(manifest, blobs, trusted_signers):
    problems = []
    if manifest.get("signer") not in trusted_signers:
        problems.append("untrusted-signer")
    if not manifest.get("signature_ok"):
        problems.append("bad-signature")
    for name, digest in manifest.get("files", {}).items():
        if name not in blobs:
            problems.append(f"missing:{name}")
        elif blobs[name] != digest:
            problems.append(f"digest-mismatch:{name}")
    return problems
