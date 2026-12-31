"""Scenarios for the Lesson 39 lab: acceptance, version tuples and rollout waves."""
import labkit

GOOD = {"diagnostics_passed": True, "memory_errors": 0, "pcie_link_ok": True, "burn_in_hours": 48, "nccl_busbw_ratio": 0.97, "xid_during_burn_in": 0}

NODES = [
    ("node-new-01", GOOD),
    ("node-new-02", dict(GOOD, nccl_busbw_ratio=None, burn_in_hours=6)),
    ("node-new-03", dict(GOOD, nccl_busbw_ratio=0.62)),
    ("node-new-04", dict(GOOD, memory_errors=3)),
    ("node-new-05", dict(GOOD, xid_during_burn_in=2)),
    ("node-new-06", dict(GOOD, pcie_link_ok=False)),
]

MATRIX = [{"driver": "550.90", "fabric_manager": "550.90", "firmware": "96.00.A5", "kernel": "6.5.0"},
          {"driver": "535.183", "fabric_manager": "535.183", "firmware": "96.00.99", "kernel": "5.15.0"}]


def baseline(impl):
    """Acceptance results for new nodes."""
    labkit.heading("Baseline: acceptance and burn-in")
    rows = []
    for name, r in NODES:
        a = impl.acceptance(r)
        rows.append([name, r["burn_in_hours"], "-" if r["nccl_busbw_ratio"] is None else r["nccl_busbw_ratio"], a["verdict"], "; ".join(a["reasons"]) or "-"])
    labkit.table(rows, ["node", "burn-in h", "NCCL ratio", "verdict", "reasons"])


def drill(impl):
    """Break it: skipped fabric test, mismatched versions, and a bad rollout wave."""
    labkit.heading("Drill A: node passed single-node tests but skipped fabric burn-in")
    a = impl.acceptance(dict(GOOD, nccl_busbw_ratio=None, burn_in_hours=6))
    print("verdict: %s (%s)" % (a["verdict"], "; ".join(a["reasons"])))
    print("If incomplete nodes are admitted, bad cables and infant-mortality GPUs show up as hung training jobs in week one.")

    labkit.heading("Drill B: version tuples")
    fleet = [("wave-1", {"driver": "550.90", "fabric_manager": "550.90", "firmware": "96.00.A5", "kernel": "6.5.0"}),
             ("wave-2", {"driver": "550.90", "fabric_manager": "535.183", "firmware": "96.00.A5", "kernel": "6.5.0"}),
             ("wave-3", {"driver": "535.183", "fabric_manager": "535.183", "firmware": "96.00.99", "kernel": "6.8.0"})]
    labkit.table([[w, n["driver"], n["fabric_manager"], n["kernel"], "ok" if impl.tuple_compatible(n, MATRIX) else "INCOMPATIBLE"] for w, n in fleet],
                 ["wave", "driver", "fabric manager", "kernel", "tuple"])
    print("A fabric manager that doesn't match the driver breaks CUDA initialization across the wave.")

    labkit.heading("Drill C: driver rollout across 20 nodes, wave size 4")
    nodes = ["node-%02d" % i for i in range(20)]
    rows = []
    for w in impl.rollout_waves(nodes, 4, {2: 2}, 0.05):
        rows.append([w["wave"], ", ".join(w["nodes"]), w["unhealthy"], w["status"]])
    labkit.table(rows, ["wave", "nodes", "unhealthy", "status"])
    print("The breaker pauses the rollout at wave 2 so later waves aren't exposed to a bad release or bad signal.")


def security(impl):
    """Hardening: firmware, drivers and lifecycle automation."""
    labkit.heading("Security: fleet lifecycle")
    rows = [("firmware and drivers", "signed packages from trusted repository", "ok"),
            ("firmware and drivers", "downloaded from unverified mirror", "REVIEW"),
            ("BMC", "unique credentials, isolated management network", "ok"),
            ("BMC", "default credentials", "REVIEW"),
            ("lifecycle controller", "scoped permissions, audited", "ok"),
            ("RMA disks", "sanitized before leaving", "ok")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: lifecycle states and escape rates."""
    labkit.heading("SRE: SLIs from the lesson")
    verdicts = [impl.acceptance(r)["verdict"] for _, r in NODES]
    labkit.table([[v, verdicts.count(v)] for v in ("accept", "reject", "incomplete")], ["verdict", "nodes"])
    print("out of service: 6 of 200 GPUs (%s)" % labkit.pct(6 / 200))
    print("repeat offenders within 30 days of repair: 2 of 25 repaired nodes (%s)" % labkit.pct(2 / 25))
    print("burn-in escapes within 14 days: 1 of 40 accepted nodes (%s)" % labkit.pct(1 / 40))
    print("Example SLOs: out-of-service GPUs below 3%; burn-in escape rate below 2%.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
