"""Reference solution for the Lesson 64 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def rank_threats(threats):
    out = []
    for t in threats:
        s = t["likelihood"] * t["impact"]
        p = "critical" if s >= 15 else "high" if s >= 8 else "medium" if s >= 4 else "low"
        out.append({"id": t["id"], "score": s, "priority": p})
    return sorted(out, key=lambda x: (-x["score"], x["id"]))


def boundary_coverage(boundaries, controls):
    counts = {b["id"]: 0 for b in boundaries}
    for c in controls:
        if c.get("boundary") in counts:
            counts[c["boundary"]] += 1
    covered = sorted(k for k, v in counts.items() if v)
    uncovered = sorted(k for k, v in counts.items() if not v)
    return {"covered": covered, "uncovered": uncovered, "controls_per_boundary": counts,
            "coverage": len(covered) / len(boundaries) if boundaries else 1.0}


def review_model(model):
    assets = [a.lower() for a in model.get("assets", [])]
    threats = model.get("threats", [])
    checks = {
        "assets ordered": bool(assets) and assets[0] == "final weights" and "checkpoints" in assets,
        "adversary levels": sum(1 for a in model.get("adversaries", []) if a.get("level")) >= 3,
        "boundaries drawn": len(model.get("boundaries", [])) >= 3,
        "threats ranked": len(threats) >= 3,
        "detection planned": bool(threats) and all(t.get("detection") for t in threats),
        "response planned": bool(threats) and all(t.get("response") for t in threats),
        "controls usable": not any(c.get("blocks_legitimate") for c in model.get("controls", [])),
    }
    return {"checks": checks, "score": sum(1 for v in checks.values() if v)}
