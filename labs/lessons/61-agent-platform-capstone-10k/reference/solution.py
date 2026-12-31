"""Reference solution for the Lesson 61 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def capacity(concurrent, task_s=360, step_s=12, input_per_step=8000, output_per_step=500, prefix_hit=0.7,
             sandbox_share=0.6, browser_share=0.15, peak_factor=2, refill_s=30, cells=4):
    tasks = concurrent / task_s
    calls = concurrent / step_s
    inp = calls * input_per_step
    sandboxes = concurrent * sandbox_share
    claims = sandboxes / task_s
    return {"tasks_per_s": tasks, "peak_tasks_per_s": tasks * peak_factor, "steps_per_task": task_s / step_s,
            "calls_per_s": calls, "output_tok_s": calls * output_per_step, "input_tok_s": inp,
            "uncached_input_tok_s": inp * (1 - prefix_hit), "sandboxes": sandboxes, "claims_per_s": claims,
            "peak_claims_per_s": claims * peak_factor, "warm_pool": claims * peak_factor * refill_s,
            "browsers": concurrent * browser_share, "streams": concurrent, "per_cell_calls_per_s": calls / cells}


def task_cost(steps=30, input_per_step=8000, output_per_step=500, prefix_hit=0.7, prices=None,
              sandbox_share=0.6, browser_share=0.15, task_h=0.1, vcpu_hour=0.04):
    p = prices or {"cached": 0.10, "uncached": 1.00, "output": 4.00}
    cached = steps * input_per_step * prefix_hit * p["cached"] / 1e6
    uncached = steps * input_per_step * (1 - prefix_hit) * p["uncached"] / 1e6
    output = steps * output_per_step * p["output"] / 1e6
    sandbox = sandbox_share * 0.5 * task_h * vcpu_hour
    browser = browser_share * 1.0 * task_h * vcpu_hour
    total = cached + uncached + output + sandbox + browser
    return {"cached": cached, "uncached": uncached, "output": output, "sandbox": sandbox, "browser": browser,
            "total": total, "token_share": (cached + uncached + output) / total if total else 0.0}


def layered_availability(calls, per_call=0.999, retries=0):
    eff = 1 - (1 - per_call) ** (1 + retries)
    return {"task_availability": eff ** calls, "per_call_effective": eff, "calls": calls}


def kill_switch_stop(runs, block_new=True, cancel_runs=False, token_ttl_s=600):
    per = {}
    for r in runs:
        if cancel_runs:
            per[r["id"]] = 0
        elif not block_new:
            per[r["id"]] = None
        else:
            per[r["id"]] = max(0, token_ttl_s - r.get("token_age_s", 0))
    vals = list(per.values())
    last = None if any(v is None for v in vals) else (max(vals) if vals else 0)
    after = sum(1 for r in runs if per[r["id"]] is None or per[r["id"]] > r.get("step_s", 0))
    return {"per_run": per, "last_stop_s": last, "actions_after_switch": after}
