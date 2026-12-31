"""Scenarios for the Lesson 91 lab: closed-loop retraining and data flywheels.

Simulates feedback records and model scores with simple arithmetic. It does not
train a model or run a feature store. Scores are synthetic.
"""
import random

import labkit


def feedback(poison_share=0.0, seed=91, n=2000):
    rng = random.Random(seed)
    records = []
    for i in range(n):
        if rng.random() < poison_share:
            source = "attacker"
            label = "benign"  # attacker labels malicious alerts as benign
            reviewed = "malicious" if rng.random() < 0.9 else "benign"
        else:
            source = rng.choice(["analyst-1", "analyst-2", "analyst-3", "analyst-4", "auto"])
            truth = rng.choice(["benign", "malicious"])
            label = truth if rng.random() < 0.95 else ("benign" if truth == "malicious" else "malicious")
            reviewed = truth if rng.random() < 0.3 else None
        records.append({"id": i, "source": source, "label": label, "reviewed": reviewed})
    return records


def baseline(impl):
    labkit.heading("Baseline: feedback label quality from analyst review")
    recs = feedback()
    reviewed = sum(1 for r in recs if r["reviewed"] is not None)
    print(f"records={len(recs)} reviewed={reviewed} agreement={impl.label_quality(recs):.3f}")
    print("Only reviewed records measure label quality; unreviewed feedback can still be wrong.")


def drill(impl):
    labkit.heading("Drill: label poisoning in the feedback loop")
    rows = []
    for share in (0.0, 0.05, 0.2):
        recs = feedback(share)
        kept, dropped = impl.poison_filter(recs, max_per_source=500)
        # synthetic model score: poisoned labels teach the model to miss attacks
        poisoned_kept = sum(1 for r in kept if r["source"] == "attacker")
        score_raw = 0.92 - 0.6 * share
        score_filtered = 0.92 - 0.6 * (poisoned_kept / max(len(kept), 1))
        rows.append([share, round(impl.label_quality(recs), 3), len(recs) - len(kept),
                     round(score_raw, 3), round(score_filtered, 3)])
    labkit.table(rows, ["poison share", "review agreement", "dropped by cap", "score unfiltered", "score filtered"])
    print("A flywheel learns from whoever writes the feedback. Cap each source and review samples.")


def security(impl):
    labkit.heading("Security: per-source caps")
    recs = feedback(0.2)
    kept, dropped = impl.poison_filter(recs, 500)
    counts = {}
    for r in kept:
        counts[r["source"]] = counts.get(r["source"], 0) + 1
    labkit.table([[s, c, dropped.get(s, 0)] for s, c in sorted(counts.items())], ["source", "kept", "dropped"])
    print("Also strip secrets and customer data from feedback before it enters the training set.")


def sre(impl):
    labkit.heading("SRE: retraining triggers and promotion gate (simulated)")
    rows = []
    for labels, drift in ((200, 0.02), (1200, 0.02), (200, 0.25)):
        rows.append([labels, drift, "retrain" if impl.should_retrain(labels, drift, 1000, 0.2) else "wait"])
    labkit.table(rows, ["new labels", "drift", "decision"])
    print()
    rows = []
    for label, cand, champ, ok in (("better overall", 0.925, 0.918, True), ("tiny gain", 0.920, 0.918, True),
                                   ("better overall, rare-attack slice worse", 0.930, 0.918, False)):
        rows.append([label, cand, champ, impl.promote(cand, champ, 0.005, ok)])
    labkit.table(rows, ["candidate", "score", "champion", "gate"])
    print("Track time from feedback to promoted model, and the share of promotions rolled back.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
