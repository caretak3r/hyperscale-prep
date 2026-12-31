"""Scenarios for the Lesson 48 lab: expiry headroom, SVID rotation and trust bundles."""
import labkit


def baseline(impl):
    """Expiry headroom."""
    labkit.heading("Baseline: certificate expiry headroom at t = 40 min, SVID TTL 1 h")
    certs = [{"name": "inference-svid", "issued_at": 1800, "expires_at": 5400}, {"name": "training-svid", "issued_at": 0, "expires_at": 3600},
             {"name": "webhook-cert", "issued_at": 0, "expires_at": 86400 * 90}]
    r = impl.expiry_headroom(certs, 2400)
    labkit.table([[c["name"], r[c["name"]]["remaining"] / 60, labkit.pct(r[c["name"]]["fraction_remaining"]), r[c["name"]]["status"]] for c in certs],
                 ["certificate", "remaining min", "fraction remaining", "status"])


def show(impl, label, **kw):
    r = impl.simulate_rotation(6 * 3600, 3600, **kw)
    return [label, r["renewals"], r["failed_renewals"], r["rotations_missed"], r["failure_steps"],
            "-" if r["first_failure_s"] is None else "%.0f min" % (r["first_failure_s"] / 60)]


HEAD = ["workload", "renewals", "failed renewals", "rotations missed", "failure steps", "first failure"]


def drill(impl):
    """Break it: no reload, signing outage, and stale trust bundles."""
    labkit.heading("Drill A: 6 hours, SVID TTL 1 hour")
    labkit.table([show(impl, "reloads rotated SVIDs", reloads=True), show(impl, "reads cert once at startup", reloads=False)], HEAD)
    print("A workload that never reloads fails when its first SVID expires, about one TTL after start.")

    labkit.heading("Drill B: SPIRE server cannot sign from minute 30 to minute 180")
    labkit.table([show(impl, "signing outage", signing_outage=(1800, 3 * 3600))], HEAD)
    print("Renewals fail during the outage; SVIDs expire and mTLS connections fail across the cell.")

    labkit.heading("Drill C: CA rotation, old and new roots active")
    peers = [{"name": "cell-a-agent-1", "roots": ["root-2025", "root-2026"]}, {"name": "cell-a-agent-2", "roots": ["root-2025", "root-2026"]},
             {"name": "federated-cell-b", "roots": ["root-2025"]}, {"name": "legacy-gateway", "roots": ["root-2025"]}]
    r = impl.bundle_check(peers, ["root-2025", "root-2026"])
    labkit.table([[p["name"], ", ".join(p["roots"]), "fails for root-2026" if p["name"] in r["failing"] else "ok"] for p in peers],
                 ["peer", "bundle roots", "verification"])
    print("Peers that didn't refresh their bundle reject certificates signed by the new root: unknown authority.")


def security(impl):
    """Hardening: identity and secrets."""
    labkit.heading("Security: workload identity")
    rows = [("credentials", "short-lived SVIDs, automatic rotation", "ok"),
            ("credentials", "long-lived static tokens in Secrets", "REVIEW"),
            ("weight bucket access", "scoped per workload identity, read-only for serving", "ok"),
            ("CA keys", "KMS or HSM backed, access audited", "ok"),
            ("service account tokens", "projected, audience-bound", "ok"),
            ("service account tokens", "legacy long-lived token Secrets", "REVIEW")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: expiry headroom, issuance and token hygiene."""
    labkit.heading("SRE: SLIs from the lesson")
    certs = [{"name": "svid-%d" % i, "issued_at": 0, "expires_at": 3600} for i in range(10)]
    r = impl.expiry_headroom(certs, 3000)
    counts = {}
    for v in r.values():
        counts[v["status"]] = counts.get(v["status"], 0) + 1
    print("SVID status near end of TTL: %s" % counts)
    print("issuance success: 99.98%; legacy long-lived tokens still in use: 3%")
    print("Example SLOs: no expired serving certificates; issuance success 99.9%; legacy tokens trending to zero.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
