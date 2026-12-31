"""Reference solution for the Lesson 56 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def assemble_traces(spans, decision_wait_s):
    roots = {s["trace_id"]: s for s in spans if s.get("parent") is None}
    traces, fragments = {}, []
    for s in spans:
        root = roots.get(s["trace_id"])
        if root is not None and s["end_s"] <= root["end_s"] + decision_wait_s:
            traces.setdefault(s["trace_id"], []).append(s["span_id"])
        else:
            fragments.append(s["span_id"])
    traces = {t: sorted(v) for t, v in traces.items()}
    complete = 0
    for t in roots:
        n = sum(1 for s in spans if s["trace_id"] == t)
        if len(traces.get(t, [])) == n:
            complete += 1
    return {"traces": traces, "fragments": sorted(fragments), "complete": complete, "total_traces": len(roots)}


def span_metrics(traces, keep_success_fraction, position):
    err = sum(t["count"] for t in traces if t.get("error"))
    ok = sum(t["count"] for t in traces if not t.get("error"))
    if position == "after":
        ok = ok * keep_success_fraction
    total = err + ok
    return {"error_rate": err / total if total else 0.0, "counted": total}


def _max_run(seq):
    best = run = 0
    prev = object()
    for x in seq:
        run = run + 1 if x == prev else 1
        prev = x
        best = max(best, run)
    return best


def task_costs(tasks, prices, budget_usd, loop_threshold=20):
    costs = {}
    for t in tasks:
        c = 0.0
        for call in t.get("calls", []):
            p = prices[call["model"]]
            c += call.get("input_tokens", 0) * p["input"] / 1e6 + call.get("output_tokens", 0) * p["output"] / 1e6
        costs[t["id"]] = c
    over = sorted(i for i, c in costs.items() if c > budget_usd)
    loops = sorted(t["id"] for t in tasks if _max_run(t.get("tool_sequence", [])) >= loop_threshold)
    return {"costs": costs, "over_budget": over, "loops": loops, "total": sum(costs.values())}
