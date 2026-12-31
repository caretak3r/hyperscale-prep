"""Reference solution for the Lesson 91 lab.

Run it with REFERENCE=1, for example make test-reference or make drill REFERENCE=1.
"""


def label_quality(records):
    reviewed = [r for r in records if r.get("reviewed") is not None]
    if not reviewed:
        return 1.0
    agree = sum(1 for r in reviewed if r["label"] == r["reviewed"])
    return agree / len(reviewed)


def poison_filter(records, max_per_source):
    seen = {}
    kept = []
    dropped = {}
    for r in records:
        s = r["source"]
        if seen.get(s, 0) < max_per_source:
            seen[s] = seen.get(s, 0) + 1
            kept.append(r)
        else:
            dropped[s] = dropped.get(s, 0) + 1
    return kept, dropped


def should_retrain(new_labels, drift, min_labels, drift_threshold):
    return new_labels >= min_labels or drift >= drift_threshold


def promote(candidate_score, champion_score, min_gain, slices_ok):
    if candidate_score >= champion_score + min_gain and slices_ok:
        return "promote"
    return "keep-champion"
