"""Scenarios for the Lesson 90 lab: confidential AI attestation and key release.

A software simulation of attestation evidence. It does NOT create a TEE, use
NVIDIA confidential computing, Intel TDX, AMD SEV-SNP, or any hardware root of
trust. Evidence is plain JSON signed with an HMAC test key, so anyone who reads
the code can forge it. Real attestation depends on hardware keys and vendor
verification services that this lab cannot reproduce.
"""
import hashlib
import hmac
import json

import labkit

TEST_KEY = b"lab-only-not-a-hardware-key"
POLICY = {"tee": "sim-gpu-tee", "measurements": ["m-runtime-v3"], "min_firmware": 5, "nonce": "nonce-42"}


def sign(evidence):
    body = json.dumps(evidence, sort_keys=True).encode()
    return hmac.new(TEST_KEY, body, hashlib.sha256).hexdigest()


def baseline(impl):
    labkit.heading("Baseline: attestation evidence checks (simulated)")
    good = {"tee": "sim-gpu-tee", "measurement": "m-runtime-v3", "debug": False, "firmware": 6, "nonce": "nonce-42"}
    cases = [
        ("healthy enclave", good),
        ("debug mode on", dict(good, debug=True)),
        ("modified runtime image", dict(good, measurement="m-runtime-patched")),
        ("old firmware", dict(good, firmware=4)),
        ("replayed evidence", dict(good, nonce="nonce-17")),
    ]
    rows = []
    for label, ev in cases:
        failures = impl.verify_evidence(ev, POLICY)
        key = impl.release_key(ev, POLICY, "wrapped-model-key")
        rows.append([label, ", ".join(failures) or "-", "release key" if key else "DENY"])
    labkit.table(rows, ["evidence", "failures", "key release"])
    print()
    print("The model key is released only to a measured, up-to-date, non-debug TEE that answered this nonce.")


def drill(impl):
    labkit.heading("Drill A: replay and nonce binding")
    captured = {"tee": "sim-gpu-tee", "measurement": "m-runtime-v3", "debug": False, "firmware": 6, "nonce": "nonce-42"}
    fresh_policy = dict(POLICY, nonce="nonce-43")
    rows = [
        ["captured evidence, original nonce", ", ".join(impl.verify_evidence(captured, POLICY)) or "-",
         "accept" if not impl.verify_evidence(captured, POLICY) else "DENY"],
        ["captured evidence, new nonce", ", ".join(impl.verify_evidence(captured, fresh_policy)) or "-",
         "accept" if not impl.verify_evidence(captured, fresh_policy) else "DENY"],
    ]
    labkit.table(rows, ["attempt", "failures", "decision"])

    labkit.heading("Drill B: attestation adds to cold start")
    rows = []
    for label, base, att, fetch in (("no confidential computing", 80, 0, 0), ("attest once at start", 80, 3, 2),
                                    ("attest + slow key service", 80, 3, 25)):
        rows.append([label, impl.attest_overhead_s(base, att, fetch)])
    labkit.table(rows, ["setup", "cold start s (illustrative)"])

    labkit.heading("Drill C: re-attestation triggers")
    rows = []
    for event, age in (("none", 600), ("none", 3600), ("restart", 10), ("driver-update", 10), ("policy-change", 10)):
        rows.append([event, age, "re-attest" if impl.reattest_due(0, age, 3600, event) else "keep"])
    labkit.table(rows, ["event", "seconds since attestation", "decision"])


def security(impl):
    labkit.heading("Security: what the simulation cannot protect")
    ev = {"tee": "sim-gpu-tee", "measurement": "m-runtime-v3", "debug": False, "firmware": 6, "nonce": "nonce-42"}
    print("evidence signature:", sign(ev)[:16])
    forged = dict(ev, measurement="m-runtime-v3")
    print("forged with the same test key:", sign(forged)[:16])
    print("Anyone with TEST_KEY can sign evidence. Real TEEs sign with a hardware key the host never sees.")
    print()
    labkit.heading("Policy hygiene")
    rows = [
        ["measurements pinned to approved digests", "ok"],
        ["policy accepts any measurement", "REJECT: attestation proves nothing"],
        ["debug allowed for troubleshooting", "REJECT: host can inspect memory"],
        ["nonce reused across requests", "REJECT: replay"],
        ["key cached on host disk", "REJECT: key leaves the TEE boundary"],
    ]
    labkit.table(rows, ["policy", "verdict"])


def sre(impl):
    labkit.heading("SRE: attestation failures and key-release availability (simulated)")
    rows = []
    for label, fail_rate in (("healthy", 0.001), ("firmware rollout mismatch", 0.08), ("key service outage", 1.0)):
        starts = 1000
        failed = round(starts * fail_rate)
        rows.append([label, starts - failed, failed, labkit.pct((starts - failed) / starts)])
    labkit.table(rows, ["condition", "keys released", "denied", "success rate"])
    print("Track key-release denials separately from inference errors: a policy mismatch looks like an outage.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
