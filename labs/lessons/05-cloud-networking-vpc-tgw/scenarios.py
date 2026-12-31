"""Scenarios for the Lesson 5 lab: simulated VPC and Transit Gateway routing."""
import random

import labkit

ROUTES = [
    {"cidr": "0.0.0.0/0", "target": "nat-gw"},
    {"cidr": "10.0.0.0/8", "target": "tgw"},
    {"cidr": "10.9.0.0/16", "target": "tgw-shared-services"},
    {"cidr": "10.1.0.0/16", "target": "local"},
]
VPCS = [
    {"name": "prod", "cidr": "10.1.0.0/16"},
    {"name": "shared", "cidr": "10.9.0.0/16"},
    {"name": "sandbox", "cidr": "10.50.0.0/16"},
    {"name": "training", "cidr": "10.60.0.0/16"},
]
ATT = {"prod": "rt-prod", "shared": "rt-prod", "training": "rt-prod", "sandbox": "rt-sandbox"}
RTS = {"rt-prod": ["prod", "shared", "training"], "rt-sandbox": ["sandbox", "shared"]}


def baseline(impl):
    """Route lookups and reachability in a healthy network."""
    labkit.heading("Baseline: longest-prefix lookup in the prod VPC route table")
    rows = [[d, impl.lookup_route(d, ROUTES)] for d in ("10.1.2.3", "10.9.4.5", "10.60.1.1", "8.8.8.8")]
    labkit.table(rows, ["destination", "target"])
    labkit.heading("Baseline: reachability through the Transit Gateway")
    names = [v["name"] for v in VPCS]
    rows = [[s] + ["yes" if impl.tgw_reachable(s, d, ATT, RTS) else "no" for d in names] for s in names]
    labkit.table(rows, ["from / to"] + names)
    print("\nOverlapping CIDRs: %s" % (impl.find_overlaps(VPCS) or "none"))


def drill(impl):
    """Break it: a bad route, a segmentation leak and an overlapping CIDR."""
    labkit.heading("Drill A: someone adds 10.9.0.0/16 -> nat-gw by mistake? No: a more specific blackhole")
    routes = ROUTES + [{"cidr": "10.9.4.0/24", "target": "blackhole"}]
    for d in ("10.9.4.5", "10.9.5.5"):
        print("%s -> %s" % (d, impl.lookup_route(d, routes)))
    print("A more specific route wins, so only 10.9.4.0/24 is affected. Check specific routes before blaming the TGW.")

    labkit.heading("Drill B: sandbox associated with the prod route table")
    att = dict(ATT, sandbox="rt-prod")
    names = [v["name"] for v in VPCS]
    rows = [[s] + ["yes" if impl.tgw_reachable(s, d, att, RTS) else "no" for d in names] for s in names]
    labkit.table(rows, ["from / to"] + names)
    leak = impl.tgw_reachable("sandbox", "prod", att, RTS)
    print("\nsandbox can reach prod: %s. %s" % ("yes" if leak else "no", "Segmentation leak: restore the sandbox association." if leak else ""))

    labkit.heading("Drill C: a new VPC reuses an existing CIDR")
    vpcs = VPCS + [{"name": "legacy", "cidr": "10.1.128.0/17"}]
    print("overlaps: %s" % impl.find_overlaps(vpcs))


def security(impl):
    """Hardening: segmentation and route table ownership."""
    labkit.heading("Security: TGW segmentation review")
    rows = []
    names = [v["name"] for v in VPCS]
    for s in names:
        for d in names:
            if s != d and impl.tgw_reachable(s, d, ATT, RTS):
                rows.append([s, d, "allowed"])
    labkit.table(rows, ["from", "to", "path"])
    print("\nExpected: sandbox reaches only shared services. Prod, training and shared services may reach each other.")
    print("Controls: separate TGW route tables per tenancy, no default association or propagation on new attachments,")
    print("change review for route tables, and VPC flow logs to detect unexpected cross-tenant traffic.")
    leak = impl.tgw_reachable("sandbox", "prod", ATT, RTS) or impl.tgw_reachable("sandbox", "training", ATT, RTS)
    print("sandbox to prod or training reachable: %s" % ("yes (REVIEW)" if leak else "no (ok)"))


def sre(impl):
    """SRE check: path availability and TGW drops."""
    rng = random.Random(6)
    labkit.heading("SRE: SLIs from the lesson")
    paths = [("prod", "shared"), ("training", "shared"), ("sandbox", "shared"), ("prod", "training")]
    rows = []
    for s, d in paths:
        probes = 10000
        drops = rng.randint(0, 3) if (s, d) != ("training", "shared") else 140
        avail = (probes - drops) / probes
        rows.append(["%s to %s" % (s, d), probes, drops, labkit.pct(avail, 3), "ok" if avail >= 0.999 else "below SLO"])
    labkit.table(rows, ["path", "probes", "drops", "path availability", "SLO 99.9%"])
    print("\nExample SLO: path availability 99.9% per path. Probe each path separately; an average hides one bad path.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
