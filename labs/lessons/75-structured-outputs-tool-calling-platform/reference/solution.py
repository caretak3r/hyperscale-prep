"""Reference solution for the Lesson 75 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def valid_json_for_schema(text, schema, finish_reason="stop"):
    import json
    if finish_reason == "length":
        return {"valid": False, "reason": "truncated"}
    try:
        obj = json.loads(text)
    except Exception:
        return {"valid": False, "reason": "not json"}
    if not isinstance(obj, dict):
        return {"valid": False, "reason": "not object"}
    if any(k not in obj for k in schema):
        return {"valid": False, "reason": "missing fields"}
    if any(k not in schema for k in obj):
        return {"valid": False, "reason": "extra fields"}
    for k, t in schema.items():
        v = obj[k]
        if t is int and isinstance(v, bool):
            return {"valid": False, "reason": "wrong type"}
        if not isinstance(v, t):
            return {"valid": False, "reason": "wrong type"}
    return {"valid": True, "reason": "ok"}


def grammar_cache(schema_ids, capacity, compile_ms=50.0, hit_ms=0.5):
    cache = []
    hits = misses = evictions = 0
    total = 0.0
    for s in schema_ids:
        if s in cache:
            hits += 1
            total += hit_ms
            cache.remove(s)
        else:
            misses += 1
            total += compile_ms
        cache.append(s)
        if len(cache) > capacity:
            cache.pop(0)
            evictions += 1
    n = len(schema_ids)
    return {"hits": hits, "misses": misses, "evictions": evictions, "total_ms": total, "miss_rate": misses / n if n else 0.0}


def classify_tool_call(response, tools):
    import json
    if response.get("finish_reason") == "length":
        return "truncated"
    calls = response.get("tool_calls") or []
    if calls:
        for c in calls:
            name = c.get("name")
            if name not in tools:
                return "invalid_args"
            args = c.get("arguments")
            text = json.dumps(args) if isinstance(args, dict) else str(args)
            if not valid_json_for_schema(text, tools[name])["valid"]:
                return "invalid_args"
        return "parsed"
    content = response.get("content") or ""
    if any(m in content for m in ("<tool_call>", "[TOOL_CALLS]", "<|tool_call|>")):
        return "leaked"
    return "no_call"
