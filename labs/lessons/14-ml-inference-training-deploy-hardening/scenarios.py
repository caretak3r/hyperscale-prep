"""Scenarios for the Lesson 14 lab: admission, GPU pool isolation and egress."""
import labkit

GOOD = {"kind": "Deployment", "namespace": "model-serving", "image": "reg/serve@sha256:1", "image_signed": True,
        "model_ref": "reg/model@sha256:2", "model_signed": True, "privileged": False, "host_path": False, "run_as_non_root": True}
SERVE_NODE = {"name": "gpu-serve-1", "labels": {"pool": "serve"}, "taints": ["workload=serve:NoSchedule"]}
TRAIN_NODE = {"name": "gpu-train-1", "labels": {"pool": "train"}, "taints": ["workload=train:NoSchedule"]}
RULES = [{"host": "weights.internal", "action": "allow"}, {"host": "*.huggingface.co", "action": "deny"}, {"host": "*.internal", "action": "allow"}]


def baseline(impl):
    """Compliant workloads, correct pools and controlled egress."""
    labkit.heading("Baseline: admission")
    ws = [dict(GOOD), dict(GOOD, kind="Job", namespace="model-training")]
    labkit.table([[w["kind"], w["namespace"], "; ".join(impl.admit_workload(w)) or "admit"] for w in ws], ["kind", "namespace", "admission"])
    labkit.heading("Baseline: GPU pools")
    pods = [("serve-api", {"workload": "serve", "node_selector": {"pool": "serve"}, "tolerations": ["workload=serve:NoSchedule"]}, SERVE_NODE),
            ("train-job", {"workload": "train", "node_selector": {"pool": "train"}, "tolerations": ["workload=train:NoSchedule"]}, TRAIN_NODE)]
    labkit.table([[n, p["workload"], node["name"], impl.pool_ok(p, node)] for n, p, node in pods], ["pod", "workload", "node", "pool ok"])
    labkit.heading("Baseline: egress from serving pods")
    labkit.table([[d, impl.egress_allowed(d, RULES)] for d in ("weights.internal", "metrics.internal", "huggingface.co", "example.com")], ["destination", "egress"])


def drill(impl):
    """Break it: a CronJob bypass, a training job on serving nodes, and runtime pulls from a public hub."""
    labkit.heading("Drill A: policy that only matched Pods and Deployments")
    ws = [dict(GOOD, kind="CronJob", model_ref="reg/model:latest", model_signed=False), dict(GOOD, kind="Job", privileged=True)]
    labkit.table([[w["kind"], "; ".join(impl.admit_workload(w)) or "admit"] for w in ws], ["kind", "your admission result"])
    print("If your TODO 1 skips Job or CronJob, these slip through. Check every kind.")

    labkit.heading("Drill B: training job schedules on serving GPU nodes")
    pods = [("train-job", {"workload": "train", "node_selector": {}, "tolerations": ["workload=serve:NoSchedule"]}, SERVE_NODE),
            ("serve-api", {"workload": "serve", "node_selector": {"pool": "serve"}, "tolerations": ["workload=serve:NoSchedule"]}, SERVE_NODE)]
    labkit.table([[n, p["workload"], node["name"], impl.pool_ok(p, node)] for n, p, node in pods], ["pod", "workload", "node", "pool ok"])

    labkit.heading("Drill C: serving pod pulls from a public model hub at runtime")
    labkit.table([[d, impl.egress_allowed(d, RULES)] for d in ("weights.internal", "huggingface.co", "cdn-lfs.huggingface.co")], ["destination", "egress"])
    print("\nPromote models into a private store instead of pulling from public hubs at runtime.")


def security(impl):
    """Hardening: layered controls for model namespaces."""
    labkit.heading("Security: layered controls")
    controls = [("signed images and signed, pinned models", impl.admit_workload(dict(GOOD)) == []),
                ("no privileged or hostPath", "privileged" in impl.admit_workload(dict(GOOD, privileged=True))),
                ("serving pods only on serving pool", not impl.pool_ok({"workload": "train", "node_selector": {}, "tolerations": ["workload=serve:NoSchedule"]}, SERVE_NODE)),
                ("public model hubs denied", impl.egress_allowed("huggingface.co", RULES) == "DENY"),
                ("unknown destinations denied by default", impl.egress_allowed("unknown.example", RULES) == "DENY")]
    labkit.table([[c, "pass" if ok else "FAIL"] for c, ok in controls], ["control", "result"])
    print("\nAlso: default-deny NetworkPolicy between training and serving namespaces, secrets from an external secrets store, and no public LoadBalancer without auth.")


def sre(impl):
    """SRE check: admission denials, secret sync and GPU pool isolation."""
    labkit.heading("SRE: SLIs from the lesson")
    ws = [dict(GOOD), dict(GOOD), dict(GOOD, image_signed=False), dict(GOOD, kind="CronJob", model_ref="m:latest"), dict(GOOD, privileged=True), dict(GOOD)]
    denials = {}
    for w in ws:
        for r in impl.admit_workload(w):
            denials[r] = denials.get(r, 0) + 1
    print("workloads: %d; admitted: %d" % (len(ws), sum(1 for w in ws if not impl.admit_workload(w))))
    labkit.table(sorted(denials.items()), ["denial reason", "count"])
    pods = [("serve", SERVE_NODE, True), ("serve", SERVE_NODE, True), ("train", SERVE_NODE, False), ("train", TRAIN_NODE, True)]
    outside = sum(1 for wl, node, _ in pods if node["labels"]["pool"] != wl)
    print("\nGPU pool isolation: %d of %d pods outside their pool" % (outside, len(pods)))
    print("secret sync: 1 ExternalSecret failing (illustrative); it later shows up as pods failing to start.")
    print("Example SLOs: serving pods outside their pool: zero; egress denies toward the weights endpoint: zero.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
