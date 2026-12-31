"""Lesson 48 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""


def expiry_headroom(certs, now, warn_fraction=0.25):
    """TODO 1: expiry headroom per certificate."""
    raise NotImplementedError("TODO 1: implement expiry_headroom in exercises.py")


def simulate_rotation(duration_s, ttl_s, renew_fraction=0.5, reloads=True, signing_outage=None):
    """TODO 2: rotation simulation with reload behavior and signing outages."""
    raise NotImplementedError("TODO 2: implement simulate_rotation in exercises.py")


def bundle_check(peers, active_roots):
    """TODO 3: peers whose trust bundle lacks an active root."""
    raise NotImplementedError("TODO 3: implement bundle_check in exercises.py")
