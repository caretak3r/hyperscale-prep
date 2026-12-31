"""Scenarios for the Lesson 62 lab: design rubric, timekeeping and the curveball."""
from pathlib import Path

import labkit

HERE = Path(__file__).resolve().parent


def _read(name):
    p = HERE / name
    return p.read_text() if p.exists() else ""


def baseline(impl):
    """Score the reference design."""
    labkit.heading("Baseline: reference design artifact")
    r = impl.score_design(_read("reference/design.md"))
    print("score: %d of %d" % (r["score"], r["max"]))
    labkit.table([[k, "yes" if v else "no"] for k, v in sorted(r["checks"].items())], ["check", "passed"])
    print("your design.md score: %d" % impl.score_design(_read("design.md"))["score"])


def drill(impl):
    """Break it: weak design and bad timekeeping, then the curveball."""
    labkit.heading("Drill A: a design with common interviewer red flags")
    r = impl.score_design(_read("weak-design.md"))
    print("score: %d of %d; missing: %s" % (r["score"], r["max"], ", ".join(r["missing"])))

    labkit.heading("Drill B: timekeeping")
    plans = [("good pacing", [{"name": "clarifying", "minutes": 5}, {"name": "scope and numbers", "minutes": 7}, {"name": "architecture", "minutes": 15},
                              {"name": "deep dives", "minutes": 15}, {"name": "security", "minutes": 10}, {"name": "tradeoffs", "minutes": 8}]),
             ("long clarifying, security at the end", [{"name": "clarifying", "minutes": 20}, {"name": "architecture", "minutes": 25},
                                                       {"name": "deep dives", "minutes": 8}, {"name": "security", "minutes": 2}])]
    rows = []
    for label, p in plans:
        t = impl.time_plan(p)
        rows.append([label, t["total"], t["clarifying"], t["security_start"] if t["security_start"] is not None else "-", ", ".join(t["flags"]) or "ok"])
    labkit.table(rows, ["plan", "total min", "clarifying min", "security starts", "flags"])

    labkit.heading("Drill C: curveball at minute 50")
    deps = {"training-16k": ["data-hall-3", "spine-3", "storage-tier-a", "scheduler-global"],
            "inference-us-east-1": ["data-hall-3", "spine-3", "storage-tier-b", "router-use1"],
            "inf-use1-c-nodes": ["data-hall-3", "spine-3", "cluster-inf-use1-c"],
            "inference-eu-west-1": ["data-hall-9", "spine-9", "router-euw1"]}
    changes = [{"target": "spine-3", "time": "09:30", "what": "spine-switch firmware upgrade"},
               {"target": "router-euw1", "time": "08:00", "what": "router config change"}]
    affected = ["training-16k", "inference-us-east-1", "inf-use1-c-nodes"]
    r = impl.shared_cause(affected, deps, changes)
    print("affected: %s" % ", ".join(affected))
    print("shared dependencies: %s" % ", ".join(r["shared"]))
    print("changes touching shared dependencies or affected components: %s" % (", ".join(r["candidates"]) or "none"))
    print("one shared cause explains all three: %s" % r["explained"])


def security(impl):
    """Hardening: security section of the design."""
    labkit.heading("Security: review the security section of your design")
    text = _read("design.md").lower()
    items = [("tier-0 control plane", "argo"), ("admission and rbac", "admission"), ("supply chain", "sign"),
             ("workload identity", "identity"), ("network isolation", "default-deny"), ("model weights", "weights"),
             ("agent cells", "agent"), ("detection", "alert")]
    labkit.table([[n, "mentioned" if kw in text else "MISSING"] for n, kw in items], ["security layer", "in design.md"])


def sre(impl):
    """SRE check: SLOs in the design."""
    labkit.heading("SRE: SLOs the mock expects")
    text = _read("design.md").lower()
    items = [("inference availability", "availability"), ("TTFT percentile", "ttft"), ("p99 not mean", "p99"),
             ("training admission time", "admitted"), ("healthy GPUs", "healthy"), ("error budget policy", "budget"), ("SLA looser than SLO", "sla")]
    labkit.table([[n, "mentioned" if kw in text else "MISSING"] for n, kw in items], ["SLO element", "in design.md"])
    print("Example SLOs from the lesson: 99.9% inference availability; 99% of tier-1 requests TTFT <= 1 s; 99% of training jobs admitted <= 15 min.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
