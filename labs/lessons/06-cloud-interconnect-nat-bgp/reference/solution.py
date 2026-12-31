"""Reference solution for the Lesson 6 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def best_path(paths):
    up = [p for p in paths if p.get("up", True)]
    if not up:
        return None
    return sorted(up, key=lambda p: (-p["local_pref"], len(p["as_path"]), p["name"]))[0]["name"]


import ipaddress


def prefix_filter(prefixes, allowed):
    allowed_nets = [ipaddress.ip_network(a) for a in allowed]
    accepted, rejected = [], []
    for p in prefixes:
        net = ipaddress.ip_network(p)
        if p == "0.0.0.0/0" or not any(net.subnet_of(a) for a in allowed_nets):
            rejected.append(p)
        else:
            accepted.append(p)
    return {"accepted": accepted, "rejected": rejected}


import math


def nat_ports(nat_ips, concurrent_connections, ports_per_ip=64512):
    capacity = nat_ips * ports_per_ip
    return {
        "capacity": capacity,
        "used": concurrent_connections,
        "utilization": concurrent_connections / capacity if capacity else float("inf"),
        "exhausted": concurrent_connections > capacity,
        "needed_ips": max(1, math.ceil(concurrent_connections / (0.8 * ports_per_ip))),
    }
