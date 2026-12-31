"""Reference solution for the Lesson 90 lab.

Run it with REFERENCE=1, for example make test-reference or make drill REFERENCE=1.
"""


def verify_evidence(evidence, policy):
    failures = []
    if evidence.get("tee") != policy.get("tee"):
        failures.append("tee-mismatch")
    if evidence.get("debug"):
        failures.append("debug-enabled")
    if evidence.get("measurement") not in policy.get("measurements", []):
        failures.append("unknown-measurement")
    if evidence.get("firmware", 0) < policy.get("min_firmware", 0):
        failures.append("firmware-too-old")
    if evidence.get("nonce") != policy.get("nonce"):
        failures.append("nonce-mismatch")
    return failures


def release_key(evidence, policy, wrapped_key):
    return wrapped_key if not verify_evidence(evidence, policy) else None


def attest_overhead_s(base_start_s, attest_s, key_fetch_s):
    return base_start_s + attest_s + key_fetch_s


def reattest_due(last_attest_s, now_s, interval_s, event):
    if event in ("restart", "driver-update", "policy-change"):
        return True
    return now_s - last_attest_s >= interval_s
