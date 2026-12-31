"""Reference solution for the Lesson 59 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def resolve_settings(sources, order):
    for name in order:
        src = sources.get(name)
        if src is not None and not src.get("valid", True):
            return {"ok": False, "error": "invalid settings in " + name, "effective": {}, "origin": {}}
    effective, origin = {}, {}
    for name in order:
        src = sources.get(name)
        if src is None:
            continue
        for k, v in src.get("settings", {}).items():
            if k not in effective:
                effective[k] = v
                origin[k] = name
    return {"ok": True, "error": None, "effective": effective, "origin": origin}


def sandbox_check(sandbox_available, settings):
    if not settings.get("sandbox_enabled", False):
        return {"runs": True, "sandboxed": False, "reason": "sandbox disabled"}
    if sandbox_available:
        return {"runs": True, "sandboxed": True, "reason": "sandboxed"}
    if settings.get("fail_if_unavailable", False):
        return {"runs": False, "sandboxed": False, "reason": "sandbox unavailable, session blocked"}
    return {"runs": True, "sandboxed": False, "reason": "sandbox unavailable, running unsandboxed"}


def credential_scope(sessions):
    compliant, violations = [], {}
    for s in sessions:
        reasons = set()
        creds = s.get("credentials", [])
        if not creds:
            reasons.add("no credentials")
        for c in creds:
            if c.get("repo") == "*":
                reasons.add("wildcard credential")
            elif c.get("repo") != s.get("repo"):
                reasons.add("credential for other repo")
            if c.get("ttl_minutes", 0) > 60:
                reasons.add("long-lived credential")
        if reasons:
            violations[s["id"]] = sorted(reasons)
        else:
            compliant.append(s["id"])
    frac = len(compliant) / len(sessions) if sessions else 1.0
    return {"compliant": sorted(compliant), "violations": violations, "compliant_fraction": frac}
