"""Reference solution for the Lesson 7 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def _field(request, field):
    if field in ("path", "query"):
        return str(request.get(field, ""))
    if field.startswith("header:"):
        want = field.split(":", 1)[1].lower()
        for k, v in request.get("headers", {}).items():
            if k.lower() == want:
                return str(v)
    return ""


def evaluate_rules(request, rules):
    matched, block = [], False
    for r in rules:
        if r["contains"].lower() in _field(request, r["field"]).lower():
            matched.append(r["name"])
            if r.get("mode", "count") == "block":
                block = True
    return {"action": "block" if block else "allow", "matched": matched}


def rate_limit(state, client, now, rate, burst):
    b = state.get(client)
    if b is None:
        b = {"tokens": float(burst), "last": now}
        state[client] = b
    elapsed = max(0.0, now - b["last"])
    b["tokens"] = min(float(burst), b["tokens"] + elapsed * rate)
    b["last"] = now
    if b["tokens"] >= 1:
        b["tokens"] -= 1
        return True
    return False


import hmac


def origin_allows(headers, secret, locked):
    if not locked:
        return True
    token = ""
    for k, v in headers.items():
        if k.lower() == "x-edge-token":
            token = str(v)
    return hmac.compare_digest(token.encode(), secret.encode())
