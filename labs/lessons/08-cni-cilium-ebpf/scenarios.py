"""Scenarios for the Lesson 8 lab: identities, policy verdicts and IPAM."""
import random

import labkit

PODS = [
    {"name": "frontend-a", "labels": {"app": "frontend", "ignore_pod-template-hash": "7c9"}},
    {"name": "frontend-b", "labels": {"app": "frontend", "ignore_pod-template-hash": "7c9"}},
    {"name": "api-a", "labels": {"app": "api"}},
    {"name": "db-a", "labels": {"app": "db"}},
    {"name": "debug-a", "labels": {"app": "debug"}},
    {"name": "dns", "labels": {"k8s-app": "kube-dns"}},
]
POLICIES = [
    {"name": "api-ingress", "endpoint": {"app": "api"}, "from": {"app": "frontend"}, "ports": [8080]},
    {"name": "db-ingress", "endpoint": {"app": "db"}, "from": {"app": "api"}, "ports": [5432]},
]
BY_NAME = {p["name"]: p for p in PODS}


def flows_table(impl, flows, policies, title):
    labkit.heading(title)
    rows = []
    for src, dst, port in flows:
        f = {"src_labels": BY_NAME[src]["labels"], "dst_labels": BY_NAME[dst]["labels"], "port": port, "proto": "tcp"}
        rows.append([src, dst, port, impl.policy_verdict(f, policies)])
    labkit.table(rows, ["source", "destination", "port", "verdict"])
    return rows


FLOWS = [("frontend-a", "api-a", 8080), ("frontend-b", "api-a", 8080), ("debug-a", "api-a", 8080),
         ("api-a", "db-a", 5432), ("frontend-a", "db-a", 5432), ("api-a", "frontend-a", 80), ("api-a", "dns", 53)]


def baseline(impl):
    """Identities and policy verdicts in a healthy cluster."""
    labkit.heading("Baseline: security identities")
    ids = impl.identity_for(PODS)
    labkit.table([[p["name"], ", ".join("%s=%s" % kv for kv in sorted(p["labels"].items())), ids[p["name"]]] for p in PODS], ["pod", "labels", "identity"])
    print("\nfrontend-a and frontend-b share an identity because only the ignored hash label differs.")
    flows_table(impl, FLOWS, POLICIES, "Baseline: policy verdicts")


def drill(impl):
    """Break it: a label rename, a missing DNS egress allow, and IPAM exhaustion."""
    labkit.heading("Drill A: frontend relabeled app=web without updating policy")
    saved = dict(BY_NAME["frontend-a"]["labels"])
    BY_NAME["frontend-a"]["labels"] = {"app": "web"}
    flows_table(impl, [("frontend-a", "api-a", 8080), ("frontend-b", "api-a", 8080)], POLICIES, "Verdicts after relabel")
    BY_NAME["frontend-a"]["labels"] = saved
    print("Policy drops after an upgrade are often identity changes from label renames.")

    labkit.heading("Drill B: default-deny egress without a DNS carve-out")
    egress = [{"name": "default-deny-egress", "endpoint": {"app": "api"}, "from": {"app": "frontend"}, "ports": []}]
    flows_table(impl, [("api-a", "dns", 53)], egress, "Egress from api to DNS, modeled as ingress to DNS")
    print("Here the DNS pod is selected by an egress-deny modeled as a policy with no allowed ports, so DNS is DROPPED.")

    labkit.heading("Drill C: IPAM exhaustion on one node")
    events = [("add", "pod-%02d" % i) for i in range(1, 9)] + [("del", "pod-03"), ("add", "pod-09")]
    r = impl.ipam_allocate(6, events)
    print("pool size 6; allocated: %s" % ", ".join(r["allocated"]))
    print("failed to get an IP: %s" % (", ".join(r["failed"]) or "none"))
    print("free IPs: %d" % r["free"])
    print("These pods would be Pending with free CPU and memory.")


def security(impl):
    """Hardening: default deny for model-serving pods and who can edit policy."""
    labkit.heading("Security: model-serving namespace")
    policies = POLICIES + [{"name": "model-ingress", "endpoint": {"app": "model"}, "from": {"app": "gateway"}, "ports": [8000]}]
    pods = dict(BY_NAME)
    pods["model-a"] = {"name": "model-a", "labels": {"app": "model"}}
    pods["gateway-a"] = {"name": "gateway-a", "labels": {"app": "gateway"}}
    rows = []
    for src in ("gateway-a", "debug-a", "frontend-a"):
        f = {"src_labels": pods[src]["labels"], "dst_labels": pods["model-a"]["labels"], "port": 8000, "proto": "tcp"}
        rows.append([src, "model-a", 8000, impl.policy_verdict(f, policies)])
    labkit.table(rows, ["source", "destination", "port", "verdict"])
    print("\nOnly the ingress gateway should reach model pods. A debug pod reaching them is a finding.")
    rbac = [("platform-team", "edit CiliumNetworkPolicy", "ok"), ("app-team", "edit CiliumNetworkPolicy", "REVIEW"), ("app-team", "edit CiliumClusterwideNetworkPolicy", "REVIEW")]
    print()
    labkit.table(rbac, ["subject", "permission", "verdict"])
    print("Restrict policy CRDs to platform teams, and review cluster-wide policies as carefully as RBAC.")


def sre(impl):
    """SRE check: unexpected drops and IPAM headroom."""
    rng = random.Random(13)
    labkit.heading("SRE: SLIs from the lesson")
    rows = flows_table(impl, FLOWS, POLICIES, "Flows and verdicts")
    dropped = [r for r in rows if r[3] == "DROPPED"]
    expected_drops = {("debug-a", "api-a", 8080), ("frontend-a", "db-a", 5432)}
    unexpected = [r for r in dropped if tuple(r[:3]) not in expected_drops]
    print("\ndropped flows: %d; unexpected drops: %d" % (len(dropped), len(unexpected)))
    pool = 64
    used = 58 + rng.randint(0, 3)
    print("IPAM on node-1: %d of %d used (%s)" % (used, pool, labkit.pct(used / pool)))
    print("Example SLOs: unexpected drops near zero; alert when a node IPAM pool is above 90%.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
