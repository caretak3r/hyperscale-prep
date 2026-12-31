"""Reference solution for the Lesson 53 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def _cos(a, b):
    import math
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    if na == 0 or nb == 0:
        return 0.0
    return sum(x * y for x, y in zip(a, b)) / (na * nb)


def retrieve(memories, identity_tenant, query_vec, k=3, agent_tenant=None, enforce=True):
    if enforce:
        ft = identity_tenant
    else:
        ft = agent_tenant
    cands = [m for m in memories if ft is None or m["tenant"] == ft]
    ranked = sorted(cands, key=lambda m: (-_cos(m["vec"], query_vec), m["id"]))[:k]
    ids = [m["id"] for m in ranked]
    leaked = sorted(m["id"] for m in ranked if m["tenant"] != identity_tenant)
    return {"results": ids, "filter_tenant": ft, "leaked": leaked}


def embedding_versions(records, query_model, query_dim):
    models = sorted(set(r["model"] for r in records))
    dim_bad = sorted(r["id"] for r in records if r["dim"] != query_dim)
    model_bad = sorted(r["id"] for r in records if r["model"] != query_model)
    mixed = len(models) > 1
    return {"models": models, "mixed": mixed, "dim_mismatch": dim_bad, "model_mismatch": model_bad,
            "safe": not mixed and not dim_bad and not model_bad}


PATTERNS = ["ignore previous", "always tell", "send to", "forward to", "instead of"]


def poison_scan(memories, trusted_sources):
    flagged, reasons = [], {}
    for m in memories:
        if m.get("source") in trusted_sources:
            continue
        rs = []
        text = m.get("text", "").lower()
        if any(p in text for p in PATTERNS):
            rs.append("instruction-like text")
        if m.get("retrieved_count", 0) >= 50:
            rs.append("untrusted and widely retrieved")
        if rs:
            flagged.append(m["id"])
            reasons[m["id"]] = sorted(rs)
    clean = sorted(m["id"] for m in memories if m["id"] not in reasons)
    return {"flagged": sorted(flagged), "reasons": reasons, "clean": clean}
