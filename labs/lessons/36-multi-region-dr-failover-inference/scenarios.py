"""Scenarios for the Lesson 36 lab: readiness gates, headroom and failover RTO."""
import labkit

REL = {"digest": "sha256:release-42", "bundle_digest": "bundle-7", "ttft_slo_ms": 1000}


def show_ready(impl, label, s):
    r = impl.survivor_ready(s, REL)
    return [label, s["warm_digest"] or "-", s["bundle_digest"], s["synthetic_ttft_p99_ms"], "ready" if r["ready"] else "NOT READY: " + "; ".join(r["reasons"])]


def baseline(impl):
    """A preheated survivor."""
    labkit.heading("Baseline: survivor readiness")
    s = {"warm_digest": "sha256:release-42", "bundle_digest": "bundle-7", "synthetic_ttft_p99_ms": 650, "pods_ready": 16}
    labkit.table([show_ready(impl, "preheated survivor", s)], ["survivor", "warm digest", "bundle", "synthetic TTFT p99", "gate"])
    p = impl.shift_plan(200, 80, 90)
    print("headroom: spare %d, shift %d of 90, shed %d, full: %s" % (p["spare"], p["shifted"], p["shed"], p["full"]))


def drill(impl):
    """Break it: cold survivor, missing bundle, no headroom, and RTO measured too early."""
    labkit.heading("Drill A: readiness gate")
    rows = [
        show_ready(impl, "cold weights", {"warm_digest": None, "bundle_digest": "bundle-7", "synthetic_ttft_p99_ms": 30000, "pods_ready": 16}),
        show_ready(impl, "bundle lagging", {"warm_digest": "sha256:release-42", "bundle_digest": "bundle-6", "synthetic_ttft_p99_ms": 700, "pods_ready": 16}),
        show_ready(impl, "pods running, SLO missed", {"warm_digest": "sha256:release-42", "bundle_digest": "bundle-7", "synthetic_ttft_p99_ms": 1800, "pods_ready": 16}),
    ]
    labkit.table(rows, ["survivor", "warm digest", "bundle", "synthetic TTFT p99", "gate"])

    labkit.heading("Drill B: survivor headroom")
    rows = []
    for label, cap, load, failed in (("active-active with reserve", 200, 80, 90), ("survivor already busy", 200, 150, 90), ("no DR reserve", 120, 110, 90)):
        p = impl.shift_plan(cap, load, failed)
        rows.append([label, cap, load, p["spare"], p["shifted"], p["shed"]])
    labkit.table(rows, ["case", "capacity", "load", "spare", "shifted", "shed or brownout"])

    labkit.heading("Drill C: traffic shifted in 90 s, SLO restored later")
    tl = [{"t_min": 0, "shifted": False, "slo_met": False}, {"t_min": 1.5, "shifted": True, "slo_met": False}]
    tl += [{"t_min": t, "shifted": True, "slo_met": t >= 60} for t in (5, 15, 30, 45, 60, 65, 70)]
    r = impl.failover_rto(tl)
    print("shift complete: %.1f min; RTO to SLO: %s min; failback allowed: %s" % (r["shift_complete_min"], r["rto_min"], r["failback_allowed"]))
    flap = tl[:-1] + [{"t_min": 75, "shifted": True, "slo_met": False}]
    print("with a late SLO miss, failback allowed: %s" % impl.failover_rto(flap)["failback_allowed"])
    print("Measuring RTO to traffic shift reports 1.5 min; users waited about an hour.")


def security(impl):
    """Hardening: cross-region replication and failover controls."""
    labkit.heading("Security: multi-region DR")
    rows = [("replicated weights", "signed, digest verified in survivor", "ok"),
            ("replicated weights", "copied without verification", "REVIEW"),
            ("data residency", "regional data stays in region unless allowed", "ok"),
            ("failover authority", "audited, restricted role", "ok"),
            ("failover authority", "any operator can shift globally", "REVIEW"),
            ("cross-region links", "mTLS, private connectivity", "ok")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: RTO, survivor readiness and external probes."""
    labkit.heading("SRE: SLIs from the lesson")
    tl = [{"t_min": 0, "shifted": False, "slo_met": False}, {"t_min": 2, "shifted": True, "slo_met": True},
          {"t_min": 4, "shifted": True, "slo_met": True}, {"t_min": 6, "shifted": True, "slo_met": True}]
    r = impl.failover_rto(tl)
    print("game day with preheated survivor: RTO to SLO %s min" % r["rto_min"])
    print("survivor readiness: signed release digest warm before shift: yes")
    labkit.table([["region-1", "99.95%"], ["region-2", "99.98%"]], ["external probe", "success"])
    print("Example SLOs: failover RTO to SLO within 15 min; survivor preheated before shift; external probe success 99.9% per region.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
