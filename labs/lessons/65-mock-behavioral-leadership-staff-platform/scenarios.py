"""Scenarios for the Lesson 65 lab: STAR stories and rubric scoring."""
import json
from pathlib import Path

import labkit

HERE = Path(__file__).resolve().parent


def _load(name):
    return json.loads((HERE / name).read_text())


def _rows(impl, stories):
    rows = []
    for s in stories:
        c = impl.check_story(s)
        l = impl.story_length(s)
        rows.append([s["title"], ", ".join(c["missing"]) or "-", c["ownership"], "yes" if c["slo_impact"] else "no",
                     "%d words, %.1f min" % (l["words"], l["minutes"]), l["verdict"], "yes" if c["complete"] else "no"])
    return rows


HEAD = ["story", "missing", "ownership", "SLO impact", "length", "length verdict", "complete"]


def baseline(impl):
    """Reference stories."""
    labkit.heading("Baseline: reference STAR stories")
    labkit.table(_rows(impl, _load("reference/stories.json")), HEAD)


def drill(impl):
    """Break it: incomplete stories, then your own."""
    import copy
    ref = _load("reference/stories.json")
    broken = []
    a = copy.deepcopy(ref[0]); a["title"] = "no result"; a["result"] = ""; broken.append(a)
    b = copy.deepcopy(ref[1]); b["title"] = "team only, no I"; b["i_statements"] = 0; b["we_statements"] = 6; broken.append(b)
    c = copy.deepcopy(ref[2]); c["title"] = "no SLO impact"; c["slo_impact"] = False; broken.append(c)
    d = copy.deepcopy(ref[0]); d["title"] = "rambling"; d["action"] = (d["action"] + " ") * 20; broken.append(d)
    labkit.heading("Drill A: broken stories")
    labkit.table(_rows(impl, broken), HEAD)

    labkit.heading("Drill B: your stories.json")
    labkit.table(_rows(impl, _load("stories.json")), HEAD)

    labkit.heading("Drill C: rubric scores")
    perfs = [("strong", {"structure": 4, "ownership": 4, "impact": 3, "leadership": 3, "reflection": 3}),
             ("no reflection", {"structure": 4, "ownership": 4, "impact": 4, "leadership": 4, "reflection": 1}),
             ("thin across the board", {"structure": 2, "ownership": 2, "impact": 2, "leadership": 3, "reflection": 2})]
    rows = []
    for n, s in perfs:
        r = impl.score_behavioral(s)
        rows.append([n, r["total"], "pass" if r["pass"] else "fail", "; ".join(r["reasons"]) or "-"])
    labkit.table(rows, ["candidate", "total", "result", "reasons"])


def security(impl):
    """Hardening: what not to share."""
    labkit.heading("Security: stories without leaking confidential details")
    stories = _load("stories.json") + _load("reference/stories.json")
    flags = []
    for s in stories:
        text = " ".join(str(s.get(f, "")) for f in ("situation", "task", "action", "result", "learning")).lower()
        hits = [w for w in ("password", "secret key", "customer name", "internal hostname", "account id") if w in text]
        flags.append([s["title"], ", ".join(hits) or "ok"])
    labkit.table(flags, ["story", "sensitive terms"])
    print("Describe incidents without customer names, credentials or internal hostnames.")


def sre(impl):
    """SRE check: impact in SLO terms."""
    labkit.heading("SRE: impact statements the mock expects")
    rows = [["incident you led", "burned about 40% of the month's availability budget in 3 hours for two tenants"],
            ["reliability target pushback", "99.99% on a single-region GPU pool: show error-budget math and cost"],
            ["SLO adoption", "start with one workload and existing metrics, agree an error-budget policy"],
            ["a time you were wrong", "SLO measured at the engine while users saw router errors"]]
    labkit.table(rows, ["question", "strong answer uses"])
    stories = _load("stories.json")
    print("your stories with SLO impact: %d of %d" % (sum(1 for s in stories if s.get("slo_impact")), len(stories)))


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
