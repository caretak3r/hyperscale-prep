"""Reference solution for the Lesson 38 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


import math


def gpus_needed(demand_tokens_per_s, tokens_per_s_per_gpu_at_slo, headroom=0.2):
    return math.ceil(demand_tokens_per_s * (1 + headroom) / tokens_per_s_per_gpu_at_slo)


import math


def forecast_plan(forecast, reserve_for_failover=0.0):
    t = forecast["tokens_per_s_per_gpu_at_slo"]
    planned = gpus_needed(forecast["p90"], t, 0.2)
    planned = math.ceil(planned * (1 + reserve_for_failover))
    return {"reserved": gpus_needed(forecast["p50"], t, 0.0), "planned": planned, "burst": gpus_needed(forecast["p99"], t, 0.2)}


def mix_cost(plan, prices, hours=730):
    planned, reserved = plan["planned"], min(plan["reserved"], plan["planned"])
    rest = planned - reserved
    all_reserved = planned * prices["reserved"]
    plus_burst = reserved * prices["reserved"] + rest * prices["on_demand"]
    spot_heavy = reserved * prices["reserved"] + rest * 0.5 * prices["spot"] + rest * 0.5 * prices["on_demand"]
    return {"all_reserved": all_reserved * hours, "reserved_plus_burst": plus_burst * hours, "spot_heavy": spot_heavy * hours}
