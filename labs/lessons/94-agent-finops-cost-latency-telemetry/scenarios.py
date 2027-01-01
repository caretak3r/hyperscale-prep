"""Scenarios for the Lesson 94 lab: agent FinOps and cost/latency telemetry.

All amounts are illustrative. Simulates Temporal attempts, inference usage,
MCP tool charges and GPU allocation in memory.
"""
import hashlib
import hmac
import json

import labkit


def inf(event_id, tenant, case, out, inp=0, cached=0):
    return {"event_id": event_id, "tenant": tenant, "case": case, "kind": "inference",
            "input_tokens": inp, "cache_read_tokens": cached, "output_tokens": out}


def tool(event_id, tenant, case, cents):
    return {"event_id": event_id, "tenant": tenant, "case": case, "kind": "tool", "cents": cents}


EVENTS = [
    inf("run-a/1/1", "tenant-a", "case-1", 300),
    inf("run-a/2/1", "tenant-a", "case-2", 300),
    inf("run-b/1/1", "tenant-b", "case-3", 300),
    inf("run-c/1/1", "tenant-c", "case-4", 100),
    tool("run-a/3/1", "tenant-a", "case-1", 250),
]
TRAINING = [
    {"gpus": 8, "hours": 10, "cents_per_gpu_hour": 300},
    {"gpus": 8, "hours": 2, "cents_per_gpu_hour": 300},
]


def usd(cents):
    return "undefined" if cents is None else "$" + f"{cents / 100:.2f}"


def show_allocation(allocation):
    rows = [[k, usd(v)] for k, v in sorted(allocation.items())]
    rows.append(["total", usd(sum(allocation.values()))])
    labkit.table(rows, ["owner", "GPU cost"])


def baseline(impl):
    labkit.heading("Baseline: unique usage, shared GPU interval and unit costs")
    delivered = EVENTS + [dict(EVENTS[0])]
    unique = impl.dedupe(delivered)
    print(f"delivered={len(delivered)} unique={len(unique)}")
    allocation = impl.allocate(15000, 3000, unique)
    show_allocation(allocation)
    tools = sum(e["cents"] for e in unique if e["kind"] == "tool")
    costs = {"gpu": sum(allocation.values()), "tools": tools, "analyst": 2000}
    print(f"GPU + tools + analyst = {usd(sum(costs.values()))}")
    print("resolved cases: case-1, case-2, case-3")
    print("cost per resolved case:", usd(impl.cost_per_resolved(costs, ["case-1", "case-2", "case-3"])))
    print("training run:", usd(impl.training_cost(TRAINING, 1200)))

    # Two parallel tool calls; the critical path takes the longer one.
    spans = {"queue": 0.4, "prefill": 0.6, "decode": 2.0}
    parallel_tools = [1.5, 1.0]
    active = sum(spans.values()) + max(parallel_tools)
    print(f"latency: sum of spans={sum(spans.values()) + sum(parallel_tools):.1f}s "
          f"critical path={active:.1f}s total with human wait={active + 120:.1f}s")


def drill(impl):
    labkit.heading("Drill A: a retry consumes more GPU work")
    retry = inf("run-c/1/2", "tenant-c", "case-4", 200)
    events = impl.dedupe(EVENTS + [retry, dict(retry)])
    print(f"unique events after one retry and one redelivery: {len(events)}")
    show_allocation(impl.allocate(15000, 3000, events))

    labkit.heading("Drill B: billing from sampled traces")
    # Illustrative sampler retained only the first event.
    sampled = [EVENTS[0]]
    print("GPU usage events in full ledger:", sum(e["kind"] == "inference" for e in events))
    print("GPU usage events in sampled traces:", len(sampled))
    show_allocation(impl.allocate(15000, 3000, impl.dedupe(sampled)))
    print("The whole active cost is charged to tenant-a, although other tenants used the GPU.")

    labkit.heading("Drill C: conflicting redelivery and an idle interval")
    bad = dict(EVENTS[0], output_tokens=9999)
    try:
        impl.dedupe(EVENTS + [bad])
        print("conflicting event accepted")
    except ValueError as e:
        print("REJECT:", e)
    show_allocation(impl.allocate(15000, 3000, []))


ALLOWED = {
    "gen_ai.operation.name", "gen_ai.request.model", "gen_ai.usage.input_tokens",
    "gen_ai.usage.output_tokens", "mcp.method.name",
}


def redact(attributes):
    return {k: v for k, v in attributes.items() if k in ALLOWED}


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()


def security(impl):
    labkit.heading("Security: redact content and isolate tenant statements")
    attrs = {
        "gen_ai.operation.name": "chat",
        "gen_ai.request.model": "soc-triage",
        "gen_ai.usage.input_tokens": 100,
        "gen_ai.input.messages": "CANARY-PII analyst@example.invalid",
        "gen_ai.tool.call.arguments": "CANARY-SECRET",
        "new.unreviewed.field": "CANARY-UNKNOWN",
    }
    clean = redact(attrs)
    print("retained attributes:", ", ".join(sorted(clean)))
    print("canary remains:", "CANARY" in json.dumps(clean))

    allocation = impl.allocate(15000, 3000, impl.dedupe(EVENTS))
    for auth, requested in (("tenant-a", "tenant-a"), ("tenant-a", "tenant-b"), ("__idle__", "__idle__")):
        try:
            print("ALLOW:", impl.tenant_view(auth, requested, allocation))
        except PermissionError as e:
            print(f"REJECT {auth} -> {requested}: {e}")

    # Fixed key for a deterministic local demo only. Production uses managed keys.
    key = b"local-demo-key"
    signature = hmac.new(key, canonical(allocation), hashlib.sha256).hexdigest()
    changed = dict(allocation, **{"tenant-a": 0})
    for name, data in (("original ledger", allocation), ("modified ledger", changed)):
        actual = hmac.new(key, canonical(data), hashlib.sha256).hexdigest()
        print(f"{name}: signature valid={hmac.compare_digest(signature, actual)}")


def sre(impl):
    labkit.heading("SRE: ledger completeness, burn rate and reconciliation")
    # Synthetic counts for one interval.
    for name, total, failed in (("normal", 100000, 2), ("ledger outage", 100000, 300)):
        ratio = failed / total
        budget = 1 - 0.9999
        burn = ratio / budget
        status = "PAGE" if burn > 14.4 else "ok"
        print(f"{name}: completeness={labkit.pct(1 - ratio, 3)} burn={burn:.1f}x {status}")

    allocation = impl.allocate(15000, 3000, impl.dedupe(EVENTS))
    bill = 15500
    unattributed = 300
    difference = bill - sum(allocation.values()) - unattributed
    print(f"bill={usd(bill)} allocated={usd(sum(allocation.values()))} "
          f"unattributed={usd(unattributed)} unexplained={usd(difference)}")
    print(f"unexplained share={labkit.pct(abs(difference) / bill)}")

    last_success, now = 1000, 2200
    age = now - last_success
    print(f"ledger age={age}s stale={'yes' if age > 900 else 'no'}")
    print("no resolved cases:", usd(impl.cost_per_resolved({"failed": 100}, [])))


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
