"""Lesson 10 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""


def mtls_accept(mode, client_mtls, client_meshed):
    """TODO 1: ACCEPT or REJECT based on the PeerAuthentication mode."""
    raise NotImplementedError("TODO 1: implement mtls_accept in exercises.py")


def authz_decision(principal, policies, namespace):
    """TODO 2: ALLOW or DENY based on authorization policies in the namespace."""
    raise NotImplementedError("TODO 2: implement authz_decision in exercises.py")


def cert_status(now, issued_at, lifetime, rotate_at_fraction=0.8):
    """TODO 3: ok, rotation_overdue or expired."""
    raise NotImplementedError("TODO 3: implement cert_status in exercises.py")
