"""Reference solution for the Lesson 9 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def _sel(selector, labels):
    return all(labels.get(k) == v for k, v in (selector or {}).items())


def _ingress_ok(flow, policies, pods):
    dst = pods[flow["dst"]]
    src = pods[flow["src"]]
    isolating = [p for p in policies if p["ns"] == dst["ns"] and _sel(p.get("pod_selector"), dst["labels"]) and "Ingress" in p["types"]]
    if not isolating:
        return True
    for p in isolating:
        for r in p.get("ingress", []):
            if _sel(r.get("from_labels"), src["labels"]) and (not r.get("ports") or flow["port"] in r["ports"]):
                return True
    return False


def _egress_ok(flow, policies, pods):
    dst = pods[flow["dst"]]
    src = pods[flow["src"]]
    isolating = [p for p in policies if p["ns"] == src["ns"] and _sel(p.get("pod_selector"), src["labels"]) and "Egress" in p["types"]]
    if not isolating:
        return True
    for p in isolating:
        for r in p.get("egress", []):
            if _sel(r.get("to_labels"), dst["labels"]) and (not r.get("ports") or flow["port"] in r["ports"]):
                return True
    return False


def np_verdict(flow, policies, pods):
    return "ALLOW" if _ingress_ok(flow, policies, pods) and _egress_ok(flow, policies, pods) else "DENY"


def rdma_bypass(flow, policies, pods):
    if flow.get("iface", "eth0") != "net1":
        return False
    return np_verdict(flow, policies, pods) == "DENY"


import math


def sflow_rate(link_gbps, target_samples_per_sec, avg_packet_bytes=800):
    pps = link_gbps * 1e9 / 8 / avg_packet_bytes
    return max(1, math.ceil(pps / target_samples_per_sec))
