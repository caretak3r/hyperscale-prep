"""Reference solution for the Lesson 12 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""

import hashlib
import hmac


def resolve_image(ref, registry):
    known = set(registry.values())
    if "@sha256:" in ref:
        digest = "sha256:" + ref.split("@sha256:", 1)[1]
        return {"digest": digest, "pinned": True, "allowed": digest in known}
    digest = registry.get(ref)
    if digest is None and ":" not in ref.rsplit("/", 1)[-1]:
        digest = registry.get(ref + ":latest")
    return {"digest": digest, "pinned": False, "allowed": False}


def verify_signature(digest, signature, trusted_keys):
    if not signature:
        return None
    for name, key in trusted_keys.items():
        expected = hmac.new(key, digest.encode(), hashlib.sha256).hexdigest()
        if hmac.compare_digest(expected, signature):
            return name
    return None


def hardening_findings(container):
    f = []
    if container.get("privileged", False):
        f.append("privileged")
    if not container.get("runAsNonRoot", False):
        f.append("root user")
    if not container.get("readOnlyRootFilesystem", False):
        f.append("writable root filesystem")
    if container.get("allowPrivilegeEscalation", True):
        f.append("privilege escalation allowed")
    if container.get("seccompProfile") not in ("RuntimeDefault", "Localhost"):
        f.append("seccomp not set")
    if "ALL" not in [c.upper() for c in container.get("capabilities_drop", [])]:
        f.append("capabilities not dropped")
    return sorted(f)
