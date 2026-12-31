"""Scenarios for the Lesson 15 lab: plan review, policy on plan JSON and apply gates."""
import labkit

PLAN = [
    {"address": "module.gpu_pool.aws_autoscaling_group.gpu", "type": "aws_autoscaling_group", "actions": ["update"], "after": {"max_size": 40}},
    {"address": "aws_s3_bucket.weights", "type": "aws_s3_bucket", "actions": ["update"], "after": {"acl": "private", "encryption": "aws:kms"}},
    {"address": "module.cell.aws_instance.node[3]", "type": "aws_instance", "actions": ["delete", "create"], "after": {}},
    {"address": "aws_iam_role.reader", "type": "aws_iam_role", "actions": ["create"], "after": {}},
    {"address": "aws_instance.old", "type": "aws_instance", "actions": ["no-op"], "after": {}},
]


def show_plan(impl, plan, title):
    labkit.heading(title)
    labkit.table([[r["address"], "/".join(r["actions"])] for r in plan], ["resource", "actions"])
    s = impl.plan_summary(plan)
    print("summary: " + ", ".join("%s %d" % kv for kv in s.items()))
    v = impl.policy_violations(plan)
    print("policy violations: " + ("; ".join(v) or "none"))
    return v


def baseline(impl):
    """A normal plan and a clean apply gate."""
    v = show_plan(impl, PLAN, "Baseline: plan review")
    r = impl.apply_allowed({"approved": True, "violations": v, "plan_commit": "c1", "main_commit": "c1", "locked_by": 42, "pr": 42})
    print("apply allowed: %s %s" % (r["allowed"], r["reasons"]))


def drill(impl):
    """Break it: a public bucket hidden in the plan, a stale plan, and a prod deletion."""
    plan = [dict(r) for r in PLAN]
    plan[1] = {"address": "aws_s3_bucket.weights", "type": "aws_s3_bucket", "actions": ["update"], "after": {"acl": "public-read", "encryption": "aws:kms"}}
    v = show_plan(impl, plan, "Drill A: source check passed, plan makes the weights bucket public")
    r = impl.apply_allowed({"approved": True, "violations": v, "plan_commit": "c2", "main_commit": "c2", "locked_by": 43, "pr": 43})
    print("apply allowed: %s %s" % (r["allowed"], r["reasons"]))

    labkit.heading("Drill B: main moved after the plan")
    r = impl.apply_allowed({"approved": True, "violations": [], "plan_commit": "c2", "main_commit": "c3", "locked_by": 43, "pr": 43})
    print("apply allowed: %s %s" % (r["allowed"], r["reasons"]))

    plan = PLAN + [{"address": "prod.google_storage_bucket.checkpoints", "type": "google_storage_bucket", "actions": ["delete"], "after": None},
                   {"address": "aws_security_group_rule.ssh", "type": "aws_security_group_rule", "actions": ["create"], "after": {"cidr_blocks": ["0.0.0.0/0"], "from_port": 22}}]
    v = show_plan(impl, plan, "Drill C: prod checkpoint bucket deleted and SSH opened to the world")


def security(impl):
    """Hardening: separate plan and apply permissions and protect credentials."""
    labkit.heading("Security: automation identities")
    ids = [
        ("atlantis-plan", "state read, Describe/List", "ok"),
        ("atlantis-apply", "scoped Create/Update/Delete on allow-listed services", "ok"),
        ("atlantis-runner", "AdministratorAccess", "REVIEW"),
        ("developer", "apply from laptop with long-lived keys", "REVIEW"),
    ]
    labkit.table(ids, ["identity", "permissions", "verdict"])
    print("\nAlso: allow-list repositories, verify webhook secrets, pin providers, and keep secrets out of .tf and tfvars files.")
    print("Don't let a PR redefine workflow run steps that could exfiltrate credentials.")


def sre(impl):
    """SRE check: plan/apply success, lead time, change failure and drift."""
    labkit.heading("SRE: SLIs from the lesson (illustrative values)")
    applies = [("pr-40", True, 3.5, False), ("pr-41", True, 6.0, False), ("pr-42", False, 2.0, False), ("pr-43", True, 26.0, True), ("pr-44", True, 4.5, False)]
    labkit.table([[a, ok, lt, "rollback" if rb else "-"] for a, ok, lt, rb in applies], ["change", "applied cleanly", "lead time hours", "after"])
    ok = sum(1 for a in applies if a[1])
    lead = [a[2] for a in applies]
    print("\nplan/apply success: %s" % labkit.pct(ok / len(applies)))
    print("change lead time p50 %.1f h, p95 %.1f h" % (labkit.percentile(lead, 50), labkit.percentile(lead, 95)))
    print("change failure rate: %s" % labkit.pct(sum(1 for a in applies if a[3]) / len(applies)))
    print("drift: 2 of 30 stacks have a non-empty scheduled plan")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
