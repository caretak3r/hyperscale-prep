"""Scenarios for the Lesson 68 lab: locked gates, skew and waves."""
import labkit

GATES = {"ImageVolume": {"locked_from": 36, "default": True},
         "MutatingAdmissionPolicy": {"locked_from": 36, "default": True},
         "HPAConfigurableTolerance": {"locked_from": 37, "default": True}}


def baseline(impl):
    """Healthy upgrade checks."""
    labkit.heading("Baseline: components on 1.37 without explicit locked flags")
    comps = [{"name": "kcm-prod-01", "version": 37, "flags": {}}, {"name": "kubelet-prod-01", "version": 36, "flags": {}}]
    r = impl.locked_gates(comps, GATES)
    print("failing: %s" % (", ".join(r["failing"]) or "none"))
    s = impl.skew_check(37, [{"name": "kubelet-prod-01", "kind": "kubelet", "minor": 36}, {"name": "kcm-prod-01", "kind": "controller-manager", "minor": 37}])
    print("skew violations: %s" % (", ".join(s["violations"]) or "none"))


def drill(impl):
    """Break it: forgotten flags, skew, slow waves."""
    labkit.heading("Drill A: forgotten feature-gate flags after upgrade")
    comps = [{"name": "kcm-inf-03", "version": 37, "flags": {"HPAConfigurableTolerance": False}},
             {"name": "kubelet-inf-03", "version": 37, "flags": {"HPAConfigurableTolerance": False}},
             {"name": "apiserver-train-02", "version": 36, "flags": {"ImageVolume": False}},
             {"name": "kcm-train-02", "version": 36, "flags": {"HPAConfigurableTolerance": False}},
             {"name": "kubelet-agent-01", "version": 37, "flags": {"ImageVolume": True}}]
    r = impl.locked_gates(comps, GATES)
    labkit.table([[c["name"], "1.%d" % c["version"], ", ".join("%s=%s" % kv for kv in c["flags"].items()) or "-",
                   "; ".join(r["reasons"].get(c["name"], [])) or "starts"] for c in comps], ["component", "version", "flags", "result"])
    print("kcm-train-02 still runs on 1.36, where HPAConfigurableTolerance is not locked yet; it will fail on the upgrade to 1.37.")

    labkit.heading("Drill B: version skew with apiserver 1.37")
    comps = [{"name": "kubelet-a", "kind": "kubelet", "minor": 37}, {"name": "kubelet-b", "kind": "kubelet", "minor": 34},
             {"name": "kubelet-c", "kind": "kubelet", "minor": 33}, {"name": "kubelet-d", "kind": "kubelet", "minor": 38},
             {"name": "scheduler-a", "kind": "scheduler", "minor": 36}, {"name": "kcm-a", "kind": "controller-manager", "minor": 35},
             {"name": "kubectl-laptop", "kind": "kubectl", "minor": 35}]
    s = impl.skew_check(37, comps)
    labkit.table([[c["name"], c["kind"], "1.%d" % c["minor"], s["details"].get(c["name"], "ok")] for c in comps], ["component", "kind", "version", "skew"])

    labkit.heading("Drill C: upgrade waves for 120 clusters")
    rows = []
    for label, waves, dpw, bake, eol in [("1, 2, 5, 10, 25, rest; 2 days per wave, 3 bake", [1, 2, 5, 10, 25, "rest"], 2, 3, 60),
                                         ("2, 6, 16, 36, 60; 2 days per wave, 3 bake", [2, 6, 16, 36, 60], 2, 3, 60),
                                         ("1, 2, 5, 10, 25, rest; 5 days per wave, 7 bake", [1, 2, 5, 10, 25, "rest"], 5, 7, 60),
                                         ("one cluster at a time", [1] * 120, 1, 0, 60)]:
        p = impl.plan_waves(120, waves, dpw, bake, eol)
        rows.append([label, len(p["plan"]), p["total_days"], p["margin_days"], "yes" if p["fits"] else "no"])
    labkit.table(rows, ["plan", "waves", "total days", "margin to EOL (days)", "fits 60 days"])


def security(impl):
    """Hardening: admission and checkpoints."""
    labkit.heading("Security: 1.36-1.37 features")
    rows = [("MutatingAdmissionPolicy", "restrict who can write admissionregistration.k8s.io objects", "ok"),
            ("image volumes", "digest-pinned references, signature verification reads volumes", "ok"),
            ("checkpoint archives", "treat as sensitive memory dumps, encrypt and restrict", "ok"),
            ("checkpoint restore", "restore only trusted checkpoints", "ok"),
            ("ingress-nginx", "retired, migrate to Gateway API", "ok"),
            ("ingress-nginx", "still serving inference traffic", "REVIEW")]
    labkit.table(rows, ["area", "control", "verdict"])


def sre(impl):
    """SRE check: image volumes and admission."""
    labkit.heading("SRE: SLIs from the lesson")
    print("image volume mounts: 3 errors of 4,000 requested (%s)" % labkit.pct(3 / 4000))
    print("MutatingAdmissionPolicy checks: 2 errors of 120,000; p99 check duration 1.8 ms")
    print("clusters upgraded before EOL: plan from Drill C")
    print("Cold start shifts from model download to image pull, so track pull time too.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
