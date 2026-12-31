"""Scenarios for the Lesson 1 lab: a simulated 12-cell fleet."""
import random

import labkit

REGIONS = ["us-east", "us-west", "eu-west"]


def make_fleet(seed=1, n=12):
    rng = random.Random(seed)
    fleet = []
    for i in range(1, n + 1):
        nodes = rng.choice([180, 200, 240, 300])
        dead = rng.randint(0, 3)  # nodes die every day; that is normal
        fleet.append({
            "name": "cell-%02d" % i, "region": REGIONS[(i - 1) % 3],
            "zone": "abc"[(i - 1) % 3], "nodes": nodes, "nodes_ready": nodes - dead,
            "apiserver_ok": True, "probe_ok": True, "dns_ok": True, "cni_ok": True,
            "api_availability": round(0.9996 + rng.random() * 0.0004, 6),
        })
    return fleet


def show(impl, fleet, title):
    labkit.heading(title)
    rows = []
    for c in fleet:
        rows.append([c["name"], c["region"], "%d/%d" % (c["nodes_ready"], c["nodes"]),
                     c["api_availability"], impl.cell_ready(c)])
    labkit.table(rows, ["cell", "region", "nodes ready", "api availability", "ready to serve"])
    h = impl.fleet_health(fleet)
    print("\nfleet SLI (share of cells in SLO): %s" % labkit.pct(h["share_in_slo"]))
    print("cells burning: %s" % (", ".join(h["burning"]) or "none"))
    print("correlated burn across regions: %s" % ("yes" if h["correlated"] else "no"))
    return h


def baseline(impl):
    """Healthy fleet with normal daily node loss."""
    show(impl, make_fleet(), "Baseline: 12 cells, a few dead nodes each")
    print("\nNote: dead nodes lower the node-ready ratio but no cell leaves its SLO.")


def drill(impl):
    """Break it: one cell loses its probe, then a global change burns cells in several regions."""
    fleet = make_fleet()
    fleet[6]["probe_ok"] = False  # inventory still says the API server is fine
    show(impl, fleet, "Drill A: cell-07 API server healthy, synthetic probe failing")
    print("\nIf your TODO 1 ignores the probe, cell-07 shows 'ready to serve: yes' and traffic keeps going there.")

    fleet = make_fleet()
    for i in (1, 5, 9):
        fleet[i]["api_availability"] = 0.995
    h = show(impl, fleet, "Drill B: a bad admission policy rolled to three regions")
    if h["correlated"]:
        print("\nAction: correlated burn across regions means freeze and roll back the global change.")
    else:
        print("\nYour TODO 2 did not flag this as correlated; check the region logic.")

    labkit.heading("Drill C: upgrade waves")
    for label, bad in (("healthy upgrade", []), ("cell-02 fails after upgrade", ["cell-02"])):
        plan = impl.plan_waves(fleet, unhealthy_after=bad)
        print("\n%s:" % label)
        for i, w in enumerate(plan["waves"], 1):
            print("  wave %d: %s" % (i, ", ".join(w)))
        print("  halted: %s; upgraded %d of %d cells" % ("yes" if plan["halted"] else "no", len(plan["upgraded"]), len(fleet)))


def security(impl):
    """Hardening: blast radius of one identity and one bad cell."""
    labkit.heading("Security: who can mutate every cell?")
    every = ["cell-%02d" % i for i in range(1, 13)]
    bindings = [
        {"identity": "fleet-deployer", "cells": every, "credential": "long-lived kubeconfig"},
        {"identity": "cell-03-deployer", "cells": ["cell-03"], "credential": "OIDC token, 1h"},
        {"identity": "sandbox-trainer", "cells": ["cell-11"], "credential": "OIDC token, 1h"},
        {"identity": "break-glass-admin", "cells": every, "credential": "offline, audited"},
    ]
    rows = []
    for b in bindings:
        smell = len(b["cells"]) > 1 and not b["credential"].startswith("offline")
        rows.append([b["identity"], len(b["cells"]), b["credential"], "REVIEW" if smell else "ok"])
    labkit.table(rows, ["identity", "cells", "credential", "verdict"])
    print("\nA single automated identity that can mutate every cell turns one leak into a fleet incident.")
    print("Break-glass across cells is acceptable only when it is offline and audited.")
    fleet = make_fleet()
    fleet[10]["cni_ok"] = False
    ready = [c["name"] for c in fleet if impl.cell_ready(c)]
    print("\ncell-11 CNI broken; cells still serving: %d of %d" % (len(ready), len(fleet)))


def sre(impl):
    """SRE check: per-cell SLIs and the fleet SLI over a simulated day."""
    labkit.heading("SRE: SLIs from the lesson")
    fleet = make_fleet(seed=7)
    fleet[3]["nodes_ready"] = int(fleet[3]["nodes"] * 0.85)
    fleet[3]["api_availability"] = 0.9990
    rows = []
    for c in fleet:
        rows.append([c["name"], c["api_availability"], c["nodes_ready"] / c["nodes"],
                     "in SLO" if c["api_availability"] >= 0.9995 else "burning"])
    labkit.table(rows, ["cell", "api availability", "node-ready ratio", "cell SLO 99.95%"])
    h = impl.fleet_health(fleet)
    ok = h["share_in_slo"] >= 0.99
    print("\nfleet SLI: %s of cells in SLO (fleet SLO: at least 99%%)" % labkit.pct(h["share_in_slo"]))
    print("fleet SLO met" if ok else "fleet SLO missed: one cell is burning; page the cell owner, not the fleet")
    print("Customers buy a region or global endpoint, so the SLA sits above the cell.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
