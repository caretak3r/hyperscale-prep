"""Reference solution for the Lesson 35 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def group_alerts(alerts):
    cells = {}
    for a in alerts:
        cells.setdefault(a["cell"], []).append(a)
    out = {}
    for cell, items in cells.items():
        has_cell = any(a["level"] == "cell" for a in items)
        notify, inhibited = [], []
        for a in items:
            if has_cell and a["level"] != "cell":
                inhibited.append(a["name"])
            else:
                notify.append(a["name"])
        out[cell] = {"notify": sorted(notify), "inhibited": sorted(inhibited)}
    return out


import math


def remediation_budget(nodes_total, already_cordoned, candidates, max_fraction=0.1):
    limit = math.floor(max_fraction * nodes_total)
    room = max(0, limit - already_cordoned)
    cordon = list(candidates[:room])
    skipped = list(candidates[room:])
    return {"cordon": cordon, "skipped": skipped, "frozen": bool(skipped)}


def incident_timing(incident):
    return {
        "detect": incident["page"] - incident["breach"],
        "ack": incident["ack"] - incident["page"],
        "mitigate": incident["mitigated"] - incident["ack"],
        "total": incident["mitigated"] - incident["breach"],
    }
