"""Scenarios for the Lesson 40 lab: fabric port health, congestion and subnet managers."""
import labkit


def p(name, **kw):
    d = {"port": name, "state": "active", "symbol_errors": 0, "link_recoveries": 0, "link_downed": 0, "flaps_1h": 0}
    d.update(kw)
    return d


PORTS = [p("leaf1/1"), p("leaf1/2", symbol_errors=420), p("leaf1/3", link_recoveries=3), p("leaf2/1", flaps_1h=2),
         p("leaf2/2", flaps_1h=9), p("leaf2/3", link_downed=4), p("leaf3/1", state="down")]


def baseline(impl):
    """Port health overview."""
    labkit.heading("Baseline: fabric ports")
    rows = []
    for x in PORTS[:4]:
        h = impl.port_health(x)
        rows.append([x["port"], x["symbol_errors"], x["flaps_1h"], h["state"], "; ".join(h["reasons"]) or "-"])
    labkit.table(rows, ["port", "symbol errors", "flaps 1h", "state", "reasons"])
    s = impl.sm_status([{"name": "sm-a", "state": "master", "on_compute_node": False}, {"name": "sm-b", "state": "standby", "on_compute_node": False}])
    print("subnet managers: %s" % ("ok" if s["ok"] else s["problems"]))


def drill(impl):
    """Break it: flapping links, PFC storm, and dueling subnet managers."""
    labkit.heading("Drill A: flapping and down ports")
    rows = []
    for x in PORTS:
        h = impl.port_health(x)
        rows.append([x["port"], x["state"], x["link_downed"], x["flaps_1h"], h["state"], "; ".join(h["reasons"]) or "-"])
    labkit.table(rows, ["port", "link", "link downed", "flaps 1h", "health", "reasons"])

    labkit.heading("Drill B: RoCE congestion counters")
    cases = [("normal", {"pfc_pause_rx": 20, "ecn_marked": 4000, "packets": 1000000, "out_of_sequence": 0}),
             ("ECN threshold too high", {"pfc_pause_rx": 5000, "ecn_marked": 50, "packets": 1000000, "out_of_sequence": 0}),
             ("PFC storm from stuck NIC", {"pfc_pause_rx": 120000, "ecn_marked": 3000, "packets": 1000000, "out_of_sequence": 0}),
             ("loss on lossless class", {"pfc_pause_rx": 100, "ecn_marked": 2000, "packets": 1000000, "out_of_sequence": 37})]
    rows = []
    for label, c in cases:
        r = impl.congestion_status(c)
        rows.append([label, c["pfc_pause_rx"], c["ecn_marked"], c["out_of_sequence"], r["status"], "; ".join(r["reasons"]) or "-"])
    labkit.table(rows, ["case", "PFC pauses", "ECN marked", "out of sequence", "status", "reasons"])

    labkit.heading("Drill C: subnet managers")
    cases = [("designed", [{"name": "sm-a", "state": "master", "on_compute_node": False}, {"name": "sm-b", "state": "standby", "on_compute_node": False}]),
             ("rogue SM on compute node", [{"name": "sm-a", "state": "master", "on_compute_node": False}, {"name": "gpu-node-17", "state": "master", "on_compute_node": True}]),
             ("single SM", [{"name": "sm-a", "state": "master", "on_compute_node": False}])]
    for label, m in cases:
        s = impl.sm_status(m)
        print("%-26s %s" % (label, "ok" if s["ok"] else "; ".join(s["problems"])))


def security(impl):
    """Hardening: fabric management and isolation."""
    labkit.heading("Security: fabric operations")
    rows = [("subnet manager keys", "SM_Key and M_Key configured", "ok"),
            ("subnet manager keys", "default keys", "REVIEW"),
            ("management network", "isolated from tenant traffic", "ok"),
            ("switch firmware", "signed, tracked versions", "ok"),
            ("RDMA between tenants", "partition keys per trust domain", "ok"),
            ("RDMA between tenants", "flat fabric trust", "REVIEW")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: collective canaries, port errors and isolated ports."""
    labkit.heading("SRE: SLIs from the lesson")
    rows = [("rail-1", 380, 376), ("rail-2", 380, 290), ("rail-3", 380, 379)]
    labkit.table([[r, b, m, labkit.pct(m / b), "ok" if m / b >= 0.9 else "REGRESSION"] for r, b, m in rows],
                 ["canary", "baseline busBW GB/s", "measured", "of baseline", "verdict"])
    states = [impl.port_health(x)["state"] for x in PORTS]
    print("ports critical: %d of %d; isolated ports: 2 of %d" % (states.count("critical"), len(PORTS), len(PORTS)))
    print("Example SLOs: collective canary at least 90% of baseline; isolated ports below 1% per scalable unit.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
