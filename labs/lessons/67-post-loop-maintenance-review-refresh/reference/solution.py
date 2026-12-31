"""Reference solution for the Lesson 67 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def schedule_reviews(cards, today):
    out, reviewed = [], []
    for c in cards:
        c = dict(c)
        if c.get("due", 0) <= today:
            g = c.get("grade", "good")
            interval = c.get("interval", 1)
            ease = c.get("ease", 2.5)
            if g == "again":
                interval = 1
                c["lapses"] = c.get("lapses", 0) + 1
                ease = max(1.3, ease - 0.2)
            elif g == "hard":
                interval = max(1, round(interval * 1.2))
            elif g == "easy":
                interval = max(1, round(interval * ease * 1.3))
                ease += 0.15
            else:
                interval = max(1, round(interval * ease))
            c["interval"] = interval
            c["ease"] = round(ease, 2)
            c["due"] = today + interval
            reviewed.append(c["id"])
        out.append(c)
    leeches = sorted(c["id"] for c in out if c.get("lapses", 0) >= 4)
    return {"cards": out, "reviewed": sorted(reviewed), "leeches": leeches, "next_due": {c["id"]: c["due"] for c in out}}


def rerun_status(reruns, pass_score=70, gate_min=3):
    passes = sorted(r["day"] for r in reruns if r.get("score", 0) >= pass_score and r.get("gate", 0) >= gate_min)
    if len(passes) < 2:
        return {"passes": passes, "exit": False, "reason": "fewer than two passes"}
    if passes[-1] - passes[0] >= 5:
        return {"passes": passes, "exit": True, "reason": "two passes at least 5 days apart"}
    return {"passes": passes, "exit": False, "reason": "passes too close together"}


def fact_audit(facts, today, max_age_days=90):
    stale, unver, unsourced, fresh = [], [], [], []
    for f in facts:
        bad = False
        if f.get("verified_day") is None:
            unver.append(f["id"])
            bad = True
        elif today - f["verified_day"] > max_age_days:
            stale.append(f["id"])
            bad = True
        if not f.get("source"):
            unsourced.append(f["id"])
            bad = True
        if not bad:
            fresh.append(f["id"])
    return {"stale": sorted(stale), "unverified": sorted(unver), "unsourced": sorted(unsourced), "fresh": sorted(fresh),
            "ok": not (stale or unver or unsourced)}
