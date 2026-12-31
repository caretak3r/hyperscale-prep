"""Reference solution for the Lesson 43 lab.

Run it with REFERENCE=1, for example `make test-reference` or `make drill REFERENCE=1`.
"""


def provision(node, max_boot_attempts=3):
    state = "new"
    history = ["new"]
    attempts = 0
    reason = None

    def go(s):
        nonlocal state
        state = s
        history.append(s)

    for e in node.get("events", []):
        if state in ("failed", "ready"):
            break
        if e == "powered_on" and state == "new":
            go("discovering")
        elif e == "dhcp_ok" and state == "discovering":
            go("booting")
        elif e == "boot_ok" and state == "booting":
            go("imaging")
        elif e in ("dhcp_timeout", "boot_timeout") and state in ("discovering", "booting"):
            attempts += 1
            if attempts > max_boot_attempts:
                go("failed")
                reason = "boot attempts exceeded"
        elif e == "image_written" and state == "imaging":
            go("configuring")
        elif e == "firmware_updated" and state == "configuring":
            go("waiting_bmc")
        elif e == "bmc_back" and state == "waiting_bmc":
            go("rebooting")
        elif e == "joined" and state in ("configuring", "rebooting"):
            go("validating")
        elif e == "gpus_found" and state == "validating":
            if node.get("gpus_found") == node.get("gpus_expected"):
                go("ready")
            else:
                go("failed")
                reason = "gpu count mismatch"
    return {"state": state, "history": history, "boot_attempts": attempts, "reason": reason}


def boot_capacity(nodes_powering_on, server_capacity, batch_size=None):
    if batch_size is None:
        failed = max(0, nodes_powering_on - server_capacity)
    else:
        full, rem = divmod(nodes_powering_on, batch_size)
        failed = full * max(0, batch_size - server_capacity) + max(0, rem - server_capacity)
    return {"failed": failed, "success_rate": 1 - failed / nodes_powering_on if nodes_powering_on else 1.0}


import labkit


def rack_stats(nodes):
    leads = [n["ready_min"] - n["power_on_min"] for n in nodes if n.get("ready_min") is not None]
    ftr = sum(1 for n in nodes if n.get("ready_min") is not None and not n.get("manual_intervention"))
    return {"p50": labkit.percentile(leads, 50) if leads else None, "p95": labkit.percentile(leads, 95) if leads else None,
            "not_ready": len(nodes) - len(leads), "first_time_right": ftr / len(nodes) if nodes else 0.0}
