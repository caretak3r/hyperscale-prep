"""Scenarios for the Lesson 79 lab: diffusion job queues, backlog autoscaling, batching and downloads.

Discrete-event simulation, standard library only. Service times come from the
lesson: a 720p clip takes 155 s on an 8-GPU node; a 480p clip is scaled by the
lesson's 3.0x 720p/480p ratio; an image takes a few seconds (assumed). This is
a simulation: it does not run a diffusion model or a GPU.
"""
import heapq
import random

import labkit

SERVICE = {"video-720p": 155.0, "video-480p": 155.0 / 3.0, "image": 4.0}


def simulate(nodes, rates, duration_s, burst=None, shared_queue=False, seed=7,
             batch_images=False, freeform=False, image_nodes=None, impl=None):
    """rates: {class: jobs per second}. burst: (start, end, multiplier).

    shared_queue=True puts every class in one FIFO. image_nodes, if set,
    reserves that many nodes for images and gives the rest to video.
    """
    rng = random.Random(seed)
    events = []
    for cls, rate in rates.items():
        t = 0.0
        while True:
            mult = burst[2] if burst and burst[0] <= t < burst[1] else 1.0
            t += rng.expovariate(rate * mult)
            if t >= duration_s:
                break
            events.append((t, cls))
    events.sort()

    queues = {c: [] for c in rates}
    if shared_queue:
        queues = {"fifo": []}
    free = {"all": nodes}
    if image_nodes is not None:
        free = {"image": image_nodes, "video": nodes - image_nodes}
    waits = {c: [] for c in rates}
    running = []  # (finish, pool)
    arrivals = []  # (arrival, wait) for 720p, to see drain after a burst

    def pool_of(cls):
        if image_nodes is None:
            return "all"
        return "image" if cls == "image" else "video"

    def heads(pool):
        qs = []
        for c, q in queues.items():
            if q and pool_of(c) == pool:
                qs.append(q)
        if not qs:
            return None
        if shared_queue:
            return qs[0]
        # separate queues on one pool: images are served before video
        for c in ("image", "video-480p", "video-720p"):
            if queues.get(c):
                return queues[c]
        return qs[0]

    def start_jobs(now):
        for pool in list(free):
            while free[pool] > 0:
                q = heads(pool)
                if q is None:
                    break
                arrival, cls, req = q.pop(0)
                if batch_images and cls == "image":
                    peers = [x for x in q if x[1] == "image" and impl.compatible(req, x[2])][:3]
                    for p in peers:
                        q.remove(p)
                    for p in peers:
                        waits["image"].append(now - p[0])
                    service = SERVICE[cls] * (1.0 + 0.15 * len(peers))
                else:
                    service = SERVICE[cls]
                waits[cls].append(now - arrival)
                if cls == "video-720p":
                    arrivals.append((arrival, now - arrival))
                free[pool] -= 1
                heapq.heappush(running, (now + service, pool))

    i = 0
    now = 0.0
    while i < len(events) or running:
        next_arrival = events[i][0] if i < len(events) else float("inf")
        next_finish = running[0][0] if running else float("inf")
        if next_arrival <= next_finish:
            now = next_arrival
            cls = events[i][1]
            i += 1
            req = {"width": 1024, "height": 1024, "lora": None}
            if freeform:
                req = {"width": rng.choice([512, 576, 640, 704, 768, 832, 896, 960, 1024, 1088, 1152, 1216, 1280]),
                       "height": rng.choice([512, 640, 768, 896, 1024]), "lora": rng.choice([None, "a", "b"])}
            queues["fifo" if shared_queue else cls].append((now, cls, req))
        else:
            now, pool = heapq.heappop(running)
            free[pool] += 1
        start_jobs(now)
    return {"waits": waits, "arrivals": arrivals}


def stats(ws):
    return [len(ws), round(labkit.percentile(ws, 50), 1), round(labkit.percentile(ws, 95), 1), round(max(ws), 1)]


VIDEO = {"video-720p": 0.13, "video-480p": 0.09}


def baseline(impl):
    """Healthy job service: queue waits for 8 and 32 nodes."""
    labkit.heading("Baseline: one hour of video jobs (simulated)")
    rows = []
    for nodes in (24, 28, 32):
        r = simulate(nodes, VIDEO, 3600)
        rows.append([nodes] + stats(r["waits"]["video-720p"])[:3] + [stats(r["waits"]["video-480p"])[2]])
    labkit.table(rows, ["nodes", "720p jobs", "720p p50 wait s", "720p p95 wait s", "480p p95 wait s"])
    print()
    print("Same arrival rate, more nodes: queue wait falls sharply once the fleet has spare capacity.")
    print("The lesson's own simulation saw p95 wait 88 s on 8 nodes and 11 s on 32 nodes at 80% utilization.")


def drill(impl):
    """Break it: a launch burst, a shared FIFO for images and video, and free-form batching."""
    labkit.heading("Drill A: 2x burst for 15 minutes on 32 nodes")
    r = simulate(32, VIDEO, 7200, burst=(1800, 2700, 2.0))
    buckets = {}
    for arrival, w in r["arrivals"]:
        b = int(arrival // 900)
        buckets.setdefault(b, []).append(w)
    rows = [[f"{b * 15}-{b * 15 + 15} min", len(ws), round(labkit.percentile(ws, 95), 1), round(max(ws), 1)]
            for b, ws in sorted(buckets.items())]
    labkit.table(rows, ["arrival window", "720p jobs", "p95 wait s", "max wait s"])
    print("The burst starts at minute 30. Waits keep growing after it ends, until the backlog drains.")

    labkit.heading("Drill B: images and video in one shared FIFO vs separate queues")
    rates = {"image": 0.5, "video-720p": 0.12}
    sha = simulate(24, rates, 3600, shared_queue=True)
    prio = simulate(24, rates, 3600, shared_queue=False)
    part = simulate(24, rates, 3600, shared_queue=False, image_nodes=4)
    rows = [["one shared FIFO", stats(sha["waits"]["image"])[2], stats(sha["waits"]["video-720p"])[2]],
            ["separate queues, images served first", stats(prio["waits"]["image"])[2], stats(prio["waits"]["video-720p"])[2]],
            ["separate pools (4 nodes reserved for images)", stats(part["waits"]["image"])[2], stats(part["waits"]["video-720p"])[2]]]
    labkit.table(rows, ["setup", "image p95 wait s", "720p p95 wait s"])
    print("In a shared FIFO an image can wait behind a 155 s clip. Serving the image queue first helps")
    print("images but pushes video waits up; reserving nodes per class isolates the classes.")

    labkit.heading("Drill C: image batching with fixed shapes vs free-form resolutions")
    rates = {"image": 3.6}
    rows = []
    for label, kw in (("no batching", {"batch_images": False}),
                      ("batching, fixed 1024x1024", {"batch_images": True, "freeform": False}),
                      ("batching, free-form shapes and LoRAs", {"batch_images": True, "freeform": True})):
        r = simulate(4, rates, 1800, **kw, impl=impl)
        rows.append([label] + stats(r["waits"]["image"])[1:3])
    labkit.table(rows, ["setup", "image p50 wait s", "image p95 wait s"])
    print("Batching only helps when requests share a shape and LoRA, so the compatibility key matches.")


def security(impl):
    """Hardening: owner-checked, expiring downloads that fail closed on safety."""
    labkit.heading("Security: tenant-a asks to download each job at t=1000")
    jobs = {
        "job-a": {"owner": "tenant-a", "expires_at": 2000, "safety": "passed"},
        "job-b": {"owner": "tenant-b", "expires_at": 2000, "safety": "passed"},
        "job-c": {"owner": "tenant-a", "expires_at": 2000, "safety": "blocked"},
        "job-d": {"owner": "tenant-a", "expires_at": 500, "safety": "passed"},
        "job-e": {"owner": "tenant-a", "expires_at": 2000},
    }
    rows = [[jid, job.get("owner"), job.get("expires_at"), job.get("safety", "(missing)"),
             impl.authorize_download(job, "tenant-a", 1000)] for jid, job in jobs.items()]
    labkit.table(rows, ["job", "owner", "expires_at", "safety", "decision"])
    print()
    print("Only job-a is allowed. If the engine's /v1/videos list endpoint were exposed, every job")
    print("would be visible to any tenant, because the engine store has no owner field.")


def sre(impl):
    """SRE check: queue-wait SLO ratio and backlog-based node counts."""
    labkit.heading("SRE: share of 720p jobs that started within 120 s (simulated)")
    rows = []
    for nodes in (24, 28, 32):
        ws = simulate(nodes, VIDEO, 3600)["waits"]["video-720p"]
        rows.append([nodes, labkit.pct(impl.queue_wait_slo_ratio(ws, 120), 1)])
    labkit.table(rows, ["nodes", "within 120 s"])

    labkit.heading("Backlog autoscaling: desired = ceil(queued x 155 s / 300 s) + running")
    rows = []
    for queued, running in ((0, 20), (10, 30), (40, 32), (120, 32)):
        rows.append([queued, running, round(impl.backlog_node_seconds(queued, 155) / 60, 1),
                     impl.desired_nodes(queued, running, 155, 300)])
    labkit.table(rows, ["queued", "running", "backlog node-min", "desired nodes"])
    print()
    print("Scale on backlog in node-seconds, not GPU utilization: one video job pins a node at 100%.")


SCENARIOS = {"baseline": baseline, "drill": drill, "security": security, "sre": sre}
