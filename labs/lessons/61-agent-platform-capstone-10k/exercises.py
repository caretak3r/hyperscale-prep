"""Lesson 61 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""


def capacity(concurrent, task_s=360, step_s=12, input_per_step=8000, output_per_step=500, prefix_hit=0.7,
             sandbox_share=0.6, browser_share=0.15, peak_factor=2, refill_s=30, cells=4):
    """TODO 1: capstone capacity math."""
    raise NotImplementedError("TODO 1: implement capacity in exercises.py")


def task_cost(steps=30, input_per_step=8000, output_per_step=500, prefix_hit=0.7, prices=None,
              sandbox_share=0.6, browser_share=0.15, task_h=0.1, vcpu_hour=0.04):
    """TODO 2: cost per agent task."""
    raise NotImplementedError("TODO 2: implement task_cost in exercises.py")


def layered_availability(calls, per_call=0.999, retries=0):
    """TODO 3: task availability from serial dependent calls."""
    raise NotImplementedError("TODO 3: implement layered_availability in exercises.py")


def kill_switch_stop(runs, block_new=True, cancel_runs=False, token_ttl_s=600):
    """TODO 4: kill-switch time-to-stop."""
    raise NotImplementedError("TODO 4: implement kill_switch_stop in exercises.py")
