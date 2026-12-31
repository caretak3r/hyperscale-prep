"""Reference solution for the Lesson 82 lab.

Run it with REFERENCE=1, for example make test-reference or make drill REFERENCE=1.
"""


def fp8_compatible(checkpoint_format, device_format, recalibrated):
    return checkpoint_format == device_format or bool(recalibrated)


def _usable(pool, certified):
    return pool.get("ready", False) and pool.get("free", 0) > 0 and pool["name"] in certified


def place(request, pools):
    certified = request.get("certified", [])
    session_pool = request.get("session_pool")
    if session_pool:
        for p in pools:
            if p["name"] == session_pool and _usable(p, certified):
                return p["name"]
        return None
    for p in pools:
        if _usable(p, certified):
            return p["name"]
    return None


def compile_cache_ready(pool, cache):
    if not pool.get("needs_aot_cache", False):
        return True
    return (cache.get("warm") is True and cache.get("read_only") is True
            and cache.get("compiler_version") == pool.get("compiler_version"))


def isolation_ok(pool, tenant_isolation_required):
    if not tenant_isolation_required:
        return True
    return pool.get("isolation") in ("mig", "partition")
