"""Scenarios for the Lesson 64 lab: threat model drill."""
import json
from pathlib import Path

import labkit

HERE = Path(__file__).resolve().parent


def _load(name):
    return json.loads((HERE / name).read_text())


def baseline(impl):
    """Review the reference threat model."""
    m = _load("reference/threat-model.json")
    labkit.heading("Baseline: assets in order of value")
    for i, a in enumerate(m["assets"], 1):
        print("%d. %s" % (i, a))
    labkit.heading("Adversaries")
    labkit.table([[a["name"], a["level"]] for a in m["adversaries"]], ["adversary", "capability level"])
    labkit.heading("Ranked threats")
    ranked = impl.rank_threats(m["threats"])
    names = {t["id"]: t["name"] for t in m["threats"]}
    labkit.table([[r["id"], names[r["id"]], r["score"], r["priority"]] for r in ranked], ["id", "threat", "likelihood x impact", "priority"])
    rv = impl.review_model(m)
    print("rubric checks passed: %d of %d" % (rv["score"], len(rv["checks"])))


def drill(impl):
    """Break it: gaps in the threat model."""
    m = _load("reference/threat-model.json")
    labkit.heading("Drill A: trust boundaries and controls")
    b = impl.boundary_coverage(m["boundaries"], m["controls"])
    labkit.table([[x["id"], x["crosses"], b["controls_per_boundary"][x["id"]]] for x in m["boundaries"]], ["boundary", "what crosses", "controls"])
    print("coverage: %s" % labkit.pct(b["coverage"]))
    fewer = [c for c in m["controls"] if c["boundary"] != "b4"]
    b2 = impl.boundary_coverage(m["boundaries"], fewer)
    print("after removing controls on %s: uncovered %s, coverage %s" % ("b4", ", ".join(b2["uncovered"]), labkit.pct(b2["coverage"])))

    labkit.heading("Drill B: threat models with rubric gaps")
    import copy
    cases = [("reference", m)]
    no_detect = copy.deepcopy(m)
    for t in no_detect["threats"][:2]:
        t["detection"] = ""
    cases.append(("no detection for top threats", no_detect))
    blocking = copy.deepcopy(m)
    blocking["controls"].append({"boundary": "b3", "control": "researchers request weights by ticket, copy to laptop", "blocks_legitimate": True})
    cases.append(("control blocks legitimate work", blocking))
    assets_last = copy.deepcopy(m)
    assets_last["assets"] = list(reversed(assets_last["assets"]))
    cases.append(("assets not ordered by value", assets_last))
    rows = []
    for label, mm in cases:
        rv = impl.review_model(mm)
        rows.append([label, "%d of %d" % (rv["score"], len(rv["checks"])), ", ".join(sorted(k for k, v in rv["checks"].items() if not v)) or "-"])
    labkit.table(rows, ["model", "checks passed", "failed checks"])

    labkit.heading("Drill C: your threat-model.json")
    mine = _load("threat-model.json")
    rv = impl.review_model(mine)
    labkit.table([[k, "yes" if v else "no"] for k, v in sorted(rv["checks"].items())], ["check", "passed"])


def security(impl):
    """Hardening: controls an operator can run."""
    labkit.heading("Security: controls and their failure modes")
    m = _load("reference/threat-model.json")
    labkit.table([[c["boundary"], c["control"], c.get("failure_mode", "-")] for c in m["controls"]], ["boundary", "control", "failure mode"])


def sre(impl):
    """SRE check: security SLIs."""
    labkit.heading("SRE: SLIs from the lesson")
    print("replicas serving signed weights: 1,198 of 1,200 (%s)" % labkit.pct(1198 / 1200))
    print("revocation drill: last successful read 4 min after decision (bound: credential and cache TTL)")
    print("metrics endpoints requiring authentication: 46 of 48")
    print("Example targets: 100% of serving replicas on signed weight digests; revocation within the credential TTL.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
