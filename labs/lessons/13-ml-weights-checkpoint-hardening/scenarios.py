"""Scenarios for the Lesson 13 lab: weight verification, bucket permissions and checkpoint durability."""
import hashlib
import hmac

import labkit

KEYS = {"release": b"lab13-release-key"}
GRANTS = {
    "training": [{"actions": ["put", "get"], "prefix": "staging/"}],
    "promotion": [{"actions": ["get"], "prefix": "staging/"}, {"actions": ["put", "get"], "prefix": "prod/"}],
    "inference": [{"actions": ["get"], "prefix": "prod/"}],
    "notebook": [{"actions": ["get", "list"], "prefix": "staging/dev/"}],
}


def manifest(content, key=b"lab13-release-key", signed=True):
    d = hashlib.sha256(content).hexdigest()
    return {"sha256": d, "signature": hmac.new(key, d.encode(), hashlib.sha256).hexdigest() if signed else None}


def baseline(impl):
    """Verified load of good weights and the intended permission split."""
    content = b"model-weights-v1"
    labkit.heading("Baseline: verify weights before load")
    r = impl.verify_weights(content, manifest(content), KEYS)
    print("good weights: ok=%s reason=%s" % (r["ok"], r["reason"]))
    labkit.heading("Baseline: storage permissions")
    checks = [("training", "put", "staging/run7/step-1000"), ("training", "put", "prod/model"), ("promotion", "put", "prod/model"),
              ("inference", "get", "prod/model"), ("inference", "put", "prod/model"), ("notebook", "list", "prod/")]
    labkit.table([[p, a, k, "allow" if impl.authorize_storage(p, a, k, GRANTS) else "DENY"] for p, a, k in checks], ["principal", "action", "key", "decision"])


def drill(impl):
    """Break it: poisoned weights, a training job writing to prod, and an overwritten latest."""
    content = b"model-weights-v1"
    labkit.heading("Drill A: poisoned weights behind a signed image")
    cases = [("original", content, manifest(content)), ("tampered content", b"model-weights-poisoned", manifest(content)),
             ("unsigned", content, manifest(content, signed=False)), ("signed by attacker", content, manifest(content, key=b"attacker"))]
    labkit.table([[n, r["ok"], r["reason"]] for n, c, m in cases for r in [impl.verify_weights(c, m, KEYS)]], ["case", "ok", "reason"])

    labkit.heading("Drill B: training role gains prod write")
    grants = {k: list(v) for k, v in GRANTS.items()}
    grants["training"] = grants["training"] + [{"actions": ["put"], "prefix": "prod/"}]
    for label, g in (("intended", GRANTS), ("misconfigured", grants)):
        print("%s: training put prod/model -> %s" % (label, "allow" if impl.authorize_storage("training", "put", "prod/model", g) else "DENY"))

    labkit.heading("Drill C: promotion overwrote latest.safetensors")
    sha = hashlib.sha256(content).hexdigest()
    ckpts = [
        {"key": "prod/latest.safetensors", "sha256": sha, "committed": True, "signature": "sig", "object_lock": False, "versioning": False},
        {"key": "prod/model/sha256-" + sha, "sha256": sha, "committed": True, "signature": "sig", "object_lock": True, "versioning": True},
        {"key": "staging/run7/step-1000", "sha256": "", "committed": False, "signature": None, "object_lock": False, "versioning": True},
    ]
    labkit.table([[c["key"][:40], r["durable"], r["immutable"], "; ".join(r["problems"]) or "-"] for c in ckpts for r in [impl.checkpoint_durable(c)]],
                 ["checkpoint key", "durable", "immutable", "problems"])


def security(impl):
    """Hardening: bucket posture and permission review."""
    labkit.heading("Security: bucket posture")
    buckets = [
        {"bucket": "weights-prod", "public_access_block": True, "sse_kms": True, "object_lock": True, "versioning": True},
        {"bucket": "weights-staging", "public_access_block": True, "sse_kms": True, "object_lock": False, "versioning": True},
        {"bucket": "notebook-scratch", "public_access_block": False, "sse_kms": False, "object_lock": False, "versioning": False},
    ]
    rows = []
    for b in buckets:
        bad = [k for k in ("public_access_block", "sse_kms") if not b[k]]
        rows.append([b["bucket"], b["public_access_block"], b["sse_kms"], b["object_lock"], "REVIEW" if bad else "ok"])
    labkit.table(rows, ["bucket", "public access blocked", "SSE-KMS", "object lock", "verdict"])
    print()
    principals = ["training", "promotion", "inference", "notebook"]
    labkit.table([[p, "allow" if impl.authorize_storage(p, "get", "prod/model", GRANTS) else "DENY",
                   "allow" if impl.authorize_storage(p, "put", "prod/model", GRANTS) else "DENY"] for p in principals],
                 ["principal", "get prod", "put prod"])
    print("\nUse workload identity instead of node roles for bucket access, keep weights on private paths, and audit GetObject on prod prefixes.")


def sre(impl):
    """SRE check: verified weight-load success and checkpoint durability."""
    labkit.heading("SRE: SLIs from the lesson")
    content = b"model-weights-v1"
    loads = [("good", content, manifest(content))] * 96 + [("tampered", b"x", manifest(content))] * 2 + [("unsigned", content, manifest(content, signed=False))] * 2
    results = [impl.verify_weights(c, m, KEYS) for _, c, m in loads]
    ok = sum(1 for r in results if r["ok"])
    reasons = {}
    for r in results:
        reasons[r["reason"]] = reasons.get(r["reason"], 0) + 1
    print("loads: %d; verified: %d (%s)" % (len(results), ok, labkit.pct(ok / len(results))))
    labkit.table(sorted(reasons.items()), ["reason", "count"])
    print("unverified load attempts: %d (security SLI target: zero succeed)" % (len(results) - ok))
    print("Example SLOs: verified weight-load success at least 99.9% of legitimate loads; unsigned loads admitted: zero.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
