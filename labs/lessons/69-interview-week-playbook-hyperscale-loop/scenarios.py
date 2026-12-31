"""Scenarios for the Lesson 69 lab: week plan, claims ledger and environment."""
import json
from pathlib import Path

import labkit

HERE = Path(__file__).resolve().parent


def baseline(impl):
    """A good week plan."""
    labkit.heading("Baseline: interview-week plan")
    days = json.loads((HERE / "week.json").read_text())
    labkit.table([[d["day"], d["hours"], d.get("focus", "-"), "yes" if d.get("new_material") else "no", "yes" if d.get("timed_rerun") else "no"] for d in days],
                 ["day", "hours", "focus", "new material", "timed re-run"])
    r = impl.check_week(days)
    print("plan ok: %s; flags: %s" % (r["ok"], ", ".join(r["flags"]) or "none"))


def drill(impl):
    """Break it: bad week, ledger conflicts, environment."""
    labkit.heading("Drill A: a week with a heavy D-1 and no timed re-run")
    days = json.loads((HERE / "week.json").read_text())
    bad = []
    for d in days:
        d = dict(d)
        if d["day"] == "D-1":
            d["hours"], d["new_material"] = 4, True
        if d["day"] == "D-3":
            d["timed_rerun"] = False
        bad.append(d)
    r = impl.check_week(bad)
    print("plan ok: %s; flags: %s" % (r["ok"], ", ".join(r["flags"])))

    labkit.heading("Drill B: claims ledger")
    entries = [{"claim": "upgrade waves", "value": "1, 2, 5, 10, 25, rest", "source": "L45"},
               {"claim": "upgrade waves", "value": "2, 6, 16, 36, 60", "source": "L68"},
               {"claim": "checkpoint interval", "value": "30 min", "source": "L29"},
               {"claim": "checkpoint interval", "value": "19 min", "source": "L80"},
               {"claim": "inference availability SLO", "value": "99.9%", "source": "L21"},
               {"claim": "inference availability SLO", "value": "99.9%", "source": "L62"},
               {"claim": "weights path", "value": "signed, digest-pinned", "source": "L13"}]
    c = impl.ledger_conflicts(entries)
    labkit.table([[k, "; ".join(c["details"][k])] for k in c["conflicts"]], ["conflicting claim", "values by source"])
    print("consistent claims: %s" % ", ".join(c["consistent"]))
    print("Pick one value per claim before the loop and use it in every round.")

    labkit.heading("Drill C: environment checks")
    envs = [("ready", {"camera": True, "microphone": True, "network_backup": True, "screen_share_clean": True}),
            ("kubeconfig on screen", {"camera": True, "microphone": True, "network_backup": True, "screen_share_clean": False, "kubeconfig_on_screen": True}),
            ("install our interview tool", {"camera": True, "microphone": True, "network_backup": False, "screen_share_clean": True, "install_request": True, "repo_from_unknown_source": True}),
            ("no microphone", {"camera": True, "microphone": False, "network_backup": True, "screen_share_clean": True})]
    rows = []
    for label, e in envs:
        r = impl.env_check(e)
        rows.append([label, "yes" if r["ready"] else "no", ", ".join(r["blockers"]) or "-", ", ".join(r["warnings"]) or "-"])
    labkit.table(rows, ["environment", "ready", "blockers", "warnings"])


def security(impl):
    """Hardening: security outside the room."""
    labkit.heading("Security: interview-week security")
    rows = [("take-home repo", "inspect before running, use a disposable environment", "ok"),
            ("install requests", "verify the sender through the official channel", "ok"),
            ("screen share", "close terminals with kubeconfigs and tokens", "ok"),
            ("screen share", "kubeconfig visible during demo", "REVIEW"),
            ("recordings", "do not record without consent", "ok")]
    labkit.table(rows, ["area", "practice", "verdict"])


def sre(impl):
    """SRE check: preparation signals."""
    labkit.heading("SRE: preparation signals")
    print("recall checks: numbers card written from a blank page on D-6 and D-2")
    print("timed re-run on D-3: score and gate recorded in the loop scorecard from the Lesson 66 lab")
    print("D+1 debrief: weakest round and next drill chosen")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
