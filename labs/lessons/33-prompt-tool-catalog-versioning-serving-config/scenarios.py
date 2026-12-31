"""Scenarios for the Lesson 33 lab: bundle digests, drift and rollback."""
import labkit

B1 = {"prompt": "You are a helpful support agent.", "template": "chatml-v1", "tools": [{"name": "lookup_order"}, {"name": "refund"}],
      "config": {"temperature": 0.2, "max_tokens": 512}}


def baseline(impl):
    """Digest a bundle and change one field."""
    labkit.heading("Baseline: bundle digests")
    d1 = impl.bundle_digest(B1)
    reordered = {"config": {"max_tokens": 512, "temperature": 0.2}, "tools": B1["tools"], "template": "chatml-v1", "prompt": B1["prompt"]}
    tweaked = dict(B1, prompt="You are a helpful, concise support agent.")
    labkit.table([["bundle v1", d1[:16]], ["same content, different key order", impl.bundle_digest(reordered)[:16]],
                  ["prompt tweak", impl.bundle_digest(tweaked)[:16]]], ["bundle", "digest (first 16 hex)"])
    print("Canonical JSON makes key order irrelevant, while a one-word prompt change produces a new digest.")


def pods_for(cell, digest, n):
    return [{"pod": "%s-%d" % (cell, i), "cell": cell, "running_digest": digest} for i in range(n)]


def drill(impl):
    """Break it: partial rollout, missing cell override, and weights-only rollback."""
    d1 = impl.bundle_digest(B1)[:12]
    d2 = impl.bundle_digest(dict(B1, prompt="You are a helpful, concise support agent."))[:12]
    labkit.heading("Drill A: rollout in progress")
    pods = pods_for("cell-a", d2, 3) + pods_for("cell-b", d2, 2) + [{"pod": "cell-b-2", "cell": "cell-b", "running_digest": d1}]
    r = impl.drift_report(pods, {"cell-a": d2, "cell-b": d2})
    labkit.table([[p["pod"], p["cell"], p["running_digest"]] for p in pods], ["pod", "cell", "running digest"])
    print("drifted: %s; drift ratio %s" % (r["drifted"], labkit.pct(r["drift_ratio"])))

    labkit.heading("Drill B: cell-c has no desired bundle after promotion")
    pods = pods_for("cell-a", d2, 2) + pods_for("cell-b", d2, 2) + pods_for("cell-c", d1, 2)
    r = impl.drift_report(pods, {"cell-a": d2, "cell-b": d2})
    print("drifted: %s; unresolved cells: %s; drift ratio %s" % (r["drifted"], r["unresolved_cells"], labkit.pct(r["drift_ratio"])))
    print("A cell without the new bundle keeps serving the old prompt while the fleet looks promoted.")

    labkit.heading("Drill C: rollback")
    history = [{"release": "r1", "weights_digest": "w-aaa", "bundle_digest": d1},
               {"release": "r2", "weights_digest": "w-bbb", "bundle_digest": d2}]
    rows = []
    for label, rb in (("weights and bundle", True), ("weights only", False)):
        p = impl.rollback_plan(history, "r2", revert_bundle=rb)
        rows.append([label, p["weights_digest"], p["bundle_digest"], p["consistent"]])
    labkit.table(rows, ["rollback", "weights", "bundle", "matches a released pair"])
    print("Reverting only weights leaves the new prompt in place, a combination that was never evaluated.")


def security(impl):
    """Hardening: catalog integrity and tool allowlists."""
    labkit.heading("Security: prompt and tool catalog")
    rows = [("bundle", "signed, digest pinned", "ok"),
            ("bundle", "mutable label prod", "REVIEW"),
            ("tool allowlist", "bound to toolset digest", "ok"),
            ("tool allowlist", "floating schema from registry", "REVIEW"),
            ("catalog repo", "protected branch, reviewed changes", "ok"),
            ("shadow traffic", "side-effect tools stubbed", "ok"),
            ("shadow traffic", "refund tool live", "REVIEW")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: resolution success, drift and rollout speed."""
    labkit.heading("SRE: SLIs from the lesson")
    print("config resolution success: %s (99,940 of 100,000 requests)" % labkit.pct(99940 / 100000))
    d2 = impl.bundle_digest(B1)[:12]
    pods = pods_for("cell-a", d2, 4) + pods_for("cell-b", d2, 4)
    r = impl.drift_report(pods, {"cell-a": d2, "cell-b": d2})
    print("drifted pods after rollout: %s" % labkit.pct(r["drift_ratio"]))
    print("rollout p95 from label move to all pods on new digest: 6 min")
    print("Example SLOs: config resolution success 99.99%; zero drifted pods 15 min after rollout; rollout p95 within 10 min.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
