"""Lesson 6 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""


def best_path(paths):
    """TODO 1: highest local_pref, then shortest AS path, then name; ignore down paths."""
    raise NotImplementedError("TODO 1: implement best_path in exercises.py")


import ipaddress


def prefix_filter(prefixes, allowed):
    """TODO 2: reject the default route and anything outside the allowed prefixes."""
    raise NotImplementedError("TODO 2: implement prefix_filter in exercises.py")


def nat_ports(nat_ips, concurrent_connections, ports_per_ip=64512):
    """TODO 3: NAT port capacity, utilization, exhaustion and required NAT IPs."""
    raise NotImplementedError("TODO 3: implement nat_ports in exercises.py")
