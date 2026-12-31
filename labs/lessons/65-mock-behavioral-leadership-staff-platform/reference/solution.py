"""Reference solution for the Lesson 65 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def check_story(story):
    missing = sorted(f for f in ("situation", "task", "action", "result", "learning") if len((story.get(f) or "").strip()) < 20)
    i = story.get("i_statements", 0)
    we = story.get("we_statements", 0)
    if i >= 2 and i >= we:
        own = "strong"
    elif i >= 1:
        own = "shared"
    else:
        own = "weak"
    slo = bool(story.get("slo_impact"))
    return {"missing": missing, "ownership": own, "slo_impact": slo, "complete": not missing and own != "weak" and slo}


def story_length(story, words_per_minute=130, max_minutes=4):
    words = sum(len((story.get(f) or "").split()) for f in ("situation", "task", "action", "result", "learning"))
    minutes = round(words / words_per_minute, 1)
    verdict = "too short" if minutes < 1.0 else ("too long" if minutes > max_minutes else "ok")
    return {"words": words, "minutes": minutes, "verdict": verdict}


DEFAULT_WEIGHTS = {"structure": 20, "ownership": 20, "impact": 20, "leadership": 20, "reflection": 20}


def score_behavioral(scores, weights=None):
    w = weights or DEFAULT_WEIGHTS
    total = round(sum(w[k] * scores.get(k, 1) / 4 for k in w), 1)
    reasons = []
    if total < 70:
        reasons.append("total below 70")
    for k in sorted(scores):
        if scores[k] == 1:
            reasons.append("dimension scored 1: " + k)
    return {"total": total, "pass": not reasons, "reasons": sorted(reasons)}
