"""Scenarios for the Lesson 66 lab: loop scoring and consistency."""
import copy
import json
from pathlib import Path

import labkit

HERE = Path(__file__).resolve().parent


def _load(name):
    return json.loads((HERE / name).read_text())


def _show(impl, data, label):
    r = impl.loop_result(data["rounds"], data["claims"], data.get("staff_fours"))
    labkit.table([[x["name"], x["score"], "pass" if x["passed"] else "fail", "; ".join(x["reasons"]) or "-"] for x in r["rounds"]],
                 ["round", "score", "result", "reasons"])
    print("%s: hire=%s, inconsistent claims: %s, staff signal: %s, weakest round: %s" % (
        label, r["hire"], ", ".join(r["inconsistent"]) or "none", r["staff_signal"], r["weakest"]))
    return r


def baseline(impl):
    """Reference loop."""
    labkit.heading("Baseline: reference dress rehearsal")
    _show(impl, _load("reference/loop.json"), "reference loop")
    labkit.heading("Schedule")
    labkit.table([["09:00", "R1 system design", "60 min"], ["10:15", "R2 troubleshooting", "45 min"], ["11:15", "R3 security deep dive", "45 min"],
                  ["12:30", "R4 behavioral", "45 min"]], ["start", "round", "length"])


def drill(impl):
    """Break it: gate failure and contradictions."""
    ref = _load("reference/loop.json")
    labkit.heading("Drill A: R2 fails the safe-fix gate despite a high score")
    a = copy.deepcopy(ref)
    a["rounds"][1]["score"] = 86
    a["rounds"][1]["gates"]["safe fix"] = 2
    _show(impl, a, "gate failure")

    labkit.heading("Drill B: claims that disagree across rounds")
    b = copy.deepcopy(ref)
    b["claims"] += [{"key": "upgrade waves", "round": "R1", "value": "1, 2, 5, 10, 25"},
                    {"key": "upgrade waves", "round": "R3", "value": "2, 6, 16, 36, 60"},
                    {"key": "registry verification", "round": "R3", "value": "always verify signatures"},
                    {"key": "registry verification", "round": "R2", "value": "skip_verify during incident"}]
    r = _show(impl, b, "contradictions")
    c = impl.consistency(b["claims"])
    for k in c["inconsistent"]:
        print("%s: %s" % (k, "; ".join("%s said %s" % (rd, v) for rd, v in sorted(c["details"][k].items()))))

    labkit.heading("Drill C: your loop.json")
    _show(impl, _load("loop.json"), "your loop")


def security(impl):
    """Hardening: security posture across rounds."""
    labkit.heading("Security: posture consistency")
    data = _load("loop.json")
    c = impl.consistency(data["claims"])
    sec = [k for k in set(x["key"] for x in data["claims"]) if any(w in k.lower() for w in ("security", "verify", "signature", "weights"))]
    labkit.table([[k, "inconsistent" if k in c["inconsistent"] else "consistent"] for k in sorted(sec)] or [["(no security claims recorded)", "-"]],
                 ["security claim", "across rounds"])
    print("Being strict in R3 and then using skip_verify in R2 is the surest way to fail a platform loop.")


def sre(impl):
    """SRE check: claims ledger for SLO numbers."""
    labkit.heading("SRE: SLO numbers in the claims ledger")
    data = _load("loop.json")
    rows = [[x["key"], x["round"], x["value"]] for x in data["claims"] if any(w in x["key"].lower() for w in ("slo", "ttft", "availability", "burn"))]
    labkit.table(rows or [["(no SLO claims recorded)", "-", "-"]], ["claim", "round", "value"])
    print("Use one value per SLO claim, and say example targets are starting points validated against baselines.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
