"""Scenarios for the Lesson 93 lab: model and agent registries and regional release gates.

Simulates bundle digests, aliases, gates and rollbacks in memory. It does not
run MLflow, a registry, Argo Rollouts or a cluster.
"""
import labkit

BUNDLE = {"weights": "soc-triage-w17", "prompt": "triage-prompt-v5", "tools": "tools-v3", "config": "serve-v2"}


def baseline(impl):
    labkit.heading("Baseline: one digest covers everything that changes behavior")
    rows = [["released bundle", impl.bundle_digest(BUNDLE)[:16]]]
    for key, value in (("prompt", "triage-prompt-v6"), ("tools", "tools-v4"), ("weights", "soc-triage-w18")):
        rows.append([f"changed {key}", impl.bundle_digest(dict(BUNDLE, **{key: value}))[:16]])
    labkit.table(rows, ["bundle", "sha256 (first 16)"])
    print("A prompt-only change is a new bundle and needs its own evaluation.")


def drill(impl):
    labkit.heading("Drill A: alias moves during a rollout")
    aliases = {"champion-eu": "sha256:aaaa"}
    pinned = impl.resolve_alias(aliases, "champion-eu")
    aliases["champion-eu"] = "sha256:bbbb"
    print(f"release resolved champion-eu -> {pinned}")
    print(f"alias now points to {aliases['champion-eu']}")
    print("Pods that restart mid-rollout and re-read the alias would load a different bundle.")
    print(f"Pods pinned to the resolved digest keep running {pinned}.")

    labkit.heading("Drill B: overall score improves, one segment regresses")
    champion = {"en": 0.90, "de": 0.86, "ja": 0.84, "l4-gpu": 0.88}
    cases = [
        ("better everywhere", {"en": 0.92, "de": 0.87, "ja": 0.85, "l4-gpu": 0.89}),
        ("better overall, ja worse", {"en": 0.95, "de": 0.90, "ja": 0.78, "l4-gpu": 0.90}),
        ("missing segment", {"en": 0.95, "de": 0.90, "l4-gpu": 0.90}),
    ]
    rows = []
    for label, cand in cases:
        overall = sum(cand.values()) / len(cand)
        rows.append([label, round(overall, 3), impl.gate(cand, champion, list(champion), 0.01)])
    labkit.table(rows, ["candidate", "mean score", "gate"])
    print(f"champion mean score={sum(champion.values()) / len(champion):.3f}")


def security(impl):
    labkit.heading("Security: shadow traffic and signing")
    rows = [
        ["shadow in same region, own identity, mocked tools", "ok"],
        ["shadow copies EU traffic to US region", "REJECT: residency"],
        ["shadow agent uses production tool credentials", "REJECT: can isolate hosts or send email"],
        ["serve unsigned bundle", "REJECT: verify signature before loading weights"],
    ]
    labkit.table(rows, ["setup", "verdict"])
    print("Separate identities for build, evaluate, sign and serve.")


def sre(impl):
    labkit.heading("SRE: rollback target selection")
    history = ["d1", "d2", "d3", "d4"]
    rows = []
    for bad, q in (("d4", set()), ("d4", {"d3"}), ("d4", {"d2", "d3"}), ("d1", set())):
        rows.append([bad, ", ".join(sorted(q)) or "-", impl.rollback_target(history, bad, q)])
    labkit.table(rows, ["bad digest", "quarantined", "rollback target"])
    print("Quarantine the bad digest so GitOps cannot redeploy it. Rolling back does not undo agent actions.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
