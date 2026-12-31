"""Scenarios for the Lesson 60 lab: tenant queues, agent budgets and isolation."""
import labkit


def workload():
    arr = []
    for i in range(40):
        arr.append({"id": "burst-%02d" % i, "tenant": "noisy", "arrival": 0, "duration": 5})
    for t in range(4):
        for i in range(3):
            arr.append({"id": "quiet-%d-%d" % (t, i), "tenant": "quiet-%d" % t, "arrival": 1 + i, "duration": 5})
    return sorted(arr, key=lambda a: a["arrival"])


def baseline(impl):
    """Quiet tenants only."""
    labkit.heading("Baseline: 4 quiet tenants, 3 executions each, 4 workers, FIFO")
    arr = [a for a in workload() if a["tenant"] != "noisy"]
    r = impl.simulate_queue(arr, 4, "fifo")
    labkit.table([[k, "%s s" % v] for k, v in sorted(r["p99_wait_by_tenant"].items())], ["tenant", "p99 start wait"])


def drill(impl):
    """Break it: noisy tenant, agent loop, isolation gaps."""
    labkit.heading("Drill A: noisy tenant submits 40 executions at once")
    rows = []
    for policy in ("fifo", "fair"):
        r = impl.simulate_queue(workload(), 4, policy)
        quiet = max(v for k, v in r["p99_wait_by_tenant"].items() if k != "noisy")
        rows.append([policy, "%s s" % r["p99_wait_by_tenant"]["noisy"], "%s s" % quiet, "%s s" % r["makespan"]])
    labkit.table(rows, ["policy", "noisy tenant p99 wait", "quiet tenants p99 wait", "makespan"])

    labkit.heading("Drill B: multi-agent workflows with budgets")
    graphs = [("linear pipeline", {"plan": ["research"], "research": ["write"], "write": []}, "plan"),
              ("two agents calling each other", {"agent-a": ["agent-b"], "agent-b": ["agent-a"]}, "agent-a"),
              ("unbounded fan-out", {"swarm": ["w%d" % i for i in range(12)], **{"w%d" % i: [] for i in range(12)}}, "swarm")]
    rows = []
    for label, g, start in graphs:
        for budget, fan in [(100, 20), (100, 5)]:
            r = impl.run_agents(g, start, budget, fan)
            rows.append([label, budget, fan, r["steps"], r["stopped"] or "finished", "yes" if r["loop"] else "no"])
    labkit.table(rows, ["workflow", "step budget", "max fan-out", "steps", "stopped", "loop"])

    labkit.heading("Drill C: code nodes, webhooks and secrets")
    wf = [{"id": "wf-support", "code_nodes": 3, "code_runner": "sandboxed", "webhook": True, "webhook_auth": True},
          {"id": "wf-finance", "code_nodes": 2, "code_runner": "in-process", "webhook": False},
          {"id": "wf-marketing", "code_nodes": 0, "webhook": True, "webhook_auth": False},
          {"id": "wf-ops", "code_nodes": 1, "code_runner": "sandboxed", "webhook": True, "webhook_auth": True, "secrets_in_definition": True}]
    r = impl.isolation_check(wf)
    labkit.table([[w["id"], w.get("code_nodes", 0), "; ".join(r["findings"].get(w["id"], [])) or "ok"] for w in wf], ["workflow", "code nodes", "findings"])
    print("code-node isolation: %s of code-node executions sandboxed (must be 100%%)" % labkit.pct(r["isolated_fraction"]))


def security(impl):
    """Hardening: workflow platform."""
    labkit.heading("Security: workflow builders")
    rows = [("code nodes", "sandboxed runner, no host filesystem", "ok"),
            ("code nodes", "in-process execution in the builder", "REVIEW"),
            ("plugins", "pinned versions, reviewed, allow-listed", "ok"),
            ("secrets", "credential store, not workflow definitions or exports", "ok"),
            ("webhooks", "header, basic or JWT auth", "ok"),
            ("builder version", "patched against known RCEs", "ok")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: workflow SLIs."""
    labkit.heading("SRE: SLIs from the lesson")
    r = impl.simulate_queue(workload(), 4, "fair")
    print("execution start wait p99 by tenant (fair): " + ", ".join("%s %s s" % (k, v) for k, v in sorted(r["p99_wait_by_tenant"].items())))
    print("platform-caused execution failures: 60 of 20,000 (%s)" % labkit.pct(60 / 20000))
    print("per-tenant fairness: quiet tenant p99 start wait %s s while noisy tenant bursts" % r["quiet_p99"])
    print("Example SLOs: p99 execution start under 10 s for quiet tenants; platform-caused failures under 0.5%; 100% code-node isolation.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
