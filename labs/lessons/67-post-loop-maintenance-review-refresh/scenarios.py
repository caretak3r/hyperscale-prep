"""Scenarios for the Lesson 67 lab: spaced repetition, re-runs and fact freshness."""
import labkit

DECK = [{"id": "ttft-slo", "due": 0, "interval": 3, "ease": 2.5, "lapses": 0, "grade": "good"},
        {"id": "xid-79", "due": 0, "interval": 6, "ease": 2.3, "lapses": 3, "grade": "again"},
        {"id": "kueue-cohorts", "due": 0, "interval": 2, "ease": 2.5, "lapses": 0, "grade": "easy"},
        {"id": "apf-priority", "due": 0, "interval": 5, "ease": 2.5, "lapses": 1, "grade": "hard"},
        {"id": "nccl-rings", "due": 3, "interval": 4, "ease": 2.5, "lapses": 0}]


def baseline(impl):
    """One daily review."""
    labkit.heading("Baseline: review on day 0")
    r = impl.schedule_reviews(DECK, 0)
    labkit.table([[c["id"], c.get("grade", "-"), c["interval"], c["ease"], c["lapses"], c["due"]] for c in r["cards"]],
                 ["card", "grade", "interval", "ease", "lapses", "next due"])
    print("reviewed: %s; leeches: %s" % (", ".join(r["reviewed"]), ", ".join(r["leeches"]) or "none"))


def drill(impl):
    """Break it: repeated lapses, weak re-runs, stale facts."""
    labkit.heading("Drill A: a card forgotten again on four consecutive days")
    card = {"id": "xid-79", "due": 0, "interval": 6, "ease": 2.3, "lapses": 3, "grade": "again"}
    rows = []
    day = 0
    for _ in range(4):
        r = impl.schedule_reviews([card], day)
        card = r["cards"][0]
        rows.append([day, card["interval"], card["ease"], card["lapses"], card["due"], ", ".join(r["leeches"]) or "-"])
        day = card["due"]
    labkit.table(rows, ["review day", "interval", "ease", "lapses", "next due", "leeches"])
    print("A leech needs rewriting or splitting, not more repetition.")

    labkit.heading("Drill B: weakest-round re-runs")
    cases = [("two passes a week apart", [{"day": 2, "score": 74, "gate": 3}, {"day": 9, "score": 81, "gate": 3}]),
             ("two passes two days apart", [{"day": 2, "score": 74, "gate": 3}, {"day": 4, "score": 78, "gate": 3}]),
             ("score passes, gate fails", [{"day": 2, "score": 74, "gate": 3}, {"day": 9, "score": 83, "gate": 2}])]
    rows = []
    for label, rr in cases:
        s = impl.rerun_status(rr)
        rows.append([label, ", ".join(str(d) for d in s["passes"]) or "-", "yes" if s["exit"] else "no", s["reason"]])
    labkit.table(rows, ["case", "passing days", "exit gate met", "reason"])

    labkit.heading("Drill C: quarterly fact audit on day 200")
    facts = [{"id": "kubernetes current minor", "verified_day": 190, "source": "kubernetes release schedule"},
             {"id": "kubernetes 1.35 EOL date", "verified_day": 95, "source": "kubernetes release schedule"},
             {"id": "GPU driver CVE fixed version", "verified_day": None, "source": "NVIDIA bulletin"},
             {"id": "HPA tolerance GA version", "verified_day": 180, "source": None},
             {"id": "ingress-nginx retirement date", "verified_day": 150, "source": "kubernetes blog"}]
    a = impl.fact_audit(facts, 200)
    labkit.table([["stale", ", ".join(a["stale"]) or "-"], ["unverified", ", ".join(a["unverified"]) or "-"],
                  ["unsourced", ", ".join(a["unsourced"]) or "-"], ["fresh", ", ".join(a["fresh"]) or "-"], ["audit ok", a["ok"]]],
                 ["category", "facts"])


def security(impl):
    """Hardening: sources and integrity of facts."""
    labkit.heading("Security: keeping facts trustworthy")
    rows = [("sources", "official release data, CVE records, vendor advisories", "ok"),
            ("sources", "unsourced notes copied between decks", "REVIEW"),
            ("CVE triage", "KEV due dates and patch SLO per tier", "ok"),
            ("errata", "committed with sources", "ok")]
    labkit.table(rows, ["practice", "detail", "verdict"])


def sre(impl):
    """SRE check: maintenance loops as SLIs."""
    labkit.heading("SRE: maintenance signals")
    print("daily review: due queue 0 at end of session; new leeches 0")
    print("weakest round: re-run score 74 then 81, gates 3 and 3")
    print("fact audit: exit 0 required before a loop")
    print("Exit gates from the lesson: due queue at zero; re-run round at 70 or above and gate at 3 or above twice; audit exits 0.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
