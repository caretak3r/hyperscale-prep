"""Lesson 5 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""


import ipaddress


def lookup_route(dst, routes):
    """TODO 1: return the target of the longest-prefix route containing dst, or None."""
    raise NotImplementedError("TODO 1: implement lookup_route in exercises.py")


def tgw_reachable(src, dst, attachments, tgw_route_tables):
    """TODO 2: reachable only if dst is in the TGW route table associated with src."""
    raise NotImplementedError("TODO 2: implement tgw_reachable in exercises.py")


def find_overlaps(vpcs):
    """TODO 3: return sorted pairs of VPC names whose CIDRs overlap."""
    raise NotImplementedError("TODO 3: implement find_overlaps in exercises.py")
