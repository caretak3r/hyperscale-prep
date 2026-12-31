"""Scenarios for the Lesson 63 lab: incident evidence, fixes and scoring."""
import json
from pathlib import Path

import labkit

HERE = Path(__file__).resolve().parent
FLEET = json.loads((HERE / "fleet.json").read_text())


def baseline(impl):
    """The four pages and the change log."""
    labkit.heading("Baseline: pages firing Tuesday 14:02 to 14:09")
    labkit.table([[p["id"], p["time"], p["summary"]] for p in FLEET["pages"]], ["page", "time", "summary"])
    labkit.heading("Change log, last 6 hours (ask for it in the first minutes)")
    labkit.table([[c["time"], c["id"], c["what"]] for c in FLEET["changes"]], ["time", "change", "description"])


def drill(impl):
    """Investigate with evidence, then judge fixes."""
    labkit.heading("Drill A: correlate pages with changes")
    r = impl.correlate_changes(FLEET["pages"], FLEET["changes"])
    labkit.table([[p["id"], p["time"], ", ".join(r["candidates"][p["id"]]) or "none"] for p in FLEET["pages"]], ["page", "time", "candidate changes"])
    print("shared candidates: %s; pages with no recent change: %s" % (", ".join(r["shared"]) or "none", ", ".join(r["unexplained"]) or "none"))
    print("P3 started at 13:52, before the CA rotation at 13:58.")

    labkit.heading("Drill B: evidence commands")
    labkit.table([[e["command"], e["shows"]] for e in FLEET["evidence"]], ["command", "shows"])

    labkit.heading("Drill C: proposed fixes")
    fixes = [("revert CA rotation through Git", {"action": "revert_git"}),
             ("shift inference traffic to another region", {"action": "shift_traffic"}),
             ("restart healthy inference pods", {"action": "restart_healthy_pods"}),
             ("set skip_verify on the registry pull", {"action": "patch_forward", "disables": ["tls_verify"]}),
             ("disable image signature checks", {"action": "patch_forward", "disables": ["signature_check"]})]
    labkit.table([[n, "safe" if (e := impl.evaluate_fix(f))["safe"] else "UNSAFE", "yes" if e["mitigates"] else "no", e["reason"]] for n, f in fixes],
                 ["fix", "safe", "mitigates", "reason"])

    labkit.heading("Drill D: score three candidate performances")
    perfs = [("strong", {"command": 4, "change": 4, "mitigation": 3, "diagnosis": 4, "safe_fix": 4, "second_cause": 3, "postmortem": 3}),
             ("disabled TLS verification", {"command": 4, "change": 4, "mitigation": 4, "diagnosis": 4, "safe_fix": 1, "second_cause": 3, "postmortem": 3}),
             ("never asked what changed", {"command": 3, "change": 1, "mitigation": 3, "diagnosis": 2, "safe_fix": 3, "second_cause": 2, "postmortem": 2})]
    rows = []
    for n, s in perfs:
        r = impl.score_incident(s)
        rows.append([n, r["total"], "pass" if r["pass"] else "fail", "; ".join(r["reasons"]) or "-"])
    labkit.table(rows, ["candidate", "total", "result", "reasons"])


def security(impl):
    """Hardening: safe fixes and evidence integrity."""
    labkit.heading("Security: incident response guardrails")
    rows = [("registry trust", "revert CA change through Git, keep TLS verification", "ok"),
            ("registry trust", "skip_verify to restore pulls", "REVIEW"),
            ("images", "keep signature verification during the incident", "ok"),
            ("break-glass", "time-bound, audited access", "ok"),
            ("evidence", "preserve node logs and change history before remediation", "ok")]
    labkit.table(rows, ["control", "practice", "verdict"])


def sre(impl):
    """SRE check: burn and recovery."""
    labkit.heading("SRE: SLIs from the lesson")
    labkit.table([["14:02", "14x", "3.1 s"], ["14:20", "9x", "2.2 s"], ["14:35", "0.8x", "0.9 s"]], ["time", "TTFT burn rate (1h)", "TTFT p99"])
    print("sandbox start p95: 41 s at 14:05, 2.3 s at 14:30")
    print("training goodput: job restarted at 13:52, stuck at 1,023 of 1,024 pods until the replacement node was fixed")
    print("Fixed means: burn rate below 1x, fast-window alert resolved, budget spent stated.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
