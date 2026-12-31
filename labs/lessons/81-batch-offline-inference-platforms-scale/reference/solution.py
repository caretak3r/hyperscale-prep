"""Reference solution for the Lesson 81 lab.

Run it with REFERENCE=1, for example make test-reference or make drill REFERENCE=1.
"""


def deadline_ratio(remaining_tokens, fleet_tokens_per_s, remaining_window_s):
    if fleet_tokens_per_s <= 0 or remaining_window_s <= 0:
        raise ValueError("throughput and window must be positive")
    return (remaining_tokens / fleet_tokens_per_s) / remaining_window_s


def preemption_waste(replayed_s, total_s):
    if total_s <= 0:
        raise ValueError("total must be positive")
    return replayed_s / total_s


def poison_pill(record, max_retries, max_output_tokens):
    if record.get("oom"):
        return "quarantine"
    if record.get("retries", 0) >= max_retries:
        return "quarantine"
    if record.get("finished"):
        return "done"
    if record.get("output_tokens", 0) >= max_output_tokens:
        return "quarantine"
    return "retry"


def dedupe(rows):
    best = {}
    for r in rows:
        k = (r["batch_id"], r["custom_id"])
        if k not in best or r["attempt"] > best[k]["attempt"]:
            best[k] = r
    return [best[k] for k in sorted(best)]


def cache_key(tenant_salt, prefix_hash, tokens):
    if not tenant_salt:
        raise ValueError("tenant_salt is required")
    return f"{tenant_salt}:{prefix_hash}:{len(tokens)}"
