"""Lesson 79 lab: reference solution."""
import math


def queue_wait_slo_ratio(waits, threshold_s):
    if not waits:
        raise ValueError("no waits")
    return sum(1 for w in waits if w <= threshold_s) / len(waits)


def backlog_node_seconds(queued_jobs, service_s):
    return queued_jobs * service_s


def desired_nodes(queued_jobs, running_jobs, service_s, target_wait_s):
    if target_wait_s <= 0:
        raise ValueError("target_wait_s must be positive")
    return math.ceil(backlog_node_seconds(queued_jobs, service_s) / target_wait_s) + running_jobs


def compatible(a, b):
    return (a["width"], a["height"], a.get("lora")) == (b["width"], b["height"], b.get("lora"))


def authorize_download(job, requester, now):
    if requester != job.get("owner"):
        return "denied"
    if now >= job.get("expires_at", 0):
        return "denied"
    if job.get("safety") != "passed":
        return "denied"
    return "ok"
