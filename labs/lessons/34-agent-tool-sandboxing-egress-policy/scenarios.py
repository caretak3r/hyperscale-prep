"""Scenarios for the Lesson 34 lab: egress policy, sandbox audit and idempotent tools."""
import labkit

POLICY = {"allowed_hosts": ["api.internal", "tools.internal"], "proxy_required": True,
          "dns_allowed_hosts": ["egress-proxy.internal"], "metadata_ips": ["169.254.169.254", "fd00:ec2::254"]}

REQUESTS = [
    ("tool call through proxy", {"kind": "https", "host": "tools.internal", "via_proxy": True}),
    ("tool call direct", {"kind": "https", "host": "tools.internal", "via_proxy": False}),
    ("paste site through proxy", {"kind": "https", "host": "pastebin.example", "via_proxy": True}),
    ("metadata endpoint", {"kind": "tcp", "host": "169.254.169.254", "via_proxy": False}),
    ("DNS for proxy", {"kind": "dns", "host": "egress-proxy.internal"}),
    ("DNS for attacker domain", {"kind": "dns", "host": "c2VjcmV0.exfil.example"}),
]


def show(impl, policy, title):
    labkit.heading(title)
    rows = []
    for label, req in REQUESTS:
        r = impl.egress_decision(req, policy)
        rows.append([label, req["kind"], req["host"], r["decision"], r["reason"]])
    labkit.table(rows, ["request", "kind", "host", "decision", "reason"])


def baseline(impl):
    """Hardened egress policy."""
    show(impl, POLICY, "Baseline: default-deny egress through a proxy")


def drill(impl):
    """Break it: permissive defaults, open DNS, and retried side effects."""
    loose = dict(POLICY, proxy_required=False, allowed_hosts=POLICY["allowed_hosts"] + ["pastebin.example"],
                 dns_allowed_hosts=["egress-proxy.internal", "evil.example", "c2VjcmV0.exfil.example"])
    show(impl, loose, "Drill A: managed default with public internet and open DNS")
    print("Data can leave in DNS labels of attacker-controlled domains even when HTTP egress is filtered.")

    labkit.heading("Drill B: sandbox spec audit")
    good = {"automount_service_account_token": False, "metadata_reachable": False, "run_as_root": False, "privileged": False,
            "read_only_root_fs": True, "runtime": "gvisor"}
    hand = {"automount_service_account_token": True, "metadata_reachable": True, "run_as_root": True, "privileged": False,
            "read_only_root_fs": False, "runtime": "runc"}
    labkit.table([["hardened template", "; ".join(impl.sandbox_findings(good)) or "none"],
                  ["hand-written Sandbox", "; ".join(impl.sandbox_findings(hand))]], ["spec", "findings"])

    labkit.heading("Drill C: agent retries a refund after a timeout")
    ledger = {}
    calls = [{"tool": "refund", "idempotency_key": "order-42-refund", "side_effect": True},
             {"tool": "refund", "idempotency_key": "order-42-refund", "side_effect": True},
             {"tool": "lookup_order", "idempotency_key": None, "side_effect": False}]
    labkit.table([[c["tool"], c["idempotency_key"] or "-", r["status"], r["result"]] for c, r in zip(calls, impl.execute_tool(calls, ledger))],
                 ["tool", "idempotency key", "status", "result"])
    naive = [{"tool": "refund", "idempotency_key": None, "side_effect": True}] * 2
    labkit.table([[c["tool"], r["status"]] for c, r in zip(naive, impl.execute_tool(naive, {}))], ["retry without key", "status"])
    print("Without keys the gateway can't tell a retry from a new refund, so it rejects side effects that lack a key.")


def security(impl):
    """Hardening: summary of sandbox controls."""
    labkit.heading("Security: sandbox hardening checklist")
    rows = [("egress", "default deny, proxy only, DNS allowlist", "ok"),
            ("metadata", "blocked, IMDSv2 hop limit 1", "ok"),
            ("service account token", "automount disabled", "ok"),
            ("runtime", "gVisor or Kata", "ok"),
            ("filesystem", "read-only root, ephemeral workspace", "ok"),
            ("side effects", "idempotency keys required", "ok")]
    labkit.table(rows, ["control", "hardened setting", "target"])


def sre(impl):
    """SRE check: sandbox startup, warm pool and egress proxy."""
    labkit.heading("SRE: SLIs from the lesson (illustrative values)")
    rows = [("sandbox claim startup latency p95", "180 ms", "warm pool hit"),
            ("sandbox creation latency p95", "2.4 s", "cold start"),
            ("warm pool ready sandboxes", "12", "zero means next claim is cold"),
            ("egress proxy upstream latency p99", "45 ms", ""),
            ("egress proxy 5xx ratio", "0.02%", "")]
    labkit.table(rows, ["SLI", "value", "note"])
    print("Example SLOs: warm claim startup p95 below 500 ms; warm pool ready sandboxes at least 5; egress proxy availability 99.9%.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
