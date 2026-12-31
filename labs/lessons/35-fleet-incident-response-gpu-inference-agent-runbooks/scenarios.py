"""Scenarios for the Lesson 35 lab: alert grouping, remediation budgets and incident timing."""
import labkit


def storm():
    alerts = [{"name": "CellATTFTBurn", "cell": "cell-a", "level": "cell"}]
    alerts += [{"name": "NodeNotReady-%02d" % i, "cell": "cell-a", "level": "node"} for i in range(12)]
    alerts += [{"name": "InferencePodCrash-%02d" % i, "cell": "cell-a", "level": "pod"} for i in range(30)]
    alerts += [{"name": "GPUXID-cell-b-%02d" % i, "cell": "cell-b", "level": "node"} for i in range(2)]
    return alerts


def baseline(impl):
    """Group a cell outage."""
    alerts = storm()
    g = impl.group_alerts(alerts)
    labkit.heading("Baseline: %d alerts during a cell-a outage" % len(alerts))
    labkit.table([[c, len(v["notify"]), ", ".join(v["notify"][:4]) + (" ..." if len(v["notify"]) > 4 else ""), len(v["inhibited"])] for c, v in sorted(g.items())],
                 ["cell", "pages", "notified", "inhibited"])
    print("One cell-level page replaces dozens of node and pod pages.")


def drill(impl):
    """Break it: no grouping, phantom XID remediation, and slow acknowledgement."""
    alerts = storm()
    labkit.heading("Drill A: no grouping or inhibition")
    print("pages without grouping: %d" % len(alerts))
    g = impl.group_alerts(alerts)
    print("pages with grouping and inhibition: %d" % sum(len(v["notify"]) for v in g.values()))

    labkit.heading("Drill B: exporter bug reports phantom XIDs on 35 of 100 nodes")
    cands = ["node-%02d" % i for i in range(35)]
    rows = []
    for label, frac in (("no budget", 1.0), ("10% budget", 0.1)):
        r = impl.remediation_budget(100, 0, cands, frac)
        rows.append([label, len(r["cordon"]), len(r["skipped"]), r["frozen"]])
    labkit.table(rows, ["remediation", "cordoned", "skipped", "frozen and page"])
    print("A budget stops automated remediation from removing a third of the cell on a bad signal.")

    labkit.heading("Drill C: incident timelines")
    rows = []
    for label, inc in (("good response", {"breach": 0, "page": 2, "ack": 5, "mitigated": 20}),
                       ("alert storm delays ack", {"breach": 0, "page": 2, "ack": 25, "mitigated": 70}),
                       ("late detection", {"breach": 0, "page": 18, "ack": 22, "mitigated": 60})):
        t = impl.incident_timing(inc)
        rows.append([label, t["detect"], t["ack"], t["mitigate"], t["total"]])
    labkit.table(rows, ["incident", "detect min", "ack min", "mitigate min", "total min"])


def security(impl):
    """Hardening: incident tooling and remediation permissions."""
    labkit.heading("Security: incident response")
    rows = [("remediation controller", "cordon and drain only, scoped", "ok"),
            ("remediation controller", "cluster-admin", "REVIEW"),
            ("break-glass access", "time-bound, audited", "ok"),
            ("break-glass access", "shared permanent admin", "REVIEW"),
            ("incident channel", "no secrets or customer prompts pasted", "ok"),
            ("alert routes", "authenticated receivers", "ok")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: response times and page actionability."""
    labkit.heading("SRE: SLIs from the lesson")
    t = impl.incident_timing({"breach": 0, "page": 2, "ack": 5, "mitigated": 20})
    labkit.table([[k, v] for k, v in t.items()], ["measure", "minutes"])
    print("page actionability: %s (34 of 80 pages led to an action)" % labkit.pct(34 / 80))
    print("alert delivery failures this week: 0")
    print("Example SLOs: detect within 5 min for SEV1; acknowledge within 5 min; page actionability at least 50%.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
