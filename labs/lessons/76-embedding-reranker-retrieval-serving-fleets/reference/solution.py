"""Reference solution for the Lesson 76 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def recall_at_k(approx_results, exact_results, k):
    if not exact_results:
        return 0.0
    total = 0.0
    for a, e in zip(approx_results, exact_results):
        truth = set(e[:k])
        if not truth:
            continue
        total += len(truth & set(a[:k])) / len(truth)
    return total / len(exact_results)


def freshness_lag(writes, visible):
    lags, missing = {}, []
    for sid, t in writes.items():
        v = visible.get(sid)
        if v is None:
            missing.append(sid)
        else:
            lags[sid] = v - t
    vals = list(lags.values())
    return {"lags": lags, "max_lag": max(vals) if vals else 0.0, "mean_lag": sum(vals) / len(vals) if vals else 0.0,
            "missing": sorted(missing)}


def migration_plan(total_docs, docs_per_second, migrated_docs, new_index_complete=None):
    remaining = max(0, total_docs - migrated_docs)
    eta = remaining / docs_per_second if docs_per_second > 0 else None
    progress = min(1.0, migrated_docs / total_docs) if total_docs else 0.0
    can_switch = migrated_docs >= total_docs and new_index_complete is not False
    return {"remaining_docs": remaining, "eta_seconds": eta, "progress": progress, "can_switch": can_switch}
