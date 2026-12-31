"""Reference solution for the Lesson 62 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def score_design(text):
    import re
    heads = [m.group(1).strip().lower() for m in re.finditer(r"^##\s+(.*)$", text, re.M)]
    has = lambda kw: any(kw in h for h in heads)
    units = re.findall(r"\d[\d,.]*\s*(?:k\s*)?(?:nodes|gpus|clusters|tok/s|tb|gb/s|pb|mw)\b", text, re.I)
    low = text.lower()
    checks = {
        "scope": has("scope"),
        "numbers": len(units) >= 3,
        "architecture": has("architecture"),
        "deep dive": has("deep dive"),
        "operations": has("operations") or has("slo"),
        "security": has("security"),
        "tradeoffs": has("tradeoff"),
        "clusters": ("cluster per" in low) or ("clusters per" in low) or ("small clusters" in low),
    }
    points = {"scope": 10, "numbers": 15, "architecture": 15, "deep dive": 15, "operations": 15, "security": 15, "tradeoffs": 10, "clusters": 5}
    score = sum(points[k] for k, v in checks.items() if v)
    return {"score": score, "max": 100, "checks": checks, "missing": sorted(k for k, v in checks.items() if not v)}


def time_plan(phases):
    total = sum(p["minutes"] for p in phases)
    clar = sum(p["minutes"] for p in phases if "clarif" in p["name"].lower())
    start, sec = 0, None
    for p in phases:
        if "security" in p["name"].lower() and sec is None:
            sec = start
        start += p["minutes"]
    flags = []
    if total > 60:
        flags.append("over 60 minutes")
    if clar > 8:
        flags.append("too long clarifying")
    if sec is None:
        flags += ["no security", "security too late"]
    elif sec > 45:
        flags.append("security too late")
    return {"total": total, "over_time": total > 60, "clarifying": clar, "security_start": sec, "flags": sorted(flags)}


def shared_cause(affected, dependencies, changes):
    sets = [set(dependencies.get(a, [])) for a in affected]
    shared = sorted(set.intersection(*sets)) if sets else []
    cands = sorted(set(c["target"] for c in changes if c["target"] in shared or c["target"] in affected))
    return {"shared": shared, "candidates": cands, "explained": bool(cands)}
