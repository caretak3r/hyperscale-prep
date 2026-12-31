"""Scenarios for the Lesson 3 lab: simulated cluster provisioning and upgrades."""
import random

import labkit


def records(seed=4, n=40, bad_template=None):
    rng = random.Random(seed)
    out = []
    for i in range(n):
        template = rng.choice(["cpu-v1", "gpu-v2", "gpu-v3"])
        lead = {"cpu-v1": 14, "gpu-v2": 24, "gpu-v3": 30}[template] + rng.randint(-3, 12)
        ready = lead
        if rng.random() < 0.04:
            ready = None
        if template == bad_template and rng.random() < 0.6:
            ready = None
        out.append({"name": "cluster-%02d" % (i + 1), "template": template, "requested_at": 0, "ready_at": ready})
    return out


def show_stats(impl, recs, title):
    labkit.heading(title)
    s = impl.provisioning_stats(recs)
    print("provisioning success: %s" % labkit.pct(s["success_rate"]))
    print("p95 lead time (minutes): %s" % s["p95_lead_minutes"])
    labkit.table([[k, v] for k, v in sorted(s["by_template"].items())], ["template", "success rate"])
    return s


def baseline(impl):
    """Normal provisioning over a simulated month."""
    clusters = [
        {"name": "cluster-01", "control_plane_ok": True, "cni_ok": True, "dns_ok": True, "csi_ok": True, "probe_ok": True, "nodes_ready": 12, "nodes_desired": 12},
        {"name": "cluster-02", "control_plane_ok": True, "cni_ok": True, "dns_ok": False, "csi_ok": True, "probe_ok": False, "nodes_ready": 12, "nodes_desired": 12},
        {"name": "cluster-03", "control_plane_ok": True, "cni_ok": True, "dns_ok": True, "csi_ok": True, "probe_ok": True, "nodes_ready": 9, "nodes_desired": 12},
    ]
    labkit.heading("Baseline: readiness gate")
    labkit.table([[c["name"], c["control_plane_ok"], c["dns_ok"], c["probe_ok"], "%d/%d" % (c["nodes_ready"], c["nodes_desired"]), impl.cluster_ready(c)] for c in clusters],
                 ["cluster", "control plane", "dns", "probe", "nodes ready", "Ready"])
    print("\ncluster-02 has a healthy control plane but broken DNS; cluster-03 is missing nodes.")
    show_stats(impl, records(), "Baseline: provisioning over 40 requests")


def drill(impl):
    """Break it: a bad GPU template, then a node image that fails to boot during upgrade."""
    show_stats(impl, records(bad_template="gpu-v3"), "Drill A: gpu-v3 template fails often")
    print("\nThe overall success rate hides the bad template. Split by template before blaming the platform.")
    nodes = ["n%02d" % i for i in range(1, 13)]
    labkit.heading("Drill B: node-pool upgrade, wave size 3")
    for label, bad in (("good image", []), ("bad node image from n07", ["n07", "n08"])):
        r = impl.upgrade_pool(nodes, 3, fail_nodes=bad)
        print("%s: upgraded %d, failed %s, halted %s" % (label, len(r["upgraded"]), ", ".join(r["failed"]) or "none", "yes" if r["halted"] else "no"))
    print("\nWithout the halt, later waves would keep replacing healthy nodes with the bad image.")


def security(impl):
    """Hardening: who can create clusters, and what the template allows."""
    labkit.heading("Security: provisioning templates and credentials")
    templates = [
        {"template": "cpu-v1", "bootstrap_token": "short-lived, per node", "ssh": "disabled", "audit_logs": "on"},
        {"template": "gpu-v2", "bootstrap_token": "short-lived, per node", "ssh": "break-glass only", "audit_logs": "on"},
        {"template": "gpu-v3", "bootstrap_token": "shared, never expires", "ssh": "open to all operators", "audit_logs": "off"},
    ]
    rows = []
    for t in templates:
        risk = "never expires" in t["bootstrap_token"] or t["audit_logs"] == "off"
        rows.append([t["template"], t["bootstrap_token"], t["ssh"], t["audit_logs"], "REVIEW" if risk else "ok"])
    labkit.table(rows, ["template", "bootstrap token", "ssh", "audit logs", "verdict"])
    print("\nA shared bootstrap token that never expires lets anyone who finds it join nodes to the cluster.")
    print("Templates are code: review changes, sign the images they reference, and keep audit logs on from first boot.")


def sre(impl):
    """SRE check: provisioning success, lead time and upgrade success."""
    recs = records(seed=11, n=60)
    s = show_stats(impl, recs, "SRE: provisioning SLIs")
    nodes = ["n%02d" % i for i in range(1, 21)]
    ok = impl.upgrade_pool(nodes, 4)
    bad = impl.upgrade_pool(nodes, 4, fail_nodes=["n09"])
    print("\nupgrade success: good run upgraded %d/%d; run with a failure upgraded %d/%d and halted=%s" % (
        len(ok["upgraded"]), len(nodes), len(bad["upgraded"]), len(nodes), "yes" if bad["halted"] else "no"))
    print("Example SLOs: provisioning success at least 99%% per template; p95 lead time under 45 minutes.")
    print("Provisioning success meets SLO" if s["success_rate"] >= 0.99 else "Provisioning success below the 99%% example SLO: investigate by template")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
