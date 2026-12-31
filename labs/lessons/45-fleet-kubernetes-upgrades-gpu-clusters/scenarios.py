"""Scenarios for the Lesson 45 lab: skew, deprecated APIs and drains."""
import labkit

MANIFESTS = [
    {"name": "inference-deploy", "api_version": "apps/v1", "removed_in_minor": None},
    {"name": "legacy-pdb", "api_version": "policy/v1beta1", "removed_in_minor": 25},
    {"name": "helm-release-secret", "api_version": "autoscaling/v2beta1", "removed_in_minor": 26},
    {"name": "ingress-old", "api_version": "networking.k8s.io/v1beta1", "removed_in_minor": 22},
    {"name": "future-crd-consumer", "api_version": "example.io/v1beta1", "removed_in_minor": 40},
    {"name": "gpu-operator", "api_version": "apps/v1", "removed_in_minor": None},
]


def baseline(impl):
    """Skew and API checks before upgrade."""
    labkit.heading("Baseline: kubelet skew against API server 1.32")
    r = impl.skew_check("1.32.1", ["1.32.1", "1.31.4", "1.30.2"])
    labkit.table([[k, v] for k, v in r.items() if k != "control_plane_minor"], ["kubelet", "status"])
    labkit.heading("Deprecated APIs for target 1.32")
    d = impl.deprecated_apis(MANIFESTS, 32)
    print("blocked: %s; warning: %s; ok: %d" % (d["blocked"], d["warning"], d["ok"]))


def drill(impl):
    """Break it: nodes too far behind, removed APIs, and drains."""
    labkit.heading("Drill A: node pools lagging several minors")
    r = impl.skew_check("1.33.0", ["1.33.0", "1.31.0", "1.29.5", "1.34.0"])
    labkit.table([[k, v] for k, v in r.items() if k != "control_plane_minor"], ["kubelet", "status"])
    print("Upgrade lagging node pools before the control plane moves further ahead.")

    labkit.heading("Drill B: upgrade to 1.32 with old manifests")
    labkit.table([[m["name"], m["api_version"], m["removed_in_minor"] or "-"] for m in MANIFESTS], ["manifest", "apiVersion", "removed in minor"])
    d = impl.deprecated_apis(MANIFESTS, 32)
    print("blocked: %s" % d["blocked"])
    print("These fail with 'no matches for kind' after the upgrade.")

    labkit.heading("Drill C: node drains")
    nodes = [{"name": "gpu-01", "pdb_allowed_disruptions": 1, "gang": None},
             {"name": "gpu-02", "pdb_allowed_disruptions": 0, "gang": None},
             {"name": "gpu-03", "pdb_allowed_disruptions": 1, "gang": "pretrain-2048", "gang_size": 256, "job_minutes_since_checkpoint": 25},
             {"name": "gpu-04", "pdb_allowed_disruptions": 1, "gang": "pretrain-2048", "gang_size": 256, "job_minutes_since_checkpoint": 5},
             {"name": "gpu-05", "pdb_allowed_disruptions": 1, "gang": "finetune", "gang_size": 8, "job_minutes_since_checkpoint": 20}]
    plan = impl.drain_plan(nodes, 30)
    labkit.table([[n["name"], n["pdb_allowed_disruptions"], n["gang"] or "-", n.get("gang_size", "-"), n.get("job_minutes_since_checkpoint", "-"), p["action"]]
                  for n, p in zip(nodes, plan)], ["node", "PDB allowed", "gang", "gang size", "min since checkpoint", "action"])
    print("Checkpoint and yield large gangs before draining, so they don't restart from an old checkpoint.")


def security(impl):
    """Hardening: upgrade supply chain and access."""
    labkit.heading("Security: upgrades")
    rows = [("upgrade artifacts", "signed, verified", "ok"),
            ("upgrade controller", "scoped RBAC", "ok"),
            ("upgrade controller", "cluster-admin shared", "REVIEW"),
            ("admission policies", "tested against new version", "ok"),
            ("rollback", "tested, documented", "ok")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: deprecated API callers, skew and ring health."""
    labkit.heading("SRE: SLIs from the lesson")
    d = impl.deprecated_apis(MANIFESTS, 32)
    print("manifests using APIs removed in target: %d" % len(d["blocked"]))
    labkit.table([["1.32.1", 40], ["1.31.4", 8], ["1.29.5", 2]], ["kubelet version", "nodes"])
    labkit.table([["upgraded ring", "99.96%", "0.95"], ["previous ring", "99.95%", "0.95"]], ["ring", "API availability", "training goodput"])
    print("Example SLOs: zero callers of removed APIs before upgrade; kubelets within supported skew; ring SLIs within 1% of baseline.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
