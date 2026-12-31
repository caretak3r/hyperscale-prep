"""Reference solution for the Lesson 5 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


import ipaddress


def lookup_route(dst, routes):
    ip = ipaddress.ip_address(dst)
    best = None
    for r in routes:
        net = ipaddress.ip_network(r["cidr"])
        if ip in net and (best is None or net.prefixlen > best[0]):
            best = (net.prefixlen, r["target"])
    return None if best is None else best[1]


def tgw_reachable(src, dst, attachments, tgw_route_tables):
    rt = attachments.get(src)
    if rt is None:
        return False
    return dst in tgw_route_tables.get(rt, [])


import ipaddress


def find_overlaps(vpcs):
    out = []
    for i in range(len(vpcs)):
        for j in range(i + 1, len(vpcs)):
            a, b = vpcs[i], vpcs[j]
            if ipaddress.ip_network(a["cidr"]).overlaps(ipaddress.ip_network(b["cidr"])):
                out.append(tuple(sorted((a["name"], b["name"]))))
    return sorted(out)
