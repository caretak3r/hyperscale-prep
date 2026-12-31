"""Scenarios for the Lesson 11 lab: Pod Security, RBAC and admission webhook behavior."""
import labkit

HARDENED = {"name": "server", "privileged": False, "allowPrivilegeEscalation": False, "runAsNonRoot": True,
            "capabilities_add": [], "capabilities_drop": ["ALL"], "seccompProfile": "RuntimeDefault", "readOnlyRootFilesystem": True}
PODS = {
    "inference-api": {"containers": [dict(HARDENED)]},
    "legacy-app": {"containers": [dict(HARDENED, name="legacy", runAsNonRoot=False, readOnlyRootFilesystem=False)]},
    "debug-shell": {"hostNetwork": True, "hostPath_volumes": ["/var/run"], "containers": [{"name": "debug", "privileged": True}]},
    "gpu-server": {"containers": [dict(HARDENED, name="vllm")]},
}
ROLES = [
    {"name": "ci-deployer", "rules": [{"apiGroups": ["apps"], "resources": ["deployments"], "verbs": ["get", "update", "patch"]},
                                      {"apiGroups": ["rbac.authorization.k8s.io"], "resources": ["clusterrolebindings"], "verbs": ["create"]}]},
    {"name": "developer-readonly", "rules": [{"apiGroups": [""], "resources": ["pods", "services"], "verbs": ["get", "list", "watch"]}]},
    {"name": "support-admin", "rules": [{"apiGroups": ["*"], "resources": ["*"], "verbs": ["*"]}]},
    {"name": "secret-reader", "rules": [{"apiGroups": [""], "resources": ["secrets"], "verbs": ["get", "list"]}]},
]


def baseline(impl):
    """Check pods against restricted Pod Security."""
    labkit.heading("Baseline: restricted Pod Security checks")
    rows = []
    for name, pod in PODS.items():
        v = impl.pss_restricted_violations(pod)
        rows.append([name, len(v), "; ".join(v) or "-"])
    labkit.table(rows, ["pod", "violations", "details"])
    print("\nGPU serving does not need privileged mode: the device plugin mounts the GPU for a restricted pod.")


def drill(impl):
    """Break it: webhook outage under Fail and Ignore, and a CI role that can escalate."""
    labkit.heading("Drill A: policy webhook goes down")
    rows = []
    for up in (True, False):
        for fp in ("Fail", "Ignore"):
            for allows, label in ((True, "compliant pod"), (False, "privileged pod")):
                r = impl.webhook_outcome(up, fp, allows)
                rows.append(["up" if up else "down", fp, label, r["admitted"], r["checked"]])
    labkit.table(rows, ["webhook", "failurePolicy", "request", "admitted", "policy checked"])
    print("\nWith Ignore and the webhook down, the privileged pod is admitted without being checked.")
    print("With Fail and the webhook down, every deploy is rejected, including compliant ones.")
    labkit.heading("Drill B: RBAC audit")
    labkit.table([[r["name"], "; ".join(impl.rbac_risks(r)) or "-"] for r in ROLES], ["role", "findings"])


def security(impl):
    """Hardening: least privilege and protecting the protectors."""
    labkit.heading("Security: RBAC findings and fixes")
    rows = []
    for r in ROLES:
        f = impl.rbac_risks(r)
        fix = "-"
        if "rbac write" in f:
            fix = "remove RBAC write; grant roles explicitly"
        elif "wildcard" in f:
            fix = "replace with named resources and verbs"
        elif "secrets read" in f:
            fix = "scope to named secrets or remove"
        rows.append([r["name"], "; ".join(f) or "-", fix])
    labkit.table(rows, ["role", "findings", "suggested fix"])
    print("\nProtect the protectors: restrict who can edit webhook configurations, ClusterRoles and Pod Security labels on namespaces.")
    print("Audit secret reads at RequestResponse level and send them to the SIEM.")


def sre(impl):
    """SRE check: webhook latency, errors and fail-open events."""
    labkit.heading("SRE: SLIs from the lesson")
    data = [("pod-security-policy-engine", 18, 12000, 3, 0), ("image-verify", 140, 11800, 40, 0), ("legacy-audit-webhook", 25, 9000, 0, 27)]
    rows = []
    for name, p99, calls, errors, ignored in data:
        rows.append([name, p99, calls, errors, ignored, "REVIEW" if p99 > 100 or ignored else "ok"])
    labkit.table(rows, ["webhook", "p99 ms", "calls", "calling_webhook_error", "failed open (Ignore)", "verdict"])
    print("\nExample SLOs: webhook p99 under 100 ms; zero fail-open admissions. Values here are illustrative.")
    print("Lost audit events (apiserver_audit_error_total) mean lost evidence; alert on them.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
