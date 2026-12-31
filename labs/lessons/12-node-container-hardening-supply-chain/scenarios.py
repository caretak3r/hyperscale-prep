"""Scenarios for the Lesson 12 lab: a small signing and admission pipeline."""
import hashlib
import hmac

import labkit

KEYS = {"release": b"lab12-release-key"}


def sign(digest, key=b"lab12-release-key"):
    return hmac.new(key, digest.encode(), hashlib.sha256).hexdigest()


def admit(impl, ref, registry, signatures):
    r = impl.resolve_image(ref, registry)
    signer = impl.verify_signature(r["digest"], signatures.get(r["digest"], ""), KEYS) if r["digest"] else None
    allowed = r["allowed"] and signer is not None
    return r, signer, allowed


def show(impl, cases, registry, signatures, title):
    labkit.heading(title)
    rows = []
    for ref in cases:
        r, signer, allowed = admit(impl, ref, registry, signatures)
        rows.append([ref, r["digest"], r["pinned"], signer or "-", "admit" if allowed else "REJECT"])
    labkit.table(rows, ["image ref", "digest", "pinned", "verified by", "admission"])


def baseline(impl):
    """Signed images deployed by digest."""
    registry = {"registry.local/api:v1": "sha256:aaa", "registry.local/api:v2": "sha256:bbb"}
    signatures = {"sha256:aaa": sign("sha256:aaa"), "sha256:bbb": sign("sha256:bbb")}
    show(impl, ["registry.local/api@sha256:aaa", "registry.local/api@sha256:bbb", "registry.local/api:v1"], registry, signatures, "Baseline: admission by digest and signature")
    print("\nThe tag reference resolves to a signed digest but is rejected because tags can move.")


def drill(impl):
    """Break it: a moved tag, a signature from an untrusted key, and a mirror missing signatures."""
    registry = {"registry.local/api:v1": "sha256:aaa"}
    signatures = {"sha256:aaa": sign("sha256:aaa")}
    show(impl, ["registry.local/api:v1", "registry.local/api@sha256:aaa"], registry, signatures, "Drill A: before the tag moves")
    registry["registry.local/api:v1"] = "sha256:evil"
    registry["registry.local/api:previous"] = "sha256:aaa"  # the old image is still stored by digest
    signatures["sha256:evil"] = sign("sha256:evil", b"attacker-key")
    show(impl, ["registry.local/api:v1", "registry.local/api@sha256:aaa"], registry, signatures, "Drill A: attacker moves tag v1 to a malicious image")
    print("\nThe digest-pinned deploy still runs sha256:aaa. A tag deploy would now pull sha256:evil, which is signed by an untrusted key.")

    labkit.heading("Drill B: mirror copied images but not signatures")
    mirror = {"mirror.local/api:v2": "sha256:bbb"}
    show(impl, ["mirror.local/api@sha256:bbb"], mirror, {}, "Mirror without signatures")
    print("Mirror signatures and referrers along with images.")

    labkit.heading("Drill C: container hardening")
    containers = {
        "hardened": {"runAsNonRoot": True, "readOnlyRootFilesystem": True, "allowPrivilegeEscalation": False, "seccompProfile": "RuntimeDefault", "capabilities_drop": ["ALL"]},
        "default": {},
        "debug": {"privileged": True},
    }
    labkit.table([[k, "; ".join(impl.hardening_findings(v)) or "-"] for k, v in containers.items()], ["container", "findings"])


def security(impl):
    """Hardening: admission rules for provenance."""
    labkit.heading("Security: provenance admission rules")
    rules = [
        ("deploy only by digest", True),
        ("verify signature against trusted release keys", True),
        ("mirror signatures with images", True),
        ("allow :latest in prod", False),
        ("privileged debug pods in app namespaces", False),
    ]
    labkit.table([[r, "required" if ok else "deny"] for r, ok in rules], ["rule", "policy"])
    registry = {"registry.local/api:latest": "sha256:ccc"}
    show(impl, ["registry.local/api:latest", "registry.local/api@sha256:ccc"], registry, {"sha256:ccc": sign("sha256:ccc", b"someone-else")}, "Unsigned-by-trusted-key and latest")
    print("\nPrefer workload identity for registry pulls over long-lived imagePullSecrets, and keep registries private.")


def sre(impl):
    """SRE check: image pulls, verification latency and patch latency."""
    labkit.heading("SRE: SLIs from the lesson (illustrative values)")
    rows = [["image pull duration p95", "6.2 s", "< 30 s"], ["pull failures", "0.3%", "< 1%"],
            ["signature verification p99 at admission", "85 ms", "< 100 ms"], ["patch latency for critical CVEs (90% of images)", "5 days", "< 7 days"],
            ["mirror pull success", "99.97%", "> 99.9%"]]
    labkit.table(rows, ["SLI", "value", "example target"])
    registry = {"registry.local/api:v1": "sha256:aaa"}
    r, signer, allowed = admit(impl, "registry.local/api@sha256:aaa", registry, {"sha256:aaa": sign("sha256:aaa")})
    print("\nadmission check for signed digest: %s" % ("admit" if allowed else "REJECT"))


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
