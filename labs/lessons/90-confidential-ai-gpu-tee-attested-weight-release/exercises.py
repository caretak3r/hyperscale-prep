"""Lesson 90 lab: functions you write.

Implement each TODO, then run make test. The reference implementation is in
reference/solution.py; make test-reference checks it.
"""


def verify_evidence(evidence, policy):
    """TODO 1: Verify attestation evidence against a policy.

    evidence is a dict with keys:
      tee (str), measurement (str), debug (bool), firmware (int), nonce (str)
    policy is a dict with keys:
      tee (str), measurements (list of approved measurement strings),
      min_firmware (int), nonce (the nonce the verifier issued)
    Return a list of failures, in this order, including each that applies:
      "tee-mismatch", "debug-enabled", "unknown-measurement",
      "firmware-too-old", "nonce-mismatch"
    An empty list means the evidence is accepted.
    """
    raise NotImplementedError("TODO 1: implement verify_evidence in exercises.py")


def release_key(evidence, policy, wrapped_key):
    """TODO 2: Release the wrapped model key only if attestation passes.

    Return wrapped_key if verify_evidence returns no failures, otherwise None.
    """
    raise NotImplementedError("TODO 2: implement release_key in exercises.py")


def attest_overhead_s(base_start_s, attest_s, key_fetch_s):
    """TODO 3: Cold start with attestation = base_start_s + attest_s + key_fetch_s."""
    raise NotImplementedError("TODO 3: implement attest_overhead_s in exercises.py")


def reattest_due(last_attest_s, now_s, interval_s, event):
    """TODO 4: Decide whether a workload must re-attest.

    Return True if event is one of "restart", "driver-update" or "policy-change",
    or if now_s - last_attest_s >= interval_s. Otherwise False.
    """
    raise NotImplementedError("TODO 4: implement reattest_due in exercises.py")
