"""Reference solution for the Lesson 40 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def port_health(port):
    reasons, critical = [], False
    if port.get("state", "active") == "down":
        reasons.append("port down")
        critical = True
    downed = port.get("link_downed", 0)
    flaps = port.get("flaps_1h", 0)
    if downed >= 3:
        reasons.append("repeated link down")
        critical = True
    elif downed > 0:
        reasons.append("link down")
    if flaps >= 5:
        reasons.append("flapping")
        critical = True
    elif flaps > 0:
        reasons.append("flaps")
    if port.get("symbol_errors", 0) > 100:
        reasons.append("symbol errors")
    if port.get("link_recoveries", 0) > 0:
        reasons.append("link recoveries")
    if critical:
        return {"state": "critical", "reasons": sorted(reasons)}
    if reasons:
        return {"state": "warning", "reasons": sorted(reasons)}
    return {"state": "healthy", "reasons": []}


def congestion_status(counters):
    packets = counters.get("packets", 0)
    pfc = counters.get("pfc_pause_rx", 0)
    ecn = counters.get("ecn_marked", 0)
    reasons = []
    if packets and pfc / packets > 0.05:
        reasons.append("PFC storm")
    if pfc > 0 and ecn < 0.1 * pfc:
        reasons.append("PFC without ECN")
    if counters.get("out_of_sequence", 0) > 0:
        reasons.append("packet loss")
    return {"status": "congested" if reasons else "ok", "reasons": sorted(reasons)}


def sm_status(managers):
    problems = []
    masters = [m for m in managers if m["state"] == "master"]
    if not masters:
        problems.append("no master")
    if len(masters) > 1:
        problems.append("multiple masters")
    for m in managers:
        if m.get("on_compute_node") and m["state"] != "disabled":
            problems.append("SM on compute node: " + m["name"])
    if len(masters) == 1 and not any(m["state"] == "standby" for m in managers):
        problems.append("no standby")
    return {"ok": not problems, "problems": sorted(problems)}
