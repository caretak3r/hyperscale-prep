"""Lesson 8 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""


def identity_for(pods):
    """TODO 1: map each pod to a security identity derived from its security-relevant labels."""
    raise NotImplementedError("TODO 1: implement identity_for in exercises.py")


def _matches(selector, labels):
    return all(labels.get(k) == v for k, v in selector.items())


def policy_verdict(flow, policies):
    """TODO 2: FORWARDED or DROPPED for this flow."""
    raise NotImplementedError("TODO 2: implement policy_verdict in exercises.py")


def ipam_allocate(pool_size, events):
    """TODO 3: track IPAM allocations, failures and free IPs."""
    raise NotImplementedError("TODO 3: implement ipam_allocate in exercises.py")
