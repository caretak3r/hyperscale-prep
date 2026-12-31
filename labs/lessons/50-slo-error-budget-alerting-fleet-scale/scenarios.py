"""Scenarios for the Lesson 50 lab: error budgets, burn-rate alerts and grouping."""
import labkit

RULES = [{"name": "page_fast", "long": "1h", "short": "5m", "threshold": 14.4},
         {"name": "page_medium", "long": "6h", "short": "30m", "threshold": 6},
         {"name": "ticket_slow", "long": "3d", "short": "6h", "threshold": 1}]


def baseline(impl):
    """Budget and burn rate."""
    labkit.heading("Baseline: 99.9% SLO over 1,000,000 requests")
    rows = []
    for failed in (200, 500, 1000, 3000):
        r = impl.error_budget(0.999, 1000000, failed)
        rows.append([failed, r["budget_events"], labkit.pct(r["consumed_fraction"]), labkit.pct(r["remaining_fraction"]), r["burn_rate"]])
    labkit.table(rows, ["failed", "budget events", "consumed", "remaining", "burn rate"])


def drill(impl):
    """Break it: fast burn, recovery, missing data, and alert storms."""
    labkit.heading("Drill A: burn-rate windows")
    cases = [("healthy", {"1h": 0.4, "5m": 0.3, "6h": 0.5, "30m": 0.4, "3d": 0.6, "6h_": 0}),
             ("fast burn now", {"1h": 18, "5m": 22, "6h": 4, "30m": 20, "3d": 1.2, "6h_": 0}),
             ("recovered 10 min ago", {"1h": 16, "5m": 0.2, "6h": 3, "30m": 0.3, "3d": 1.1, "6h_": 0}),
             ("slow sustained burn", {"1h": 1.5, "5m": 1.4, "6h": 1.6, "30m": 1.5, "3d": 1.8, "6h_": 0}),
             ("metrics missing", {"1h": None, "5m": None, "6h": None, "30m": None, "3d": None})]
    rows = []
    for label, w in cases:
        w = {k: v for k, v in w.items() if k != "6h_"}
        if label == "slow sustained burn":
            w["6h"] = 1.6
        rows.append([label, ", ".join(impl.multiwindow_alert(w, RULES)) or "none"])
    labkit.table(rows, ["case", "firing"])
    print("The short window clears the fast-burn alert after recovery, and missing data fires its own alert.")

    labkit.heading("Drill B: regional blip, 300 alerts")
    alerts = []
    for i in range(300):
        alerts.append({"alertname": "TTFTBurn" if i % 3 else "InferenceErrors", "service": "inference", "region": "us-east",
                       "cluster": "c%d" % (i % 20), "pod": "pod-%d" % i})
    rows = []
    for label, g in (("group by alertname, cluster, pod", ["alertname", "cluster", "pod"]),
                     ("group by alertname, cluster", ["alertname", "cluster"]),
                     ("group by alertname, service, region", ["alertname", "service", "region"])):
        rows.append([label, impl.group_pages(alerts, g)])
    labkit.table(rows, ["grouping", "notifications"])


def security(impl):
    """Hardening: alerting pipeline."""
    labkit.heading("Security: alerting")
    rows = [("alert routes", "authenticated receivers", "ok"),
            ("silences", "audited, expiring", "ok"),
            ("silences", "permanent broad silences", "REVIEW"),
            ("alert labels", "no sensitive data", "ok"),
            ("paging credentials", "rotated, scoped", "ok")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: budget remaining and alert quality."""
    labkit.heading("SRE: SLIs from the lesson")
    r = impl.error_budget(0.999, 5000000, 3200)
    print("error budget remaining: %s; burn rate %.2f" % (labkit.pct(r["remaining_fraction"]), r["burn_rate"]))
    print("pages this week: 40; actionable: 26 (%s)" % labkit.pct(26 / 40))
    print("Example SLOs: 99.9% availability; page on fast burn (14.4x over 1 h and 5 m); actionable pages at least 50%.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
