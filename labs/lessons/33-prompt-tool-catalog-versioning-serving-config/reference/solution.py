"""Reference solution for the Lesson 33 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


import hashlib
import json


def bundle_digest(bundle):
    data = json.dumps(bundle, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def drift_report(pods, desired_by_cell):
    drifted, unresolved = [], set()
    for p in pods:
        want = desired_by_cell.get(p["cell"])
        if want is None:
            unresolved.add(p["cell"])
            drifted.append(p["pod"])
        elif p["running_digest"] != want:
            drifted.append(p["pod"])
    return {"drifted": sorted(drifted), "unresolved_cells": sorted(unresolved), "drift_ratio": len(drifted) / len(pods) if pods else 0.0}


def rollback_plan(history, current, revert_bundle=True):
    idx = [h["release"] for h in history].index(current)
    if idx == 0:
        return None
    prev, cur = history[idx - 1], history[idx]
    w = prev["weights_digest"]
    b = prev["bundle_digest"] if revert_bundle else cur["bundle_digest"]
    consistent = any(h["weights_digest"] == w and h["bundle_digest"] == b for h in history)
    return {"weights_digest": w, "bundle_digest": b, "consistent": consistent}
