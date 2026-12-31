"""Reference solution for the Lesson 10 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def mtls_accept(mode, client_mtls, client_meshed):
    if mode == "STRICT":
        return "ACCEPT" if client_mtls else "REJECT"
    if mode == "DISABLE":
        return "REJECT" if client_mtls else "ACCEPT"
    return "ACCEPT"


def authz_decision(principal, policies, namespace):
    applicable = [p for p in policies if p["ns"] == namespace]
    if not applicable:
        return "ALLOW"
    if principal is None:
        return "DENY"
    return "ALLOW" if any(principal in p.get("allow", []) for p in applicable) else "DENY"


def cert_status(now, issued_at, lifetime, rotate_at_fraction=0.8):
    expires = issued_at + lifetime
    if now >= expires:
        return "expired"
    if now >= issued_at + lifetime * rotate_at_fraction:
        return "rotation_overdue"
    return "ok"
