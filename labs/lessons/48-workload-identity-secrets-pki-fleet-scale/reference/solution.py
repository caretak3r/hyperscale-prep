"""Reference solution for the Lesson 48 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def expiry_headroom(certs, now, warn_fraction=0.25):
    out = {}
    for c in certs:
        lifetime = c["expires_at"] - c["issued_at"]
        remaining = c["expires_at"] - now
        if remaining <= 0:
            status = "expired"
        elif remaining < warn_fraction * lifetime:
            status = "at_risk"
        else:
            status = "ok"
        out[c["name"]] = {"remaining": remaining, "fraction_remaining": remaining / lifetime if lifetime else 0.0, "status": status}
    return out


def simulate_rotation(duration_s, ttl_s, renew_fraction=0.5, reloads=True, signing_outage=None):
    issued = [(0, ttl_s)]
    renewals = failed = failures = missed = 0
    first = None
    for t in range(0, duration_s, 60):
        latest_issued, latest_exp = issued[-1]
        if latest_exp - t <= (1 - renew_fraction) * ttl_s:
            if signing_outage and signing_outage[0] <= t < signing_outage[1]:
                failed += 1
            else:
                issued.append((t, t + ttl_s))
                renewals += 1
                if not reloads:
                    missed += 1
        in_use_exp = issued[-1][1] if reloads else issued[0][1]
        if t >= in_use_exp:
            failures += 1
            if first is None:
                first = t
    return {"renewals": renewals, "failed_renewals": failed, "failure_steps": failures, "first_failure_s": first, "rotations_missed": missed}


def bundle_check(peers, active_roots):
    failing, missing = [], {}
    for p in peers:
        m = sorted(set(active_roots) - set(p["roots"]))
        if m:
            failing.append(p["name"])
            missing[p["name"]] = m
    return {"failing": sorted(failing), "missing": missing}
