"""Scenarios for the Lesson 17 lab: tradeoff scoring, error budgets and canary gates."""
import labkit

OPTIONS = {
    "cells (many small clusters)": {"slo": 9, "blast_radius": 9, "cost": 5, "operability": 6, "change_safety": 9},
    "shared control plane": {"slo": 7, "blast_radius": 3, "cost": 9, "operability": 8, "change_safety": 4},
    "hybrid: regional cells + fleet plane": {"slo": 9, "blast_radius": 8, "cost": 6, "operability": 7, "change_safety": 8},
}
WEIGHTS = {"slo": 3, "blast_radius": 3, "cost": 1, "operability": 2, "change_safety": 3}


def show(impl, weights, title):
    labkit.heading(title)
    labkit.table([[k, v] for k, v in impl.score_options(OPTIONS, weights)], ["option", "weighted score"])


def baseline(impl):
    """Score three designs with the default weights."""
    labkit.heading("Criteria and weights")
    labkit.table([[k, v] for k, v in WEIGHTS.items()], ["criterion", "weight"])
    labkit.table([[o] + [s.get(c, 0) for c in WEIGHTS] for o, s in OPTIONS.items()], ["option"] + list(WEIGHTS))
    show(impl, WEIGHTS, "Baseline: ranking")


def drill(impl):
    """Break it: change the weights, exhaust the error budget, and pass a canary on success rate alone."""
    cost_heavy = {"slo": 1, "blast_radius": 1, "cost": 5, "operability": 3, "change_safety": 1}
    show(impl, cost_heavy, "Drill A: cost and operability weighted heavily")
    print("The ranking changes with the weights. State your weights and assumptions when you defend a design.")

    labkit.heading("Drill B: error budget and cells")
    rows = []
    for label, cells, shared, down in (("1 cluster", 1, 0.0, 30), ("10 cells, independent failures", 10, 0.0, 30),
                                       ("10 cells, shared control plane failures", 10, 0.8, 30), ("10 cells, 60 min downtime", 10, 0.0, 60)):
        r = impl.error_budget(0.999, 28, down, cells=cells, shared_failure_fraction=shared)
        rows.append([label, r["budget_minutes"], labkit.pct(r["consumed"]), r["fleet_availability"]])
    labkit.table(rows, ["design", "budget minutes (28 d)", "budget consumed", "fleet availability"])

    labkit.heading("Drill C: canary gates")
    limits = {"max_success_drop": 0.001, "max_p99_ratio": 1.2, "max_burn": 2.0}
    base = {"success_rate": 0.9995, "p99_ms": 200}
    cases = [("healthy canary", {"success_rate": 0.9994, "p99_ms": 205}),
             ("success fine, p99 burned", {"success_rate": 0.9993, "p99_ms": 380}),
             ("success dropped", {"success_rate": 0.9960, "p99_ms": 210})]
    labkit.table([[n, c["success_rate"], c["p99_ms"], impl.canary_gate(c, base, limits)["promote"], ", ".join(impl.canary_gate(c, base, limits)["reasons"]) or "-"] for n, c in cases],
                 ["canary", "success", "p99 ms", "promote", "reasons"])
    print("\nA canary that passes on success rate alone can still burn p99 latency.")


def security(impl):
    """Hardening: blast radius as a security criterion."""
    labkit.heading("Security: blast radius in the tradeoff")
    weights = dict(WEIGHTS, blast_radius=6)
    show(impl, weights, "Ranking with blast radius weighted for security")
    print("\nA shared control plane means one compromised controller, policy or credential can reach every tenant.")
    print("Cells limit blast radius for security as well as availability, at the cost of more control planes to patch.")


def sre(impl):
    """SRE check: SLOs as the tie-breaker."""
    labkit.heading("SRE: using SLOs in a tradeoff")
    rows = []
    for slo in (0.99, 0.999, 0.9995, 0.9999):
        r = impl.error_budget(slo, 28, 0)
        rows.append([labkit.pct(slo, 2), r["budget_minutes"]])
    labkit.table(rows, ["SLO (28 days)", "error budget minutes"])
    print("\nEach extra nine cuts the budget by about 10x and usually costs more redundancy.")
    print("Pick the SLO from what users need, then choose the design that meets it with the least cost and risk.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
