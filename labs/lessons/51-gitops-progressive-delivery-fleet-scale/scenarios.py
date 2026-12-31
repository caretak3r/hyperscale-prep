"""Scenarios for the Lesson 51 lab: generators, drift and ring promotion."""
import labkit

CLUSTERS = [{"name": "prod-%02d" % i, "labels": {"env": "prod", "ring": str(1 + i % 3)}} for i in range(1, 13)]
CLUSTERS += [{"name": "stg-01", "labels": {"env": "staging", "ring": "0"}}]


def baseline(impl):
    """Generate apps for prod clusters."""
    labkit.heading("Baseline: cluster generator selecting env=prod")
    r = impl.generate_apps(CLUSTERS, {"env": "prod"})
    print("generated %d apps: %s" % (len(r["apps"]), ", ".join(r["apps"])))
    labkit.heading("Drift check on prod-01")
    desired = {"inference-deploy": {"image": "serve@sha256:aaa", "replicas": 4}, "inference-svc": {"port": 8080}}
    d = impl.detect_drift(desired, desired)
    print("in sync: %s" % d["in_sync"])


def drill(impl):
    """Break it: selector typo, manual drift, and a bad ring."""
    prev = impl.generate_apps(CLUSTERS, {"env": "prod"})["apps"]
    labkit.heading("Drill A: selector changed to env=production by mistake")
    for prune in (True, False):
        r = impl.generate_apps(CLUSTERS, {"env": "production"}, previous_apps=prev, prune=prune)
        print("prune=%s: apps %d, deleted %d, orphaned %d, mass deletion: %s" % (prune, len(r["apps"]), len(r["deleted"]), len(r["orphaned"]), r["mass_deletion"]))
    print("With pruning enabled, a selector that matches nothing deletes Applications and their workloads.")

    labkit.heading("Drill B: manual change on prod-03")
    desired = {"inference-deploy": {"image": "serve@sha256:aaa", "replicas": 4}, "inference-svc": {"port": 8080}, "network-policy": {"default": "deny"}}
    live = {"inference-deploy": {"image": "serve:latest", "replicas": 6}, "inference-svc": {"port": 8080}, "debug-pod": {"image": "busybox"}}
    d = impl.detect_drift(desired, live)
    labkit.table([["drifted", ", ".join(d["drifted"]) or "-"], ["missing", ", ".join(d["missing"]) or "-"], ["extra", ", ".join(d["extra"]) or "-"],
                  ["in sync", d["in_sync"]]], ["category", "resources"])

    labkit.heading("Drill C: promotion across rings")
    ok = {"synced": True, "healthy": True, "error_rate": 0.002, "p99_ms": 450}
    rings = ["ring-1-canary", "ring-2", "ring-3-fleet"]
    cases = [("all healthy", {"ring-1-canary": ok, "ring-2": ok, "ring-3-fleet": ok}),
             ("ring-2 error rate high", {"ring-1-canary": ok, "ring-2": dict(ok, error_rate=0.04), "ring-3-fleet": ok}),
             ("canary out of sync", {"ring-1-canary": dict(ok, synced=False), "ring-2": ok, "ring-3-fleet": ok})]
    rows = []
    for label, a in cases:
        p = impl.promote(rings, a)
        rows.append([label, ", ".join(p["deployed"]), p["halted_after"] or "-", "; ".join("%s: %s" % (k, ", ".join(v)) for k, v in p["reasons"].items()) or "-"])
    labkit.table(rows, ["case", "deployed rings", "halted after", "reasons"])


def security(impl):
    """Hardening: GitOps control plane."""
    labkit.heading("Security: GitOps")
    rows = [("Git repository", "protected branches, signed commits, reviews", "ok"),
            ("Git repository", "direct pushes to main", "REVIEW"),
            ("cluster credentials", "scoped per cluster, rotated", "ok"),
            ("ApplicationSet prune", "guard against mass deletion", "ok"),
            ("manifests", "digest-pinned images, signature verification", "ok"),
            ("Argo CD RBAC", "least privilege per team", "ok")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: sync state, promotion analysis and lead time."""
    labkit.heading("SRE: SLIs from the lesson")
    print("applications synced and healthy: 118 of 120 (%s)" % labkit.pct(118 / 120))
    print("promotion analysis runs passed: 14 of 15")
    labkit.table([["ring-1-canary", "12 min"], ["ring-2", "35 min"], ["ring-3-fleet", "80 min"]], ["ring", "merge to synced and healthy"])
    print("Example SLOs: 99% of applications synced and healthy; change lead time per ring within target.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
