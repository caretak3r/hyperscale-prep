"""Scenarios for the Lesson 6 lab: hybrid routing, prefix filters and NAT sizing."""
import random

import labkit

ALLOWED = ["10.20.0.0/16", "10.21.0.0/16", "172.16.0.0/16"]


def paths(dx_up=True, vpn_pref=90, dx_pref=200):
    return [
        {"name": "direct-connect", "local_pref": dx_pref, "as_path": [65010], "up": dx_up},
        {"name": "vpn", "local_pref": vpn_pref, "as_path": [65020, 65030], "up": True},
    ]


def baseline(impl):
    """Healthy hybrid connectivity."""
    labkit.heading("Baseline: path selection")
    p = paths()
    labkit.table([[x["name"], x["local_pref"], len(x["as_path"]), x["up"]] for x in p], ["path", "local_pref", "AS path length", "up"])
    print("best path: %s" % impl.best_path(p))
    labkit.heading("Baseline: prefixes received from on-prem")
    r = impl.prefix_filter(["10.20.0.0/16", "10.21.4.0/24", "172.16.0.0/16"], ALLOWED)
    print("accepted: %s" % ", ".join(r["accepted"]))
    print("rejected: %s" % (", ".join(r["rejected"]) or "none"))
    labkit.heading("Baseline: NAT ports")
    n = impl.nat_ports(2, 40000)
    print("capacity %d, used %d, utilization %s, needed IPs %d" % (n["capacity"], n["used"], labkit.pct(n["utilization"]), n["needed_ips"]))


def drill(impl):
    """Break it: VPN preferred over DX, a default route from corp, and NAT exhaustion."""
    labkit.heading("Drill A: traffic takes VPN while Direct Connect is up")
    p = paths(vpn_pref=250)
    labkit.table([[x["name"], x["local_pref"], len(x["as_path"]), x["up"]] for x in p], ["path", "local_pref", "AS path length", "up"])
    print("best path: %s" % impl.best_path(p))
    print("Direct Connect is up, but the VPN has higher local preference.")
    labkit.heading("Drill A2: Direct Connect goes down")
    print("best path: %s" % impl.best_path(paths(dx_up=False)))

    labkit.heading("Drill B: on-prem advertises a default route and an unexpected summary")
    r = impl.prefix_filter(["10.20.0.0/16", "0.0.0.0/0", "10.0.0.0/8", "172.16.8.0/22"], ALLOWED)
    print("accepted: %s" % ", ".join(r["accepted"]))
    print("rejected: %s" % ", ".join(r["rejected"]))

    labkit.heading("Drill C: registry pulls exhaust NAT ports")
    rows = []
    for conns in (30000, 60000, 90000, 150000):
        n = impl.nat_ports(1, conns)
        rows.append([conns, n["capacity"], labkit.pct(n["utilization"]), n["exhausted"], n["needed_ips"]])
    labkit.table(rows, ["concurrent connections", "capacity (1 NAT IP)", "utilization", "exhausted", "NAT IPs needed"])


def security(impl):
    """Hardening: prefix filters in both directions and NAT is not a firewall."""
    labkit.heading("Security: what we advertise to on-prem")
    advertised = ["10.100.0.0/16", "10.100.0.0/15", "0.0.0.0/0"]
    r = impl.prefix_filter(advertised, ["10.100.0.0/16", "10.100.0.0/15"])
    labkit.table([[p, "advertise" if p in r["accepted"] else "DENY"] for p in advertised], ["prefix", "outbound policy"])
    print("\nAdvertising 0.0.0.0/0 to the corporate core can pull corporate internet traffic through the cloud.")
    print("NAT hides source addresses but does not authenticate or authorize. Use Private Link plus IAM for registries,")
    print("encrypt the hybrid hop when policy requires it, and keep forward and return paths symmetric so inspection isn't bypassed.")


def sre(impl):
    """SRE check: BGP session up and egress success."""
    rng = random.Random(12)
    labkit.heading("SRE: SLIs from the lesson")
    minutes = 7 * 24 * 60
    rows = []
    for name, down in (("direct-connect", 25), ("vpn", 90)):
        up = minutes - down - rng.randint(0, 5)
        rows.append([name, minutes, up, labkit.pct(up / minutes, 3)])
    labkit.table(rows, ["BGP session", "minutes", "minutes up", "session up ratio"])
    pulls = 200000
    failed = 12
    n = impl.nat_ports(2, 95000)
    print("\negress success (registry pulls): %s" % labkit.pct((pulls - failed) / pulls, 3))
    print("NAT utilization: %s across 2 IPs; needed IPs at 80%% headroom: %d" % (labkit.pct(n["utilization"]), n["needed_ips"]))
    print("Example SLOs: BGP session up 99.9% per link; egress success 99.95%. Session values here are simulated.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
