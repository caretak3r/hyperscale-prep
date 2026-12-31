"""Scenarios for the Lesson 61 lab: capacity, cost, layered SLOs and kill switches."""
import labkit


def baseline(impl):
    """Capacity math for 10K concurrent agents."""
    labkit.heading("Baseline: capacity for 10,000 concurrent agents")
    c = impl.capacity(10000)
    rows = [["task arrival rate", "%.1f tasks/s" % c["tasks_per_s"]], ["peak arrival rate", "%.1f tasks/s" % c["peak_tasks_per_s"]],
            ["model calls", "%.0f calls/s" % c["calls_per_s"]], ["output tokens", "%.0f tok/s" % c["output_tok_s"]],
            ["input tokens", "%.2fM tok/s" % (c["input_tok_s"] / 1e6)], ["uncached prefill", "%.2fM tok/s" % (c["uncached_input_tok_s"] / 1e6)],
            ["live sandboxes", "%.0f" % c["sandboxes"]], ["warm pool", "%.0f members" % c["warm_pool"]],
            ["live browsers", "%.0f" % c["browsers"]], ["streams", "%.0f" % c["streams"]],
            ["model calls per cell (4 cells)", "%.0f calls/s" % c["per_cell_calls_per_s"]]]
    labkit.table(rows, ["quantity", "result"])
    k = impl.task_cost()
    labkit.heading("Cost per task")
    labkit.table([[n, "$%.4f" % k[n]] for n in ("cached", "uncached", "output", "sandbox", "browser", "total")], ["component", "cost"])
    print("token share of cost: %s" % labkit.pct(k["token_share"]))


def drill(impl):
    """Break it: loops, prefix cache loss, layered availability, kill switch."""
    labkit.heading("Drill A: steps per task double (loops and retries), prefix hit rate drops")
    rows = []
    for label, kw in [("baseline", {}), ("steps per task 60", dict(steps=60)),
                      ("prefix hit 70% -> 30%", dict(prefix_hit=0.3)), ("both", dict(steps=60, prefix_hit=0.3))]:
        k = impl.task_cost(**kw)
        rows.append([label, "$%.4f" % k["total"], "$%.0f" % (k["total"] * 2.4e6)])
    labkit.table(rows, ["case", "cost per task", "cost per day at 2.4M tasks"])

    labkit.heading("Drill B: layered availability")
    rows = []
    for calls in (5, 20, 30, 60):
        for retries in (0, 1):
            r = impl.layered_availability(calls, 0.999, retries)
            rows.append([calls, retries, labkit.pct(r["task_availability"], 3)])
    labkit.table(rows, ["serial calls", "retries per call", "task availability"])

    labkit.heading("Drill C: kill switch")
    runs = [{"id": "run-%d" % i, "token_age_s": age, "step_s": 12} for i, age in enumerate([5, 120, 300, 450, 590], 1)]
    rows = []
    for label, kw in [("nothing blocked", dict(block_new=False)), ("new runs blocked only", dict(block_new=True)),
                      ("layered: block, revoke tokens, cancel runs", dict(block_new=True, cancel_runs=True))]:
        r = impl.kill_switch_stop(runs, token_ttl_s=600, **kw)
        last = "never" if r["last_stop_s"] is None else "%d s" % r["last_stop_s"]
        rows.append([label, last, "%d of %d" % (r["actions_after_switch"], len(runs))])
    labkit.table(rows, ["switch", "last run stopped after", "runs acting after switch"])
    print("'New runs blocked only' models tokens that stay valid; running agents keep acting until their tokens expire.")

    labkit.heading("Drill D: the Tuesday incident, one SDK release at 14:00")
    before = dict(warm_hit=0.97, steps_per_task=30, task_success=0.93, content_in_traces=False)
    after = dict(warm_hit=0.04, steps_per_task=47, task_success=0.81, content_in_traces=True)
    labkit.table([[k, before[k], after[k]] for k in before], ["signal", "13:50", "14:05"])
    print("All four moved together at 14:00: claims set spec.env (cold starts), retries on timeouts (more steps),")
    print("tools timing out (lower success), and prompt capture into a shared trace project (cross-tenant exposure).")


def security(impl):
    """Hardening: capstone security review."""
    labkit.heading("Security: capstone review by layer")
    rows = [("identity", "registered agent workloads, RFC 8693 delegated tokens", "ok"),
            ("gateway", "registered MCP servers only, no token passthrough", "ok"),
            ("execution", "gVisor or microVM, no cloud identity, default-deny egress", "ok"),
            ("supply chain", "signed, digest-pinned harnesses, skills and images", "ok"),
            ("data", "per-tenant memory, content capture off", "ok"),
            ("data", "prompt capture into a shared trace project", "REVIEW"),
            ("weights", "agent cells have no route or IAM to weight buckets", "ok"),
            ("approvals", "bound approvals with step-up for irreversible actions", "ok"),
            ("blast radius", "per-task budgets, fan-out caps, layered kill switch", "ok")]
    labkit.table(rows, ["layer", "control", "verdict"])


def sre(impl):
    """SRE check: layered SLOs."""
    labkit.heading("SRE: SLIs from the lesson")
    print("task success: 9,280 of 10,000 (%s), target 90%%" % labkit.pct(0.928))
    fe = [0.4, 0.5, 0.6, 0.7, 0.9, 1.1, 1.4, 1.8, 2.4]
    print("first event p99 %.1f s, target 2 s for 99%%" % labkit.percentile(fe, 99))
    print("sandbox claim-to-ready: 98.6% under 1000 ms (agent_sandbox_claim_startup_latency_ms bucket le=1000)")
    print("cell headroom: cell-1 34%, cell-2 28%, cell-3 22%, cell-4 17% (target 20%)")
    r = impl.layered_availability(20)
    print("20 serial calls at 99.9%%: task availability at most %s" % labkit.pct(r["task_availability"], 2))
    print("Example SLOs: task success >= 90%; first event <= 2 s for 99%; sandbox ready <= 1 s for 99%; cell headroom >= 20%.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
