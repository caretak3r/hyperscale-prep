"""Scenarios for the Lesson 95 lab: autonomy graduation and kill switches.

All thresholds, tenants and actions are illustrative. Nothing here calls a
real tool or changes a cluster.
"""
import copy
import hashlib
import hmac

import labkit

BUNDLE = "soc-agent-v1"
LIMITS = {"max_steps": 10, "max_tokens": 4000, "repeats": 3}


def evidence(cases, errors=0, **changes):
    e = {"cases": cases, "errors": errors, "critical": 0,
         "bundle": BUNDLE, "risk": "reversible"}
    e.update(changes)
    return e


def action(tenant="tenant-a", tool="close_case", resource="case-1", bundle=BUNDLE):
    return {"tenant": tenant, "tool": tool, "resource": resource, "bundle": bundle}


def control(kills=(), refreshed_at=100.0):
    return {"refreshed_at": refreshed_at,
            "kills": [{"scope": s, "value": v} for s, v in kills]}


def approval(impl, act, approver="analyst-1", expires_at=160.0):
    return {
        "action_digest": hashlib.sha256(impl.canonical(act)).hexdigest(),
        "approver": approver,
        "authorized_approvers": ["analyst-1", "analyst-2"],
        "expires_at": expires_at,
    }


def checkpoint(chain):
    return {"length": len(chain), "hash": chain[-1]["hash"] if chain else "0" * 64}


def baseline(impl):
    labkit.heading("Baseline: evidence-backed graduation and one approved action")
    rows = []
    cases = [
        ("small sample", evidence(20)),
        ("reviewed cases", evidence(300, 1)),
        ("too many errors", evidence(300, 3)),
        ("irreversible", evidence(1000, risk="irreversible")),
        ("critical error", evidence(1000, critical=1)),
        ("new release", evidence(1000, bundle="soc-agent-v2")),
    ]
    for name, e in cases:
        upper = impl.error_upper(e["errors"], e["cases"])
        rows.append([name, e["cases"], e["errors"], labkit.pct(upper),
                     impl.graduate(e, BUNDLE)])
    labkit.table(rows, ["evidence", "cases", "errors", "upper bound", "mode"])

    chain = []
    act = action()
    mode = impl.graduate(evidence(20), BUNDLE)
    results = [
        ("no approval", impl.decide(act, "tenant-a", control(), 100.1, mode)),
        ("approved", impl.decide(act, "tenant-a", control(), 100.1, mode, approval(impl, act))),
        ("graduated", impl.decide(act, "tenant-a", control(), 100.1,
                                  impl.graduate(evidence(300, 1), BUNDLE))),
        ("tenant killed", impl.decide(act, "tenant-a", control([("tenant", "tenant-a")]),
                                      100.1, "auto")),
        ("other tenant", impl.decide(action("tenant-b"), "tenant-b",
                                     control([("tenant", "tenant-a")]), 100.1, "auto")),
    ]
    print()
    for name, result in results:
        print(f"{name}: {result}")
        impl.append_audit(chain, {"type": "decision", "case": name, "result": result})
    print(f"audit entries={len(chain)} verified={impl.verify_audit(chain, checkpoint(chain))}")


def drill(impl):
    labkit.heading("Drill A: kill propagation across simulated gateway replicas")
    # Illustrative logical times in seconds after the operator presses stop.
    deliveries = {"eu-1": 0.08, "eu-2": 0.15, "us-1": 0.30, "us-2": None}
    rows = []
    for replica, delivered in deliveries.items():
        states = []
        for t in (0.10, 0.25, 0.40, 0.75):
            if delivered is not None and t >= delivered:
                # Connected replicas also receive heartbeats; disconnected ones don't.
                c = control([("global", "*")], refreshed_at=100.0 + t)
            else:
                c = control([], refreshed_at=100.0)
            states.append(impl.decide(action(), "tenant-a", c, 100.0 + t, "auto"))
        rows.append([replica, "disconnected" if delivered is None else f"{delivered:.2f}s", *states])
    labkit.table(rows, ["replica", "delivery", "0.10s", "0.25s", "0.40s", "0.75s"])
    print("A disconnected replica may act until its control-state lease expires.")

    labkit.heading("Drill B: a looping agent trips the circuit breaker")
    history = []
    for i in range(12):
        state = impl.breaker(history, LIMITS)
        if state != "closed":
            print(f"breaker={state} after {len(history)} executed steps")
            break
        history.append({"action": "close_case:case-1", "tokens": 300})
    history = [{"action": f"close_case:case-{i}", "tokens": 1000} for i in range(4)]
    print("distinct actions with 4000 tokens:", impl.breaker(history, LIMITS))
    history = [{"action": f"close_case:case-{i}", "tokens": 100} for i in range(10)]
    print("ten distinct actions:", impl.breaker(history, LIMITS))

    labkit.heading("Drill C: approval changes and a new model release")
    act = action()
    ok = approval(impl, act)
    changed = dict(act, resource="case-2")
    print("changed resource:", impl.decide(changed, "tenant-a", control(), 100.1, "approval", ok))
    print("expired approval:", impl.decide(act, "tenant-a", control(refreshed_at=160.0),
                                           160.0, "approval", ok))
    print("missing control state:", impl.decide(act, "tenant-a", None, 100.1, "auto"))
    print("new bundle:", impl.graduate(evidence(1000), "soc-agent-v2"))


# Fixed demonstration keys only. Production uses separate managed signing keys.
DEMO_CHECKPOINT_KEY = b"local-checkpoint-demo-key"
DEMO_MODEL_KEY = b"local-model-demo-key"


def sign(key, obj):
    import json
    data = obj if isinstance(obj, bytes) else json.dumps(
        obj, sort_keys=True, separators=(",", ":")).encode()
    return hmac.new(key, data, hashlib.sha256).hexdigest()


def rebuild(impl, chain):
    # An attacker with write access can recompute an unkeyed hash chain.
    new = []
    for entry in chain:
        impl.append_audit(new, entry["event"])
    return new


def security(impl):
    labkit.heading("Security A: tamper-evident audit trail")
    chain = []
    secret = b"CANARY-SECRET synthetic tool argument"
    # Store no raw argument: use a keyed digest only if correlation is required.
    argument_digest = sign(b"regional-demo-key", secret)
    for event in (
        {"type": "promotion", "bundle": BUNDLE, "mode": "auto"},
        {"type": "intent", "tenant": "tenant-a", "args_hmac": argument_digest},
        {"type": "result", "tenant": "tenant-a", "status": "ok"},
    ):
        impl.append_audit(chain, event)
    cp = checkpoint(chain)
    cp_sig = sign(DEMO_CHECKPOINT_KEY, cp)

    edited = copy.deepcopy(chain)
    edited[1]["event"]["tenant"] = "tenant-b"
    rewritten = rebuild(impl, edited)
    truncated = chain[:-1]
    print("canary in audit log:", "CANARY" in str(chain))
    for name, data in (("original", chain), ("edited", edited),
                       ("rewritten", rewritten), ("truncated", truncated)):
        print(f"{name}: verified={impl.verify_audit(data, cp)}")
    forged = checkpoint(rewritten)
    print("original checkpoint MAC valid:",
          hmac.compare_digest(cp_sig, sign(DEMO_CHECKPOINT_KEY, cp)))
    print("forged checkpoint MAC valid:",
          hmac.compare_digest(cp_sig, sign(DEMO_CHECKPOINT_KEY, forged)))

    labkit.heading("Security B: tenant identity, approvals and model artifacts")
    act = action()
    attempts = [
        ("cross-tenant", impl.decide(action("tenant-b"), "tenant-a", control(), 100.1, "auto")),
        ("unauthorized approver", impl.decide(act, "tenant-a", control(), 100.1, "approval",
                                              approval(impl, act, approver="agent-itself"))),
        ("tool killed", impl.decide(act, "tenant-a", control([("tool", "close_case")]),
                                    100.1, "approval", approval(impl, act))),
        ("global overrides tool", impl.decide(
            act, "tenant-a", control([("tool", "close_case"), ("global", "*")]), 100.1, "auto")),
    ]
    for name, result in attempts:
        print(f"{name}: {result}")

    model = b"synthetic safetensors placeholder"
    model_sig = sign(DEMO_MODEL_KEY, model)
    for name, data in (("original model", model), ("substituted model", model + b"!")):
        valid = hmac.compare_digest(model_sig, sign(DEMO_MODEL_KEY, data))
        print(f"{name}: {'load' if valid else 'refuse to load'}")


def sre(impl):
    labkit.heading("SRE: kill-switch latency and error budget")
    # Synthetic per-replica probe latencies in milliseconds.
    latencies = [80, 95, 120, 150, 180, 210, 240, 300, 450, 750]
    fast = sum(x <= 500 for x in latencies)
    print(f"probes within 500ms: {fast}/{len(latencies)} = {labkit.pct(fast / len(latencies))}")
    print(f"p50={labkit.percentile(latencies, 50)}ms p95={labkit.percentile(latencies, 95)}ms")

    for name, total, bad in (("normal", 100000, 20), ("propagation fault", 100000, 3000)):
        ratio = bad / total
        burn = ratio / (1 - 0.999)
        status = "PAGE" if burn > 14.4 else "ok"
        print(f"{name}: success={labkit.pct(1 - ratio, 3)} burn={burn:.1f}x {status}")

    before = impl.graduate(evidence(1000, 5), BUNDLE)
    after = impl.graduate(evidence(1000, 5, critical=1), BUNDLE)
    print(f"autonomy before incident: {before}; after one critical error: {after}")
    print("stale gateway:", impl.decide(action(), "tenant-a", control(), 100.6, "auto"))


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
