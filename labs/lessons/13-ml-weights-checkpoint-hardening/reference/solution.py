"""Reference solution for the Lesson 13 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""

import hashlib
import hmac


def verify_weights(content, manifest, trusted_keys):
    digest = hashlib.sha256(content).hexdigest()
    if not hmac.compare_digest(digest, str(manifest.get("sha256", ""))):
        return {"ok": False, "reason": "checksum_mismatch"}
    sig = manifest.get("signature")
    if not sig:
        return {"ok": False, "reason": "unsigned"}
    for key in trusted_keys.values():
        expected = hmac.new(key, digest.encode(), hashlib.sha256).hexdigest()
        if hmac.compare_digest(expected, sig):
            return {"ok": True, "reason": "ok"}
    return {"ok": False, "reason": "bad_signature"}


def authorize_storage(principal, action, key, grants):
    for g in grants.get(principal, []):
        if action in g["actions"] and key.startswith(g["prefix"]):
            return True
    return False


def checkpoint_durable(ckpt):
    problems = []
    if not ckpt.get("committed"):
        problems.append("not committed")
    if not ckpt.get("signature"):
        problems.append("unsigned")
    if not ckpt.get("object_lock"):
        problems.append("no object lock")
    if not ckpt.get("versioning"):
        problems.append("no versioning")
    sha = ckpt.get("sha256") or ""
    if not sha or sha not in ckpt.get("key", ""):
        problems.append("mutable key")
    problems.sort()
    return {
        "durable": "not committed" not in problems and "unsigned" not in problems,
        "immutable": not any(p in problems for p in ("no object lock", "no versioning", "mutable key")),
        "problems": problems,
    }
