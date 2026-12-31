"""Scenarios for the Lesson 75 lab: structured outputs, grammar caches and tool-call outcomes."""
import random

import labkit

SCHEMA = {"name": str, "replicas": int, "healthy": bool}
TOOLS = {"scale": {"name": str, "replicas": int}, "restart": {"name": str}}


def baseline(impl):
    """Normal structured traffic."""
    labkit.heading("Baseline: structured responses checked against the schema")
    rows = []
    for text, fr in [('{"name": "web", "replicas": 3, "healthy": true}', "stop"),
                     ('Here is the JSON: {"name": "web", "replicas": 3}', "stop"),
                     ('{"name": "web", "replicas": 3, "healthy": tr', "length")]:
        r = impl.valid_json_for_schema(text, SCHEMA, fr)
        rows.append([text[:48], fr, "valid" if r["valid"] else "invalid", r["reason"]])
    labkit.table(rows, ["response", "finish_reason", "result", "reason"])
    rng = random.Random(1)
    ids = [rng.randrange(20) for _ in range(1000)]
    c = impl.grammar_cache(ids, 64)
    print("grammar cache, 20 schemas, capacity 64: hits %d, misses %d, miss rate %s, total %.0f ms" % (
        c["hits"], c["misses"], labkit.pct(c["miss_rate"]), c["total_ms"]))


def drill(impl):
    """Break it: schema floods and parser drift."""
    labkit.heading("Drill A: a tenant floods the grammar cache with new schemas")
    rng = random.Random(2)
    normal = [rng.randrange(20) for _ in range(1000)]
    rows = []
    for flood in (0, 50, 200, 1000):
        ids = list(normal)
        for i in range(flood):
            pos = rng.randrange(len(ids) + 1)
            ids.insert(pos, 10000 + i)
        c = impl.grammar_cache(ids, 64)
        rows.append([flood, c["misses"], c["evictions"], labkit.pct(c["miss_rate"]), "%.0f" % c["total_ms"]])
    labkit.table(rows, ["new schemas in flood", "misses", "evictions", "miss rate", "total compile ms"])
    print("Capacity 64, compile 50 ms, hit 0.5 ms. Each evicted neighbor schema pays a compile again on its next use.")

    labkit.heading("Drill B: tool-call parser outcomes")
    responses = [
        ("good call", {"tool_calls": [{"name": "scale", "arguments": '{"name": "web", "replicas": 3}'}]}),
        ("unknown tool", {"tool_calls": [{"name": "delete_all", "arguments": "{}"}]}),
        ("bad arguments", {"tool_calls": [{"name": "scale", "arguments": '{"name": "web", "replicas": "three"}'}]}),
        ("markup leaked into content", {"content": '<tool_call>{"name": "restart", "arguments": {"name": "api"}}</tool_call>'}),
        ("plain answer", {"content": "A pod is the smallest deployable unit."}),
        ("cut off by max tokens", {"tool_calls": [{"name": "scale", "arguments": '{"name": "we'}], "finish_reason": "length"}),
    ]
    rows = []
    for label, resp in responses:
        o = impl.classify_tool_call(resp, TOOLS)
        rows.append([label, o, "HTTP 200"])
    labkit.table(rows, ["response", "outcome", "status"])
    print("Every response above returned HTTP 200. Only the gateway outcome tells parsed calls from leaked or invalid ones.")

    labkit.heading("Drill C: parser drift after a template change")
    before = {"parsed": 980, "leaked": 0, "invalid_args": 15}
    after = {"parsed": 610, "leaked": 370, "invalid_args": 15}
    rows = []
    for label, c in (("before", before), ("after template change", after)):
        denom = c["parsed"] + c["leaked"] + c["invalid_args"]
        rows.append([label, c["parsed"], c["leaked"], c["invalid_args"], labkit.pct(c["parsed"] / denom)])
    labkit.table(rows, ["period", "parsed", "leaked", "invalid_args", "parse success"])


def security(impl):
    """Hardening: schemas and tool outputs."""
    labkit.heading("Security: schemas and tool calls")
    rows = [("schema admission", "limit size, nesting depth and regex complexity", "ok"),
            ("schema admission", "any schema compiled without limits", "REVIEW"),
            ("new-schema rate", "per-tenant rate limit at the gateway", "ok"),
            ("chat templates", "request-supplied chat templates disabled", "ok"),
            ("tool parser plugins", "loaded only from signed images", "ok"),
            ("tool execution", "arguments validated and authorized before running the tool", "ok"),
            ("tool execution", "schema-valid arguments executed without authorization", "REVIEW")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: parse success and validity."""
    labkit.heading("SRE: SLIs from the lesson")
    parsed, leaked, invalid = 970, 4, 26
    print("tool-call parse success: %s (parsed %d, leaked %d, invalid args %d)" % (labkit.pct(parsed / (parsed + leaked + invalid)), parsed, leaked, invalid))
    print("structured response validity: valid 1,940, truncated 35, invalid 25 of 2,000 (%s valid)" % labkit.pct(1940 / 2000))
    print("cold-compile tax: structured TTFT p95 910 ms vs unstructured 260 ms on the same pool (illustrative)")
    print("Example SLOs: tool-call parse success >= 99%; leaked markup rate about 0; truncation share within target.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
