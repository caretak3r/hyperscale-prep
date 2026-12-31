"""Lesson 82 lab: functions you write.

Implement each TODO, then run make test. The reference implementation is in
reference/solution.py; make test-reference checks it.
"""


def fp8_compatible(checkpoint_format, device_format, recalibrated):
    """TODO 1: Return True if an FP8 checkpoint can run on a device.

    If checkpoint_format == device_format, return True.
    Otherwise return True only if recalibrated is True.
    Example formats: "E4M3FN" (H100), "E4M3FNUZ" (MI300X).
    """
    raise NotImplementedError("TODO 1: implement fp8_compatible in exercises.py")


def place(request, pools):
    """TODO 2: Choose a silicon pool for a serving request.

    request has keys certified (list of pool names the model is certified on) and
    session_pool (pool name of an earlier turn, or None).
    pools is a list of dicts with name, free (accelerators) and ready (bool).
    Rules, in order:
      1. If session_pool is set, use it only if that pool is ready, has free > 0 and is
         certified; otherwise return None (never move a session across vendors).
      2. Otherwise pick the first pool in list order that is ready, has free > 0 and is certified.
      3. If none fits, return None.
    """
    raise NotImplementedError("TODO 2: implement place in exercises.py")


def compile_cache_ready(pool, cache):
    """TODO 3: Return True if a TPU/Trainium pool may autoscale.

    cache has keys warm (bool), read_only (bool) and compiler_version.
    pool has key compiler_version.
    Ready only if warm and read_only are True and the compiler versions match.
    NVIDIA and AMD pools (pool["needs_aot_cache"] is False) are always ready.
    """
    raise NotImplementedError("TODO 3: implement compile_cache_ready in exercises.py")


def isolation_ok(pool, tenant_isolation_required):
    """TODO 4: Return True if the pool's isolation meets the requirement.

    pool["isolation"] is one of "mig", "partition", "time-slicing", "none".
    If tenant_isolation_required is False, return True.
    Otherwise return True only for "mig" or "partition".
    """
    raise NotImplementedError("TODO 4: implement isolation_ok in exercises.py")
