"""Scenarios for the Lesson 9 lab: NetworkPolicy, RDMA bypass and sFlow sampling."""
import labkit

PODS = {
    "client": {"ns": "app", "labels": {"app": "client"}},
    "debug": {"ns": "app", "labels": {"app": "debug"}},
    "model": {"ns": "models", "labels": {"app": "model"}},
    "dns": {"ns": "kube-system", "labels": {"k8s-app": "kube-dns"}},
}
INGRESS = {"ns": "models", "pod_selector": {"app": "model"}, "types": ["Ingress"],
           "ingress": [{"from_labels": {"app": "client"}, "ports": [8000]}]}
EGRESS_WITH_DNS = {"ns": "app", "pod_selector": {"app": "client"}, "types": ["Egress"],
                   "egress": [{"to_labels": {"app": "model"}, "ports": [8000]}, {"to_labels": {"k8s-app": "kube-dns"}, "ports": [53]}]}
EGRESS_NO_DNS = {"ns": "app", "pod_selector": {"app": "client"}, "types": ["Egress"],
                 "egress": [{"to_labels": {"app": "model"}, "ports": [8000]}]}


def flow(src, dst, port, iface="eth0"):
    return {"src": src, "dst": dst, "port": port, "proto": "tcp", "iface": iface}


FLOWS = [flow("client", "model", 8000), flow("debug", "model", 8000), flow("client", "dns", 53),
         flow("debug", "dns", 53), flow("debug", "model", 8000, "net1")]


def show(impl, policies, title, flows=FLOWS):
    labkit.heading(title)
    rows = [[f["src"], f["dst"], f["port"], f["iface"], impl.np_verdict(f, policies, PODS),
             "BYPASS" if impl.rdma_bypass(f, policies, PODS) else "-"] for f in flows]
    labkit.table(rows, ["source", "destination", "port", "iface", "policy verdict", "RDMA bypass"])


def baseline(impl):
    """Default deny with explicit allows and a DNS carve-out."""
    show(impl, [INGRESS, EGRESS_WITH_DNS], "Baseline: ingress default deny on model, egress default deny on client with DNS")


def drill(impl):
    """Break it: DNS carve-out removed, RDMA bypass, and a tenant policy that can't override."""
    show(impl, [INGRESS, EGRESS_NO_DNS], "Drill A: egress deny without DNS carve-out")
    print("\nclient to dns:53 is now denied: service names stop resolving even though the model allow is unchanged.")
    show(impl, [INGRESS, EGRESS_WITH_DNS], "Drill B: debug pod reaches model over the RDMA NIC")
    print("\nThe debug pod is denied on eth0 but its net1 flow bypasses NetworkPolicy. The fabric needs VF ACLs or a separate VRF.")
    labkit.heading("Drill C: tenant tries to allow debug with its own policy")
    tenant = {"ns": "models", "pod_selector": {"app": "model"}, "types": ["Ingress"], "ingress": [{"from_labels": {"app": "debug"}, "ports": [8000]}]}
    show(impl, [INGRESS, EGRESS_WITH_DNS, tenant], "Tenant adds an allow for debug", [flow("debug", "model", 8000)])
    print("\nNetworkPolicy is additive: a tenant allow widens access. Platform denies that tenants can't override need an admin tier such as AdminNetworkPolicy.")


def security(impl):
    """Hardening: admin-tier deny and RDMA plane controls."""
    labkit.heading("Security: admin-tier policy modeled as a deny that wins")
    tenant = {"ns": "models", "pod_selector": {"app": "model"}, "types": ["Ingress"], "ingress": [{"from_labels": {"app": "debug"}, "ports": [8000]}]}
    policies = [INGRESS, EGRESS_WITH_DNS, tenant]
    rows = []
    for f in (flow("client", "model", 8000), flow("debug", "model", 8000), flow("debug", "model", 8000, "net1")):
        verdict = impl.np_verdict(f, policies, PODS)
        admin_deny = f["src"] == "debug"
        effective = "DENY" if admin_deny else verdict
        rows.append([f["src"], f["iface"], verdict, "DENY" if admin_deny else "-", effective,
                     "needs fabric ACL" if impl.rdma_bypass(f, policies, PODS) else "-"])
    labkit.table(rows, ["source", "iface", "NetworkPolicy", "admin tier", "effective on eth0", "RDMA plane"])
    print("\nAdminNetworkPolicy Deny rules are evaluated before namespaced policies, so tenants can't widen them.")
    print("On the RDMA plane, use VF ACLs, VLANs or VRFs, and never put cluster credentials or metadata listeners there.")


def sre(impl):
    """SRE check: policy-denied legitimate flows, DNS through policy, and sFlow load."""
    labkit.heading("SRE: SLIs from the lesson")
    legit = [flow("client", "model", 8000), flow("client", "dns", 53)]
    for label, pols in (("with DNS carve-out", [INGRESS, EGRESS_WITH_DNS]), ("without DNS carve-out", [INGRESS, EGRESS_NO_DNS])):
        denied = [f for f in legit if impl.np_verdict(f, pols, PODS) == "DENY"]
        print("%s: policy-denied legitimate flows %d of %d" % (label, len(denied), len(legit)))
    print()
    rows = []
    for gbps in (10, 100, 400):
        n = impl.sflow_rate(gbps, 1000)
        pps = gbps * 1e9 / 8 / 800
        rows.append([gbps, int(pps), "1 in %d" % n, int(pps / n)])
    labkit.table(rows, ["link Gbps", "packets/s at 800 B", "sampling rate", "samples/s"])
    print("\nExample SLOs: policy-denied legitimate flows near zero; DNS success through policy 99.9%.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
