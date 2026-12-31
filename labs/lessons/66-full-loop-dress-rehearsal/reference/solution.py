"""Reference solution for the Lesson 66 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def score_round(round_):
    reasons = []
    if round_.get("score", 0) < 70:
        reasons.append("score below 70")
    for g in sorted(round_.get("gates", {})):
        if round_["gates"][g] < 3:
            reasons.append("gate below 3: " + g)
    return {"name": round_.get("name"), "score": round_.get("score", 0), "passed": not reasons, "reasons": sorted(reasons)}


def consistency(claims):
    by = {}
    for c in claims:
        by.setdefault(c["key"], {})[c["round"]] = c["value"]
    inconsistent = sorted(k for k, v in by.items() if len(v) > 1 and len(set(map(str, v.values()))) > 1)
    consistent = sorted(k for k in by if k not in inconsistent)
    return {"inconsistent": inconsistent, "details": {k: by[k] for k in inconsistent}, "consistent": consistent}


def loop_result(rounds, claims, staff_fours=None):
    res = [score_round(r) for r in rounds]
    inc = consistency(claims)["inconsistent"]
    hire = all(r["passed"] for r in res) and not inc
    staff = sum(1 for s in (staff_fours or []) if s.get("dimension_score") == 4) >= 2
    weakest = sorted(rounds, key=lambda r: (r.get("score", 0), r.get("name", "")))[0]["name"] if rounds else None
    return {"hire": hire, "rounds": res, "inconsistent": inc, "staff_signal": staff, "weakest": weakest}
