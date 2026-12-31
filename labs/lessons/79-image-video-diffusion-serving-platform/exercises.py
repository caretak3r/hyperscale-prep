"""Lesson 79 lab: TODOs. Fill in each function, then run make test."""


def queue_wait_slo_ratio(waits, threshold_s):
    """TODO 1: Return the fraction of jobs whose queue wait was <= threshold_s.

    waits: list of queue-wait seconds for jobs of one class.
    Raise ValueError if waits is empty.
    """
    raise NotImplementedError("TODO 1: implement queue_wait_slo_ratio in exercises.py")


def backlog_node_seconds(queued_jobs, service_s):
    """TODO 2: Return the backlog in node-seconds: queued jobs times service time per job."""
    raise NotImplementedError("TODO 2: implement backlog_node_seconds in exercises.py")


def desired_nodes(queued_jobs, running_jobs, service_s, target_wait_s):
    """TODO 3: Nodes needed = ceil(backlog / target_wait_s) + running jobs.

    Use math.ceil. Raise ValueError if target_wait_s <= 0.
    """
    raise NotImplementedError("TODO 3: implement desired_nodes in exercises.py")


def compatible(a, b):
    """TODO 4: Two image requests may share a batch only if width, height and lora all match."""
    raise NotImplementedError("TODO 4: implement compatible in exercises.py")


def authorize_download(job, requester, now):
    """TODO 5: Owner-checked download.

    job is a dict with keys owner, expires_at, safety ("passed", "blocked", "pending").
    Return "ok" only if requester == job["owner"], now < job["expires_at"], and
    job["safety"] == "passed". Otherwise return "denied". Fail closed: a missing
    safety field counts as not passed.
    """
    raise NotImplementedError("TODO 5: implement authorize_download in exercises.py")
