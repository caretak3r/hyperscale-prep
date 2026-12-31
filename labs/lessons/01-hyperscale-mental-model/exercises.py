"""Lesson 1 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""


def cell_ready(cell):
    """TODO 1: a cell is ready only if apiserver, probe, dns and cni are all healthy."""
    raise NotImplementedError("TODO 1: implement cell_ready in exercises.py")


def fleet_health(cells, slo=0.9995):
    """TODO 2: share of cells in SLO, which cells burn, and whether the burn is correlated."""
    raise NotImplementedError("TODO 2: implement fleet_health in exercises.py")


def plan_waves(cells, unhealthy_after=()):
    """TODO 3: canary, 10%, 50%, rest; halt when an upgraded cell is unhealthy."""
    raise NotImplementedError("TODO 3: implement plan_waves in exercises.py")
