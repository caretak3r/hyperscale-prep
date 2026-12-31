"""Lesson 7 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""


def evaluate_rules(request, rules):
    """TODO 1: return action (allow or block) and the names of matched rules."""
    raise NotImplementedError("TODO 1: implement evaluate_rules in exercises.py")


def rate_limit(state, client, now, rate, burst):
    """TODO 2: token bucket per client; return True if the request is allowed."""
    raise NotImplementedError("TODO 2: implement rate_limit in exercises.py")


import hmac


def origin_allows(headers, secret, locked):
    """TODO 3: when locked, accept only requests carrying the edge token."""
    raise NotImplementedError("TODO 3: implement origin_allows in exercises.py")
