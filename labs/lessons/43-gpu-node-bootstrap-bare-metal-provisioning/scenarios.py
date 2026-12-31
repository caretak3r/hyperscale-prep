"""Scenarios for the Lesson 43 lab: provisioning state machine, boot capacity and rack stats."""
import random

import labkit

OK = ["powered_on", "dhcp_ok", "boot_ok", "image_written", "firmware_updated", "bmc_back", "joined", "gpus_found"]


def baseline(impl):
    """A successful provisioning run."""
    labkit.heading("Baseline: provisioning one node")
    r = impl.provision({"events": OK, "gpus_found": 8, "gpus_expected": 8})
    print(" -> ".join(r["history"]))
    print("state: %s; boot attempts: %d" % (r["state"], r["boot_attempts"]))


def drill(impl):
    """Break it: boot timeouts, missing GPUs, and simultaneous power-on."""
    labkit.heading("Drill A: boot path timeouts")
    ev = ["powered_on", "dhcp_timeout", "dhcp_ok", "boot_timeout", "boot_ok", "image_written", "joined", "gpus_found"]
    r = impl.provision({"events": ev, "gpus_found": 8, "gpus_expected": 8})
    print("recovered after retries: %s; attempts %d; path: %s" % (r["state"], r["boot_attempts"], " -> ".join(r["history"])))
    ev = ["powered_on", "dhcp_timeout", "dhcp_timeout", "boot_timeout", "dhcp_timeout"]
    r = impl.provision({"events": ev})
    print("never booted: %s (%s); attempts %d" % (r["state"], r["reason"], r["boot_attempts"]))

    labkit.heading("Drill B: node joins with a missing GPU")
    r = impl.provision({"events": OK, "gpus_found": 7, "gpus_expected": 8})
    print("state: %s (%s)" % (r["state"], r["reason"]))
    print("Joining the cluster is not readiness; validate GPU count, driver and NICs after join.")

    labkit.heading("Drill C: 128 nodes in 16 racks power on")
    rows = []
    for label, batch in (("all at once", None), ("batches of 64", 64), ("batches of 32", 32)):
        b = impl.boot_capacity(128, 64, batch)
        rows.append([label, b["failed"], labkit.pct(b["success_rate"])])
    labkit.table(rows, ["power-on plan", "failed boots", "success rate"])
    print("Boot server capacity is 64 concurrent nodes. Staggered power-on or HTTP boot avoids TFTP timeouts.")


def security(impl):
    """Hardening: BMC and boot integrity."""
    labkit.heading("Security: bare-metal provisioning")
    rows = [("BMC", "unique credentials, isolated network, TLS", "ok"),
            ("BMC", "default credentials", "REVIEW"),
            ("boot images", "signed, verified (Secure Boot)", "ok"),
            ("provisioning network", "isolated from tenant networks", "ok"),
            ("Redfish automation", "scoped service account, audited", "ok"),
            ("disk", "wiped before reprovisioning", "ok")]
    labkit.table(rows, ["control", "configuration", "verdict"])


def sre(impl):
    """SRE check: rack lead time, first-time-right and boot path."""
    rng = random.Random(43)
    nodes = []
    for i in range(64):
        ready = None if i in (5, 40) else rng.randint(25, 50) + (30 if i % 11 == 0 else 0)
        nodes.append({"power_on_min": 0, "ready_min": ready, "manual_intervention": i % 11 == 0 or ready is None})
    s = impl.rack_stats(nodes)
    labkit.heading("SRE: SLIs from the lesson (simulated)")
    print("rack lead time p50: %s min; p95: %s min; not ready: %d" % (s["p50"], s["p95"], s["not_ready"]))
    print("first-time-right: %s" % labkit.pct(s["first_time_right"]))
    b = impl.boot_capacity(128, 64, 32)
    print("boot success with batches of 32: %s" % labkit.pct(b["success_rate"]))
    print("Example SLOs: rack lead time p95 within the onboarding target; first-time-right at least 95%.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
