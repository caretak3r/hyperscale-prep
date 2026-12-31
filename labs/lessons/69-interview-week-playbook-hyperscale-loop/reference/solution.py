"""Reference solution for the Lesson 69 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def check_week(days):
    by = {d["day"]: d for d in days}
    flags = []
    for d in ["D-7", "D-6", "D-5", "D-4", "D-3", "D-2", "D-1", "D-0"]:
        if d not in by:
            flags.append("missing day " + d)
    if "D-1" in by:
        if by["D-1"].get("new_material"):
            flags.append("D-1 has new material")
        if by["D-1"].get("hours", 0) > 2:
            flags.append("D-1 too heavy")
    if not by.get("D-3", {}).get("timed_rerun"):
        flags.append("no timed re-run on D-3")
    early = [by[d].get("hours", 0) for d in ["D-7", "D-6", "D-5", "D-4", "D-3"] if d in by]
    late = [by[d].get("hours", 0) for d in ["D-2", "D-1"] if d in by]
    if early and late and max(early) < max(late):
        flags.append("load not early")
    return {"flags": sorted(flags), "ok": not flags}


def ledger_conflicts(entries):
    by = {}
    for e in entries:
        by.setdefault(e["claim"], []).append(e)
    conflicts = sorted(k for k, v in by.items() if len(set(str(x["value"]) for x in v)) > 1)
    details = {k: sorted("%s: %s" % (x.get("source", "?"), x["value"]) for x in by[k]) for k in conflicts}
    return {"conflicts": conflicts, "details": details, "consistent": sorted(k for k in by if k not in conflicts)}


def env_check(env):
    blockers, warnings = [], []
    if not env.get("camera"):
        blockers.append("no camera")
    if not env.get("microphone"):
        blockers.append("no microphone")
    if env.get("credentials_visible"):
        blockers.append("credentials visible")
    if env.get("kubeconfig_on_screen"):
        blockers.append("kubeconfig on screen")
    if not env.get("network_backup"):
        warnings.append("no network backup")
    if not env.get("screen_share_clean"):
        warnings.append("screen share not cleaned")
    if env.get("install_request"):
        warnings.append("install request: verify sender")
    if env.get("repo_from_unknown_source"):
        warnings.append("unknown repo: do not run")
    return {"blockers": sorted(blockers), "warnings": sorted(warnings), "ready": not blockers}
