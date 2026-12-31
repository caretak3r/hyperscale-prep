"""Scenarios for the Lesson 10 lab: mesh mTLS, authorization and certificate rotation."""
import labkit

FE = "spiffe://cluster.local/ns/app/sa/frontend"
DBG = "spiffe://cluster.local/ns/app/sa/debug"
GW = "spiffe://cluster.local/ns/edge/sa/ingress-gateway"
CLIENTS = [
    {"name": "frontend", "principal": FE, "mtls": True, "meshed": True},
    {"name": "ingress-gateway", "principal": GW, "mtls": True, "meshed": True},
    {"name": "debug", "principal": DBG, "mtls": True, "meshed": True},
    {"name": "legacy-cronjob", "principal": None, "mtls": False, "meshed": False},
]


def run(impl, mode, policies, title):
    labkit.heading(title)
    rows = []
    for c in CLIENTS:
        t = impl.mtls_accept(mode, c["mtls"], c["meshed"])
        z = impl.authz_decision(c["principal"] if c["mtls"] else None, policies, "models") if t == "ACCEPT" else "-"
        final = "503" if t == "REJECT" else ("200" if z == "ALLOW" else "403")
        rows.append([c["name"], "mTLS" if c["mtls"] else "plaintext", t, z, final])
    labkit.table(rows, ["client", "connection", "mTLS check", "authz", "result"])
    return rows


def baseline(impl):
    """PERMISSIVE mode without authorization policies."""
    run(impl, "PERMISSIVE", [], "Baseline: PERMISSIVE, no AuthorizationPolicy")
    print("\nEverything is accepted, including plaintext from the legacy cronjob and any meshed identity.")


def drill(impl):
    """Break it: switch to STRICT, then add authorization."""
    run(impl, "STRICT", [], "Drill A: STRICT without AuthorizationPolicy")
    print("\nThe legacy cronjob now gets 503. Any meshed identity, including debug, still gets 200.")
    pol = [{"ns": "models", "allow": [FE, GW]}]
    rows = run(impl, "STRICT", pol, "Drill B: STRICT with AuthorizationPolicy allowing frontend and gateway")
    print("\nNow debug gets 403: mTLS proved its identity, and authorization rejected it.")
    labkit.heading("Drill C: certificate rotation fails on the frontend sidecar")
    rows = []
    for now in (0, 1800, 2900, 3500, 3700):
        rows.append([now, impl.cert_status(now, 0, 3600)])
    labkit.table(rows, ["seconds since issue", "certificate status"])
    print("\nIf SDS rotation fails at 80% of the lifetime, the certificate still works until expiry, which is your window to alert.")


def security(impl):
    """Hardening: STRICT plus identity-based authorization, and who can edit mesh policy."""
    pol = [{"ns": "models", "allow": [FE, GW]}]
    rows = run(impl, "STRICT", pol, "Security: model-serving namespace with STRICT and default-deny authorization")
    ok = all(r[4] != "200" for r in rows if r[0] in ("debug", "legacy-cronjob"))
    print("\nunauthorized clients kept out: %s" % ("yes" if ok else "no"))
    print()
    rbac = [("platform-team", "edit PeerAuthentication, AuthorizationPolicy", "ok"), ("app-team", "edit PeerAuthentication", "REVIEW"), ("ci-deployer", "edit AuthorizationPolicy in models", "REVIEW")]
    labkit.table(rbac, ["subject", "permission", "verdict"])
    print("Also protect the mesh CA like a KMS, keep Envoy admin ports unreachable cluster-wide, and pair mesh authz with NetworkPolicy.")


def sre(impl):
    """SRE check: request success at the mesh and certificate rotation."""
    labkit.heading("SRE: SLIs from the lesson")
    pol = [{"ns": "models", "allow": [FE, GW]}]
    for mode, policies in (("PERMISSIVE", []), ("STRICT", []), ("STRICT", pol)):
        ok = 0
        total = 0
        for c in CLIENTS[:2]:  # legitimate clients only
            total += 1
            t = impl.mtls_accept(mode, c["mtls"], c["meshed"])
            if t == "ACCEPT" and impl.authz_decision(c["principal"], policies, "models") == "ALLOW":
                ok += 1
        print("%s%s: legitimate client success %s" % (mode, " + authz" if policies else "", labkit.pct(ok / total)))
    states = [impl.cert_status(t, 0, 3600) for t in range(0, 3600, 60)]
    print("\ncertificate checks over one lifetime: ok %d, rotation_overdue %d" % (states.count("ok"), states.count("rotation_overdue")))
    print("Example SLOs: mesh request success 99.9% for legitimate clients; no workload certificate reaches expiry.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
