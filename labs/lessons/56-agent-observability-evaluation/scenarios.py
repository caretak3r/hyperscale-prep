"""Scenarios for the Lesson 56 lab: trace assembly, sampling bias and cost."""
import labkit


def task_spans(tid, duration, n=20, start=0):
    spans = [{"span_id": tid + "-root", "trace_id": tid, "parent": None, "end_s": start + 2}]
    for i in range(n):
        spans.append({"span_id": "%s-s%02d" % (tid, i), "trace_id": tid, "parent": tid + "-root", "end_s": start + 2 + duration * (i + 1) / n})
    return spans


def baseline(impl):
    """Short tasks with default decision wait."""
    labkit.heading("Baseline: 5 short tasks (20 s each), decision_wait 30 s")
    spans = []
    for i in range(5):
        spans += task_spans("short-%d" % i, 20, start=i * 60)
    r = impl.assemble_traces(spans, 30)
    print("traces complete: %d of %d; fragments: %d" % (r["complete"], r["total_traces"], len(r["fragments"])))


def drill(impl):
    """Break it: long tasks, sampling bias, looping agent."""
    labkit.heading("Drill A: long agent tasks and decision_wait")
    rows = []
    for dur in (20, 300, 900):
        spans = []
        for i in range(5):
            spans += task_spans("task-%d" % i, dur, start=i * 1200)
        for wait in (30, 1200):
            r = impl.assemble_traces(spans, wait)
            rows.append(["%d s tasks" % dur, "%d s" % wait, "%d of %d" % (r["complete"], r["total_traces"]), len(r["fragments"])])
    labkit.table(rows, ["task length", "decision_wait", "complete traces", "fragment spans"])
    print("Late spans become fragments and show up as rootless traces in the backend.")

    labkit.heading("Drill B: spanmetrics before and after tail sampling")
    traces = [{"error": True, "count": 100}, {"error": False, "count": 9900}]
    rows = []
    for pos in ("before", "after"):
        m = impl.span_metrics(traces, 0.05, pos)
        rows.append([pos, "%.0f" % m["counted"], labkit.pct(m["error_rate"])])
    labkit.table(rows, ["spanmetrics position", "traces counted", "error rate"])
    print("True error rate is 1%. Keeping all errors and 5% of successes inflates the rate computed after sampling.")

    labkit.heading("Drill C: cost per task and a looping agent")
    prices = {"large": {"input": 3.0, "output": 15.0}, "small": {"input": 0.25, "output": 1.25}}
    tasks = [{"id": "support-%d" % i, "calls": [{"model": "small", "input_tokens": 6000, "output_tokens": 800}] * 4, "tool_sequence": ["lookup", "summarize"]} for i in range(1, 6)]
    tasks.append({"id": "research-1", "calls": [{"model": "large", "input_tokens": 40000, "output_tokens": 5000}] * 6, "tool_sequence": ["search", "read", "search", "write"]})
    tasks.append({"id": "loop-1", "calls": [{"model": "large", "input_tokens": 60000, "output_tokens": 2000}] * 400, "tool_sequence": ["fetch_url"] * 400})
    r = impl.task_costs(tasks, prices, budget_usd=1.0)
    labkit.table([[t["id"], "$%.3f" % r["costs"][t["id"]], "yes" if t["id"] in r["over_budget"] else "no", "yes" if t["id"] in r["loops"] else "no"] for t in tasks],
                 ["task", "cost", "over $1 budget", "loop detected"])
    print("total cost: $%.2f; mean cost per task: $%.2f" % (r["total"], r["total"] / len(tasks)))
    print("A per-task budget and a loop detector catch the looping task directly.")


def security(impl):
    """Hardening: telemetry data."""
    labkit.heading("Security: traces and prompts")
    rows = [("prompt and completion content", "not captured by default, opt-in per tenant", "ok"),
            ("prompt and completion content", "exported to a shared trace backend", "REVIEW"),
            ("PII", "redaction processor in the collector", "ok"),
            ("trace backend", "tenant-scoped access and retention limits", "ok"),
            ("red team results", "stored with restricted access", "ok")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: observability SLIs."""
    labkit.heading("SRE: SLIs from the lesson")
    lat = [0.8, 0.9, 1.1, 1.2, 1.4, 1.6, 2.0, 2.4, 3.1, 4.0]
    print("gen_ai.client.operation.duration p50 %.1f s, p99 %.1f s" % (labkit.percentile(lat, 50), labkit.percentile(lat, 99)))
    print("tool error ratio: search 0.4%, fetch_url 3.8%, create_ticket 0.2%")
    print("task success: 9,310 of 10,000 (%s)" % labkit.pct(0.931))
    print("trace pipeline completeness: 99,200 spans exported of 100,000 created (%s)" % labkit.pct(0.992))
    print("Example SLOs: 99% trace completeness; tool error ratio per tool under 1%; cost per task within budget.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
