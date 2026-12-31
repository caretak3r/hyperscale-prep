"""Reference solution for the Lesson 50 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def error_budget(slo, total_events, failed_events):
    budget = total_events * (1 - slo)
    consumed = failed_events / budget if budget else float("inf")
    ratio = failed_events / total_events if total_events else 0.0
    return {"budget_events": budget, "consumed_fraction": consumed, "remaining_fraction": 1 - consumed,
            "burn_rate": ratio / (1 - slo) if slo < 1 else 0.0}


def multiwindow_alert(windows, rules):
    firing = []
    missing = False
    for r in rules:
        vals = [windows.get(r["long"]), windows.get(r["short"])]
        if any(v is None for v in vals):
            missing = True
            continue
        if all(v > r["threshold"] for v in vals):
            firing.append(r["name"])
    if missing:
        firing.append("missing_data")
    return sorted(firing)


def group_pages(alerts, group_by):
    return len({tuple(a.get(k, "") for k in group_by) for a in alerts})
