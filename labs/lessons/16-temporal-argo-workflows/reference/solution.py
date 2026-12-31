"""Reference solution for the Lesson 16 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def run_with_retries(activity, max_attempts=5, initial_interval=1.0, backoff=2.0, deadline=60.0):
    elapsed, attempt = 0.0, 0
    while True:
        attempt += 1
        elapsed += 1.0
        try:
            result = activity(attempt)
            return {"ok": True, "result": result, "attempts": attempt, "elapsed": elapsed}
        except Exception:
            pass
        if attempt >= max_attempts:
            return {"ok": False, "result": None, "attempts": attempt, "elapsed": elapsed, "reason": "max_attempts"}
        wait = initial_interval * backoff ** (attempt - 1)
        if elapsed + wait > deadline:
            return {"ok": False, "result": None, "attempts": attempt, "elapsed": elapsed, "reason": "deadline"}
        elapsed += wait


def idempotent_apply(store, key, effect):
    if key in store["applied"]:
        return store["applied"][key]
    result = effect()
    store["applied"][key] = result
    store["log"].append(key)
    return result


def promotion_gate(history):
    if any(h["step"] == "promote" and h["status"] == "Succeeded" for h in history):
        return "ALREADY_PROMOTED"
    validates = [h for h in history if h["step"] == "validate"]
    if validates and validates[-1]["status"] == "Succeeded":
        return "PROMOTE"
    return "BLOCK"
