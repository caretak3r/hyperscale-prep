"""Scenarios for the Lesson 59 lab: managed settings, sandbox enforcement and credentials."""
import labkit

ORDER = ["server", "mdm", "file"]


def show(r):
    if not r["ok"]:
        return "sessions refuse to start: " + r["error"]
    return "; ".join("%s=%s (from %s)" % (k, r["effective"][k], r["origin"][k]) for k in sorted(r["effective"]))


def baseline(impl):
    """Policy from MDM."""
    labkit.heading("Baseline: MDM sets sandbox policy, file sets defaults")
    src = {"mdm": {"valid": True, "settings": {"sandbox_enabled": True, "fail_if_unavailable": True}},
           "file": {"valid": True, "settings": {"sandbox_enabled": True, "model": "default"}}}
    print(show(impl.resolve_settings(src, ORDER)))


def drill(impl):
    """Break it: malformed settings, shadowed policy, sandbox unavailable, broad credentials."""
    labkit.heading("Drill A: managed settings sources")
    cases = [("normal", {"mdm": {"valid": True, "settings": {"sandbox_enabled": True, "fail_if_unavailable": True}},
                         "file": {"valid": True, "settings": {"sandbox_enabled": True}}}),
             ("malformed MDM drop-in", {"mdm": {"valid": False, "settings": {}}, "file": {"valid": True, "settings": {"sandbox_enabled": True}}}),
             ("server-managed shadows MDM", {"server": {"valid": True, "settings": {"sandbox_enabled": False}},
                                             "mdm": {"valid": True, "settings": {"sandbox_enabled": True, "fail_if_unavailable": True}}})]
    for label, src in cases:
        print("%-28s %s" % (label, show(impl.resolve_settings(src, ORDER))))

    labkit.heading("Drill B: sandbox inside a runner container where bubblewrap cannot start")
    rows = []
    for label, avail, st in [("laptop, sandbox starts", True, {"sandbox_enabled": True, "fail_if_unavailable": True}),
                             ("runner pod, fail_if_unavailable false", False, {"sandbox_enabled": True, "fail_if_unavailable": False}),
                             ("runner pod, fail_if_unavailable true", False, {"sandbox_enabled": True, "fail_if_unavailable": True}),
                             ("sandbox disabled by shadowed policy", False, {"sandbox_enabled": False})]:
        r = impl.sandbox_check(avail, st)
        rows.append([label, "yes" if r["runs"] else "no", "yes" if r["sandboxed"] else "no", r["reason"]])
    labkit.table(rows, ["case", "commands run", "sandboxed", "reason"])

    labkit.heading("Drill C: session credentials")
    sessions = [{"id": "s-payments-1", "repo": "payments", "credentials": [{"repo": "payments", "ttl_minutes": 30, "kind": "installation"}]},
                {"id": "s-payments-2", "repo": "payments", "credentials": [{"repo": "*", "ttl_minutes": 60, "kind": "pat"}]},
                {"id": "s-web-1", "repo": "web", "credentials": [{"repo": "web", "ttl_minutes": 525600, "kind": "pat"}]},
                {"id": "s-web-2", "repo": "web", "credentials": [{"repo": "infra", "ttl_minutes": 30, "kind": "installation"}]},
                {"id": "s-infra-1", "repo": "infra", "credentials": []}]
    r = impl.credential_scope(sessions)
    labkit.table([[s["id"], s["repo"], "; ".join(r["violations"].get(s["id"], [])) or "compliant"] for s in sessions], ["session", "repo", "verdict"])
    print("credential scope SLI: %s of sessions compliant (must be 100%%)" % labkit.pct(r["compliant_fraction"]))


def security(impl):
    """Hardening: coding agent fleet."""
    labkit.heading("Security: coding agents")
    rows = [("managed settings", "validated in CI before rollout", "ok"),
            ("managed settings", "pushed by MDM without validation", "REVIEW"),
            ("sandbox", "fail closed when unavailable", "ok"),
            ("bypass flags", "disabled by managed policy", "ok"),
            ("credentials", "per-repo, short-lived, from a broker", "ok"),
            ("agent changes", "PRs attributed and audited", "ok")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: coding agent SLIs."""
    labkit.heading("SRE: SLIs from the lesson")
    print("model gateway: 5xx 0.12%; budget 429s 2.4% (expected); capacity 429s 0.05% (SLO violation)")
    lat = [3, 4, 4, 5, 6, 7, 9, 12, 20]
    print("session start p50 %d s, p95 %d s" % (labkit.percentile(lat, 50), labkit.percentile(lat, 95)))
    print("credential scope: 100% required")
    print("agent-authored PRs passing CI: 412 of 500 (%s); reverted within 7 days: 9" % labkit.pct(412 / 500))
    print("Example SLOs: separate budget and capacity 429s; 100% of sessions with per-repo short-lived credentials.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
