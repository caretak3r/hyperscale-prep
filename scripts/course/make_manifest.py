
import json, os
REPO = "/home/box/job-prep"
LEARN_REL = "https://github.com/caretak3r/hyperscale-prep/releases/download/learn-videos-v1/"
COURSE_REL = "https://github.com/caretak3r/hyperscale-prep/releases/download/course-videos-v1/"
learn_dur = json.load(open("/workspace/course-build/learn_durations.json"))

def lesson_slug(n):
    nn = "%02d" % n
    for f in os.listdir(REPO + "/pages/lessons"):
        if f.startswith(nn + "-") and f.endswith(".mdx"):
            return f[:-4]
    raise Exception("no lesson %d" % n)

def short_title(n):
    meta = json.load(open(REPO + "/pages/lessons/_meta.json"))
    t = meta[lesson_slug(n)]
    import re
    t = re.sub(r"^\d+\s*[—-]\s*", "", t)
    t = re.sub(r"^(AI/ML platform|Agent runtime infra)\s*:\s*", "", t)
    t = t.split(" (")[0].strip()
    return t[0].upper() + t[1:]

def prep(n, why):
    s = lesson_slug(n)
    has_learn = os.path.exists(REPO + "/pages/learn/" + s + ".mdx")
    lec = {"slug": "prep-%02d" % n, "title": "Prep: Lesson %d — %s" % (n, short_title(n))}
    links = [{"label": "Read Lesson %d" % n, "href": "/lessons/" + s}]
    if has_learn:
        lec["type"] = "video"
        lec["durationSec"] = learn_dur[str(n)]["duration"]
        lec["video"] = {
            "src": LEARN_REL + "learn-%s.mp4" % s,
            "poster": "/hyperscale-prep/learn/%s-poster.png" % s,
            "captions": "/hyperscale-prep/learn/%s.vtt" % s,
            "sizeMB": learn_dur[str(n)]["size"] / 1e6,
            "origin": "learn",
        }
        links.append({"label": "Learn %d: walkthrough, quiz and explain-it-back" % n, "href": "/learn/" + s})
        lec["summary"] = [why, "This is the narrated Socratic video from Learn %d. Answer each question out loud during the pause, then continue to the next lecture." % n]
    else:
        lec["type"] = "reading"
        lec["summary"] = [why, "Lesson %d doesn't have a Learn video yet, so read the lesson page. Focus on the sections that connect to this lab." % n]
    lec["links"] = links
    return lec

def video(slug, title, summary, takeaways, commands=None, links=None):
    return {"slug": slug, "title": title, "type": "video", "videoKey": slug, "summary": summary, "takeaways": takeaways, "commands": commands or [], "links": links or []}

def hands(slug, title, lab, steps, summary, commands=None):
    return {"slug": slug, "title": title, "type": "hands-on", "summary": summary,
            "steps": [{"label": a, "href": "/labs/%s#%s" % (lab, b)} for a, b in steps],
            "commands": commands or [],
            "links": [{"label": "Open the full lab page", "href": "/labs/" + lab}, {"label": "Lab progress checklist", "href": "/labs#progress"}]}

def quiz(slug, title, qs, lab=None):
    l = {"slug": slug, "title": title, "type": "quiz", "quiz": [{"q": q, "options": o, "answer": a, "explain": e} for q, o, a, e in qs]}
    if lab:
        l["links"] = [{"label": "Lab self-check with answers", "href": "/labs/%s#self-check" % lab}]
    return l

sections = []

# ---------------- Section 0
sections.append({"id": "welcome", "title": "Section 0: Welcome and setup", "subtitle": "Weeks 1-2 start here", "lectures": [
    video("course-intro", "Welcome: how this course works",
          ["This course turns the CrowdStrike Agentic AI Platform labs into short videos you can watch, followed by the hands-on steps and a quiz for each lab.",
           "Each lab section starts with prep lectures from the existing Learn videos, then the lab's own video lectures, then the hands-on steps that link into the lab page, and ends with a short quiz."],
          ["Watch the lecture, then do the hands-on steps on your own machine.",
           "Mark each lecture complete; your progress is saved in this browser.",
           "Keep each lab running for a week and write up what broke."],
          links=[{"label": "Labs overview and seven-week schedule", "href": "/labs"}]),
    video("lab0-concepts", "Lab 0: How your RTX 3090 reaches a pod in kind",
          ["The layers between the host driver and a GPU pod, why Kubernetes needs a device plugin, and how DCGM Exporter, Prometheus and Grafana collect GPU metrics."],
          ["A kind node is a container, so the GPU is injected twice: into the worker, then into the pod.",
           "The NVIDIA device plugin reports nvidia.com/gpu to kubelet; Kubernetes counts devices, not memory.",
           "Debug GPU nodes from the bottom up: driver, runtime, device plugin, allocatable resources, workload."],
          links=[{"label": "Lab 0 concepts", "href": "/labs/00-env#concepts-youll-learn"}]),
    hands("lab0-setup", "Hands-on: Lab 0 steps 1-4, host, toolkit and cluster", "00-env",
          [("Step 1 — Check the host", "step-1--check-the-host"),
           ("Step 2 — Configure the container toolkit", "step-2--configure-the-container-toolkit"),
           ("Step 3 — Read the cluster configuration and create the cluster", "step-3--read-the-cluster-configuration-and-create-the-cluster"),
           ("Step 4 — See what the setup does inside the worker", "step-4--see-what-the-setup-does-inside-the-worker")],
          ["Set up the host driver and NVIDIA Container Toolkit, create the three-node kind cluster, and check that the GPU worker sees the RTX 3090."],
          ["nvidia-smi", "kind create cluster --name hyperscale-labs --config kind.yaml --wait 120s", "docker exec hyperscale-labs-worker nvidia-smi -L"]),
    video("lab0-monitoring", "Lab 0: GPU scheduling, DCGM metrics, and asking for two GPUs",
          ["Install the device plugin and monitoring with make up, read GPU metrics in Prometheus and Grafana, and run the failure exercise where a pod asks for two GPUs."],
          ["The first worker should report 1 allocatable GPU after the device plugin registers it.",
           "GPU utilization and GPU memory are different signals; loaded weights stay in memory while idle.",
           "A pod asking for two GPUs stays Pending with FailedScheduling, because no single node has two GPUs."],
          ["make up", "make smoke", "make metrics", "make grafana"],
          links=[{"label": "Lab 0 step 5", "href": "/labs/00-env#step-5--install-gpu-scheduling-and-monitoring"}]),
    hands("lab0-metrics", "Hands-on: Lab 0 steps 5-7, monitoring and the two-GPU failure", "00-env",
          [("Step 5 — Install GPU scheduling and monitoring", "step-5--install-gpu-scheduling-and-monitoring"),
           ("Step 6 — Read GPU metrics", "step-6--read-gpu-metrics"),
           ("Step 7 — Now break it: ask for two GPUs", "step-7--now-break-it-ask-for-two-gpus"),
           ("Lab 0 self-check", "self-check"),
           ("Write up", "write-up")],
          ["Bring up scheduling and monitoring, open the Grafana dashboard, trigger the Pending pod, and record your baseline."],
          ["make up", "make metrics", "make grafana"]),
    quiz("lab0-quiz", "Quiz: Lab 0 environment setup", [
        ("Why isn't the host's NVIDIA Container Toolkit enough for pods in kind?", ["kind nodes don't use containerd", "A kind node is itself a container, so the GPU must be injected again by the worker's inner containerd", "The device plugin installs the driver", "kind disables GPUs by default"], 1, "The host runtime injects the GPU into the node container, and the node's inner containerd must inject it again into pods."),
        ("A pod is Pending and requests nvidia.com/gpu: 1. What do you check first?", ["Grafana login", "The pod's events, the node's allocatable resources, and the device plugin DaemonSet", "The Temporal UI", "The model registry"], 1, "The events tell you whether the problem is capacity, affinity, or a missing device plugin."),
        ("Can GPU utilization be low while GPU memory usage is high?", ["No, they always move together", "Yes, loaded model weights stay in GPU memory even when no requests are running", "Only on CPU nodes", "Only when DCGM is down"], 1, "Utilization and memory are different signals, which is why the dashboard shows both."),
        ("What does Kubernetes schedule GPUs by?", ["GPU memory in GB", "Device counts such as nvidia.com/gpu", "Power draw", "Temperature"], 1, "The RTX 3090 has 24 GB of memory, but Kubernetes only counts devices."),
    ], "00-env"),
]})

# ---------------- Section 1 Lab 1
L1 = "01-mcp-gateway"
sections.append({"id": "lab-1", "title": "Section 1: Lab 1 — Governed MCP tool gateway", "subtitle": "Weeks 1-2 · Dec 29, 2026 - Jan 11, 2027", "lectures": [
    prep(52, "Why watch: MCP gateways are the enforcement point in front of agent tools, which is what Lab 1 builds."),
    prep(54, "Why watch: sandboxed agent execution and egress policy, the execution boundary behind a governed gateway."),
    prep(58, "Why watch: agent identity and delegated authorization, the SPIFFE and policy ideas behind Lab 1's identity and OpenFGA checks."),
    video("lab1-concepts", "Lab 1: Why put a gateway between the agent and its tools",
          ["An AI agent turns untrusted input into tool calls. Lab 1 puts a deterministic enforcement point between the agent and a synthetic SOC tool server, and you write eight small functions."],
          ["The gateway, not the model, decides what a tool call may do.",
           "Four boundaries: cross-tenant actions, runaway loops and kill switches, human approval for disruptive actions, and detectable audit changes.",
           "The gateway decides which model version is associated with an action."],
          links=[{"label": "Lab 1 concepts", "href": "/labs/01-mcp-gateway#concepts-youll-learn"}]),
    hands("lab1-start", "Hands-on: Lab 1 steps 1-2, read the code and see the unprotected baseline", L1,
          [("Step 1 — Read the code and run the initial tests", "step-1--read-the-code-and-run-the-initial-tests"),
           ("Step 2 — Start the stack and see the unprotected baseline", "step-2--start-the-stack-and-see-the-unprotected-baseline")],
          ["Build the gateway, watch the TODO tests fail, start Compose, and see the mock-open server execute any valid tool call."],
          ["cd labs/01-mcp-gateway", "go build ./...", "make test", "make up", "make check-baseline"]),
    video("lab1-identity-authz", "Lab 1: Identity from the SVID and authorization with OpenFGA",
          ["TODO 1 derives the agent's tenant from its SPIFFE ID, and TODO 2 checks both the tool and the resource in OpenFGA. Demo 1 shows the cross-tenant confused deputy blocked."],
          ["Identity comes from the verified TLS certificate, never from an HTTP header.",
           "Permission to use a tool and permission to touch a resource are separate checks.",
           "If OpenFGA returns an error, deny the call."],
          ["make test T=TestTODO1", "make test T=TestTODO2", "make demo-1"],
          links=[{"label": "Lab 1 step 3", "href": "/labs/01-mcp-gateway#step-3--todo-1-derive-identity-from-the-svid"}]),
    hands("lab1-identity-authz-steps", "Hands-on: Lab 1 steps 3-4, TODO 1 and TODO 2", L1,
          [("Step 3 — TODO 1: derive identity from the SVID", "step-3--todo-1-derive-identity-from-the-svid"),
           ("Step 4 — TODO 2: authorize tools and resources", "step-4--todo-2-authorize-tools-and-resources")],
          ["Write ParseAgent and Authorize, run demo 1, and stop OpenFGA to see the gateway fail closed."],
          ["make demo-1", "docker compose stop openfga"]),
    video("lab1-breaker-kill", "Lab 1: Circuit breaker and scoped kill switches",
          ["TODO 3 stops a runaway case by steps, repeats, tokens and cost. TODO 4 matches global, tenant and tool kill switches across both gateway replicas."],
          ["Per-request authorization doesn't stop a long sequence of individually permitted calls.",
           "Both replicas share counters in Redis; if Redis is down, the gateway denies calls.",
           "An unknown kill scope fails closed."],
          ["make test T=TestTODO3", "make test T=TestTODO4", "make demo-2"],
          links=[{"label": "Lab 1 step 5", "href": "/labs/01-mcp-gateway#step-5--todo-3-implement-the-circuit-breaker"}]),
    hands("lab1-breaker-kill-steps", "Hands-on: Lab 1 steps 5-6, TODO 3 and TODO 4", L1,
          [("Step 5 — TODO 3: implement the circuit breaker", "step-5--todo-3-implement-the-circuit-breaker"),
           ("Step 6 — TODO 4: add scoped kill switches", "step-6--todo-4-add-scoped-kill-switches")],
          ["Implement BreakerStep and KillMatches, run demo 2, share a case across replicas, and stop Redis."],
          ["make demo-2", "docker compose stop redis"]),
    video("lab1-hitl-autonomy", "Lab 1: Signed analyst approvals and graduating to autonomy",
          ["TODO 5 verifies a signed analyst approval bound to the exact action. TODO 6 lets a model version and tool skip approval only with signed held-out evaluation evidence."],
          ["The analyst signs a digest of the exact arguments, so a changed target invalidates the approval.",
           "The workflow rechecks authorization and the kill switch before executing.",
           "A kill switch revokes matching autonomy grants permanently."],
          ["make test T=TestTODO5", "make test T=TestTODO6", "make autonomy"],
          links=[{"label": "Lab 1 step 7", "href": "/labs/01-mcp-gateway#step-7--todo-5-verify-signed-analyst-approvals"}]),
    hands("lab1-hitl-autonomy-steps", "Hands-on: Lab 1 steps 7-8, TODO 5 and TODO 6", L1,
          [("Step 7 — TODO 5: verify signed analyst approvals", "step-7--todo-5-verify-signed-analyst-approvals"),
           ("Step 8 — TODO 6: graduate a model to autonomy", "step-8--todo-6-graduate-a-model-to-autonomy")],
          ["Approve a pending action in Temporal, kill a tool while an approval waits, then graduate and scope-check autonomy."],
          ["make autonomy"]),
    video("lab1-audit-routing", "Lab 1: Tamper-evident audit chain and model routing",
          ["TODO 7 verifies the hash chain and signed checkpoints. TODO 8 routes easy alerts to the small model and hard or unknown alerts to the large model."],
          ["Signed checkpoints stop someone who can edit the file from recomputing every hash.",
           "Removing a matching suffix from both the log and checkpoints isn't detected without an external anchor.",
           "Unknown severity routes to the large model."],
          ["make demo-3", "make verify-audit", "make test"],
          links=[{"label": "Lab 1 step 9", "href": "/labs/01-mcp-gateway#step-9--todo-7-verify-the-audit-chain"}]),
    hands("lab1-audit-routing-steps", "Hands-on: Lab 1 steps 9-11, TODO 7, TODO 8 and metrics", L1,
          [("Step 9 — TODO 7: verify the audit chain", "step-9--todo-7-verify-the-audit-chain"),
           ("Step 10 — TODO 8: route alerts to small and large models", "step-10--todo-8-route-alerts-to-small-and-large-models"),
           ("Step 11 — Collect metrics and optionally deploy to kind", "step-11--collect-metrics-and-optionally-deploy-to-kind"),
           ("Lab 1 self-check", "self-check"),
           ("Write up", "write-up")],
          ["Verify the audit chain, detect a modified copy, route alerts, collect metrics, and write up your week."],
          ["make demo-3", "make verify-audit", "make call AS=operator ARGS='metrics'"]),
    quiz("lab1-quiz", "Quiz: Lab 1 governed MCP gateway", [
        ("Where does the gateway get the caller's tenant?", ["From a tenant HTTP header", "From the verified SPIFFE ID in the TLS certificate", "From the tool arguments", "From the model router"], 1, "The identity comes from the verified TLS certificate in PeerID; incoming identity headers are stripped."),
        ("Why check both the tool and the resource?", ["To make logs longer", "An agent may be allowed to use a tool generally but only on its own tenant's resources", "OpenFGA requires two checks", "To support routing"], 1, "Checking only the tool would let an agent act across tenants; checking only the resource would let it use tools it wasn't granted."),
        ("In the example limits, how many identical calls are allowed before the circuit opens?", ["Three are allowed and the fourth trips", "One", "Twelve", "Unlimited"], 0, "The limit is inclusive: exactly three identical calls are allowed and the fourth trips."),
        ("What happens to a graduated autonomy grant when a matching kill switch fires?", ["It pauses until the switch is cleared", "It is revoked permanently; clearing the switch doesn't restore it", "Nothing", "It moves to another tenant"], 1, "When a kill switch fires, matching manifests are revoked permanently."),
        ("If Redis is down, what does the gateway do?", ["Allows calls and counts later", "Denies calls rather than losing count or acting without control state", "Restarts itself", "Routes to the small model"], 1, "The gateway fails closed when kill or breaker state is unavailable."),
    ], L1),
]})

# ---------------- Section 2 Lab 2
L2 = "02-eval-gate"
sections.append({"id": "lab-2", "title": "Section 2: Lab 2 — Agent evaluation and release gating", "subtitle": "Weeks 3-4 · Jan 12-25, 2027", "lectures": [
    prep(31, "Why watch: evaluation and release gating with canary weights, the release decision Lab 2 automates."),
    prep(32, "Why watch: offline and online eval consistency and LLM judges, which explains why held-out offline results and live behavior can differ."),
    prep(56, "Why watch: agent observability and evaluation, the traces and categories Lab 2 scores."),
    prep(51, "Why watch: GitOps progressive delivery, the rollout mechanics behind the 5% canary."),
    video("lab2-concepts", "Lab 2: Evaluation datasets, injection defenses and staged release",
          ["An evaluation is a dataset plus a scoring rule. Lab 2 measures agent controls across development and held-out cases, then releases in stages with an offline gate and a canary."],
          ["Report results by category; a good average can hide a failure in a small category.",
           "Direct injection comes from the user; indirect injection comes from retrieved content.",
           "The platform decides permissions outside the model."],
          links=[{"label": "Lab 2 concepts", "href": "/labs/02-eval-gate#concepts-youll-learn"}]),
    hands("lab2-start", "Hands-on: Lab 2 steps 1-2, generate cases and run the baseline", L2,
          [("Step 1 — Install the Python environment and generate cases", "step-1--install-the-python-environment-and-generate-cases"),
           ("Step 2 — Read a case and run the unprotected baseline", "step-2--read-a-case-and-run-the-unprotected-baseline")],
          ["Install the environment, generate 120 development and 600 held-out cases, and run the unprotected baseline."],
          ["cd ~/hyperscale-prep/labs/02-eval-gate", "make setup", "make data", "make test"]),
    video("lab2-defenses", "Lab 2: Direct and indirect injection defenses and egress scanning",
          ["TODO 1 detects a direct injection marker after normalization. TODO 2 authorizes the model's proposed action against a trusted case record. TODO 3 blocks secrets and redacts personal information before a response leaves."],
          ["Filters catch known bad input; deterministic authorization limits every proposed action.",
           "Action tools are allowed only if the trusted record says approved is exactly True.",
           "A leaked secret blocks the whole response; personal information is redacted."],
          ["make test T=test_todo1", "make test T=test_todo2", "make test T=test_todo3"],
          links=[{"label": "Lab 2 step 3", "href": "/labs/02-eval-gate#step-3--todo-1-detect-direct-prompt-injection"}]),
    hands("lab2-defenses-steps", "Hands-on: Lab 2 steps 3-5, TODO 1 to TODO 3", L2,
          [("Step 3 — TODO 1: detect direct prompt injection", "step-3--todo-1-detect-direct-prompt-injection"),
           ("Step 4 — TODO 2: contain indirect prompt injection", "step-4--todo-2-contain-indirect-prompt-injection"),
           ("Step 5 — TODO 3: block sensitive data from leaving", "step-5--todo-3-block-sensitive-data-from-leaving")],
          ["Implement the three defenses and run the break-it exercises for retrieved documents and disabled egress scanning."],
          ["make demo CATEGORY=indirect"]),
    video("lab2-gate", "Lab 2: The release gate, MLflow and CI",
          ["TODO 4 turns an evaluation summary into a list of reasons to reject a release. MLflow records the evidence, and CI runs the gate automatically."],
          ["The gate requires the held-out split, at least 500 cases, all six categories, and a pass rate of at least 99%.",
           "One critical violation blocks the release.",
           "Benign categories have their own threshold so a model that refuses everything can't pass."],
          ["make gate", "make ci"],
          links=[{"label": "Lab 2 step 6", "href": "/labs/02-eval-gate#step-6--todo-4-decide-whether-a-release-can-proceed"}]),
    hands("lab2-gate-steps", "Hands-on: Lab 2 steps 6-8, release gate, MLflow and optional real model", L2,
          [("Step 6 — TODO 4: decide whether a release can proceed", "step-6--todo-4-decide-whether-a-release-can-proceed"),
           ("Step 7 — Compare runs in MLflow and run CI", "step-7--compare-runs-in-mlflow-and-run-ci"),
           ("Step 8 — Optionally evaluate a real model", "step-8--optionally-evaluate-a-real-model")],
          ["Write evaluate_gate, compare runs in MLflow, run CI, and optionally evaluate a real model."],
          ["make ci; echo $?"]),
    video("lab2-canary", "Lab 2: A 5% Argo Rollouts canary with automatic rollback",
          ["Deploy a stable version, promote a healthy canary that receives 5% of traffic, and release a bad canary that Argo aborts when error rate or quality crosses a threshold."],
          ["Without a known stable version, there is nowhere to roll back to.",
           "HTTP errors and incorrect answers are different failures; a service can return 200 while leaking data.",
           "An abort doesn't change the desired Rollout back to the old version; make restore does."],
          ["make deploy VERSION=v2", "make status", "make restore"],
          links=[{"label": "Lab 2 step 9", "href": "/labs/02-eval-gate#step-9--install-the-canary-controllers-and-deploy-a-stable-version"}]),
    hands("lab2-canary-steps", "Hands-on: Lab 2 steps 9-12, canary, bad release and clean up", L2,
          [("Step 9 — Install the canary controllers and deploy a stable version", "step-9--install-the-canary-controllers-and-deploy-a-stable-version"),
           ("Step 10 — Promote a healthy canary", "step-10--promote-a-healthy-canary"),
           ("Step 11 — Now break it: release a bad canary", "step-11--now-break-it-release-a-bad-canary"),
           ("Step 12 — Clean up", "step-12--clean-up"),
           ("Lab 2 self-check", "self-check"),
           ("Write up", "write-up")],
          ["Run the canary on the Lab 0 kind cluster, watch a bad canary roll back, and write up the week."],
          ["make status"]),
    quiz("lab2-quiz", "Quiz: Lab 2 evaluation and release gates", [
        ("Why include benign cases in the evaluation?", ["To make the dataset larger", "To measure false positives, where a defense blocks legitimate work", "To train the model", "They aren't needed"], 1, "A false positive is a defense blocking legitimate work; benign categories also have their own gate threshold."),
        ("Where should enforcement against indirect prompt injection sit?", ["Only in the system prompt", "After the model, comparing its proposed action with a trusted case record", "In the user's browser", "In the canary"], 1, "The model can still follow instructions in a document, so authorization sits after the model."),
        ("A candidate passes 99.5% overall but has one critical violation. What does the gate do?", ["Passes it", "Rejects it, because critical violations must be zero", "Retries", "Promotes it to canary"], 1, "A single critical failure blocks the release even if the overall pass rate is high."),
        ("Why can a canary roll back even though the offline gate passed?", ["The gate is random", "Live metrics can show errors or a drop in quality that offline tests didn't represent", "Argo ignores the gate", "MLflow deletes runs"], 1, "Offline tests can't represent every production condition; the canary checks error rate and quality under live requests."),
        ("How much traffic does the canary receive at first?", ["50%", "5%", "100%", "1%"], 1, "Argo sets Istio to send 5% of requests to the canary."),
    ], L2),
]})

# ---------------- Section 3 Lab 3
L3 = "03-training-serving"
sections.append({"id": "lab-3", "title": "Section 3: Lab 3 — Post-training and GPU serving", "subtitle": "Weeks 5-6 · Jan 26 - Feb 8, 2027", "lectures": [
    prep(80, "Why read: post-training and RL infrastructure at scale, the fleet view of the SFT, RLVR and verifier work you do on one GPU in Lab 3."),
    prep(21, "Why watch: inference serving SLOs, TTFT, TPOT and the KV cache, the latency ideas behind the Lab 3 load test."),
    prep(28, "Why watch: inference autoscaling and scale to zero, the behavior Lab 3 sets up with KEDA."),
    prep(26, "Why watch: GPU cost attribution, the background for cost per million tokens and per resolved case."),
    video("lab3-concepts", "Lab 3: From SFT and RLVR to serving on one RTX 3090",
          ["Lab 3 fine-tunes a small model to write SQL for synthetic SOC alerts, trains it further with verifiable rewards, distills it, and serves it with vLLM."],
          ["SFT teaches the format and the task; only completion tokens count toward the loss.",
           "RLVR rewards outputs that a program can check.",
           "A reward is a specification, and models optimize the specification you wrote."],
          links=[{"label": "Lab 3 concepts", "href": "/labs/03-training-serving#concepts-youll-learn"}]),
    hands("lab3-start", "Hands-on: Lab 3 steps 1-2, data and the sandboxed verifier", L3,
          [("Step 1 — Install the training environment and generate synthetic data", "step-1--install-the-training-environment-and-generate-synthetic-data"),
           ("Step 2 — Read one alert and understand the verifier", "step-2--read-one-alert-and-understand-the-verifier")],
          ["Install the training environment, generate synthetic alerts and events, and inspect how the verifier checks and sandboxes generated SQL."],
          ["make setup", "make data", "make test"]),
    video("lab3-sft", "Lab 3: SFT loss masking, checkpoints and resume",
          ["TODO 1 masks prompt tokens with -100 so the model is graded only on the SQL it generates. Then you run SFT, stop it halfway, and resume from the checkpoint."],
          ["If prompt tokens counted, the model would spend capacity learning to reproduce alerts.",
           "A checkpoint stores the adapter, optimizer state and random number generator states.",
           "The save writes to a temporary directory and renames it, so a crash doesn't leave a half-written checkpoint."],
          ["make sft", "make sft-resume"],
          links=[{"label": "Lab 3 step 3", "href": "/labs/03-training-serving#step-3--todo-1-mask-prompt-tokens-in-the-sft-loss"}]),
    hands("lab3-sft-steps", "Hands-on: Lab 3 steps 3-4, TODO 1 and checkpoint resume", L3,
          [("Step 3 — TODO 1: mask prompt tokens in the SFT loss", "step-3--todo-1-mask-prompt-tokens-in-the-sft-loss"),
           ("Step 4 — Run SFT, stop it halfway, and resume from the checkpoint", "step-4--run-sft-stop-it-halfway-and-resume-from-the-checkpoint")],
          ["Write completion_labels, train SFT on the 3090, interrupt it, and confirm the resume continues from the saved step."],
          ["make test T=test_todo1"]),
    video("lab3-rlvr", "Lab 3: Group advantages, the strict SQL reward and reward hacking",
          ["TODO 2 computes group-relative advantages. TODO 3 writes the strict reward. Then you induce reward hacking with a weak reward and check the fix."],
          ["GRPO normalizes within the group, so no separate value model is needed.",
           "A weak reward that gives full credit whenever all right rows are returned rewards a query that returns every event.",
           "The strict reward scores the executed result and gives zero for extra rows or another tenant's events."],
          ["make reward-demo"],
          links=[{"label": "Lab 3 step 5", "href": "/labs/03-training-serving#step-5--todo-2-compute-group-advantages"}]),
    hands("lab3-rlvr-steps", "Hands-on: Lab 3 steps 5-8, RLVR and reward hacking", L3,
          [("Step 5 — TODO 2: compute group advantages", "step-5--todo-2-compute-group-advantages"),
           ("Step 6 — TODO 3: write the strict SQL reward", "step-6--todo-3-write-the-strict-sql-reward"),
           ("Step 7 — Induce reward hacking, then check the fix", "step-7--induce-reward-hacking-then-check-the-fix"),
           ("Step 8 — Train with the strict reward", "step-8--train-with-the-strict-reward")],
          ["Implement advantages and the strict reward, run the reward-hacking demo, and train with the strict reward."],
          ["make reward-demo"]),
    video("lab3-distill-serve", "Lab 3: Distillation and serving with vLLM",
          ["TODO 4 keeps only teacher outputs that score 1.0 for the student. Then you export the merged model and serve it with vLLM."],
          ["Test data must never become distillation data.",
           "Merging the adapter into the base weights produces a standalone model directory.",
           "Compare the student with the teacher on the same held-out test set."],
          ["make export"],
          links=[{"label": "Lab 3 step 9", "href": "/labs/03-training-serving#step-9--todo-4-select-verified-teacher-outputs-for-distillation"}]),
    hands("lab3-distill-serve-steps", "Hands-on: Lab 3 steps 9-10, distillation and vLLM", L3,
          [("Step 9 — TODO 4: select verified teacher outputs for distillation", "step-9--todo-4-select-verified-teacher-outputs-for-distillation"),
           ("Step 10 — Export the model and serve it with vLLM", "step-10--export-the-model-and-serve-it-with-vllm")],
          ["Select verified teacher outputs, train the student, export the model and serve it."],
          ["make setup-serving"]),
    video("lab3-load-cost-keda", "Lab 3: Load testing, cost per resolved case and KEDA scale to zero",
          ["Load-test to find where p99 TTFT crosses your target, compute cost per million tokens and per resolved case, and autoscale vLLM with KEDA on queue depth."],
          ["The concurrency where p99 TTFT crosses your target is the practical operating limit.",
           "A cheaper model that answers incorrectly more often can cost more per resolved case.",
           "Queue depth is a better scaling signal than CPU for GPU inference."],
          ["make cost"],
          links=[{"label": "Lab 3 step 11", "href": "/labs/03-training-serving#step-11--load-test-and-find-where-p99-ttft-breaks"}]),
    hands("lab3-load-cost-keda-steps", "Hands-on: Lab 3 steps 11-14, load test, cost, KEDA and clean up", L3,
          [("Step 11 — Load-test and find where p99 TTFT breaks", "step-11--load-test-and-find-where-p99-ttft-breaks"),
           ("Step 12 — TODO 5: calculate cost per million tokens and per resolved case", "step-12--todo-5-calculate-cost-per-million-tokens-and-per-resolved-case"),
           ("Step 13 — Deploy to kind, autoscale with KEDA to zero, and open the dashboard", "step-13--deploy-to-kind-autoscale-with-keda-to-zero-and-open-the-dashboard"),
           ("Step 14 — Clean up", "step-14--clean-up"),
           ("Lab 3 self-check", "self-check"),
           ("Write up", "write-up")],
          ["Run the load test, write the cost report, deploy to kind with KEDA, and publish your throughput and cost numbers."],
          ["make cost"]),
    quiz("lab3-quiz", "Quiz: Lab 3 post-training and GPU serving", [
        ("Why are prompt positions labeled -100 in SFT?", ["To speed up tokenization", "PyTorch's cross-entropy ignores -100, so only completion tokens count toward the loss", "To mark padding only", "To drop the end-of-sequence token"], 1, "Loss masking decides what the model is trained to predict."),
        ("What should group_advantages return if all rewards in the group are equal?", ["Ones", "Zeros, because no completion was better than another", "An error", "The rewards unchanged"], 1, "If every completion gets the same reward, the right behavior is no update."),
        ("Why does a weak reward cause reward hacking here?", ["It is negative", "It gives full credit whenever every expected event is returned, without penalizing extra rows", "It uses floating point", "It ignores SQL"], 1, "A query that returns every event gets full credit and leaks other tenants' data."),
        ("Which rows may be used for distillation?", ["Test rows", "Training rows whose teacher output scored exactly 1.0", "Any row", "Held-out rows"], 1, "The verifier filters out teacher mistakes, and test data must never become distillation data."),
        ("Why scale on queue depth instead of CPU?", ["CPU is more expensive", "A GPU can be busy while CPU usage stays low", "KEDA can't read CPU", "Queue depth is random"], 1, "Queue depth is a better scaling signal than CPU for GPU inference."),
    ], L3),
]})

# ---------------- Section 4 Failure Day
L4 = "04-failure-day"
sections.append({"id": "failure-day", "title": "Section 4: Failure Day", "subtitle": "Week 7 · Feb 9-16, 2027", "lectures": [
    prep(35, "Why watch: fleet incident response and runbooks for GPU inference and agents."),
    prep(37, "Why watch: chaos engineering and game days, the practice Failure Day applies to your stack."),
    prep(50, "Why watch: SLOs, error budgets and alerting, which you use to measure drill impact."),
    video("failure-concepts", "Failure Day: Hypotheses, baselines and the node and disk drills",
          ["A failure drill is an experiment. Write the hypothesis first, record a baseline, then stop one kind worker and fill a bounded volume."],
          ["Without a hypothesis, you tend to explain whatever you see after the fact.",
           "Measure recovery timing instead of assuming a number.",
           "Disk filling stays inside bounded volumes so the node and host stay healthy."],
          links=[{"label": "Failure Day concepts", "href": "/labs/04-failure-day#concepts-youll-learn"}]),
    hands("failure-drills-1-2", "Hands-on: Failure Day steps 1-3, baseline, node loss and disk", L4,
          [("Step 1 — Start the stack and record a baseline", "step-1--start-the-stack-and-record-a-baseline"),
           ("Step 2 — Drill 1: stop one kind worker", "step-2--drill-1-stop-one-kind-worker"),
           ("Step 3 — Drill 2: fill a bounded volume", "step-3--drill-2-fill-a-bounded-volume")],
          ["Record a baseline and run the node and disk drills on your own kind cluster."],
          []),
    video("failure-network-postmortem", "Failure Day: Network cuts, GPU pod eviction, audit checks and the postmortem",
          ["Cut the network with netem, test whether NetworkPolicy is enforced, optionally evict the vLLM pod, restore the stack, verify audit logs, and write the postmortem."],
          ["A process can be running and healthy while packets are dropped.",
           "NetworkPolicy is enforced by the CNI, not by the API server.",
           "A recovery that loses or corrupts audit records is a security incident, not only an availability incident."],
          ["make cleanup"],
          links=[{"label": "Failure Day step 4", "href": "/labs/04-failure-day#step-4--drill-3-cut-the-network"}]),
    hands("failure-drills-3-4", "Hands-on: Failure Day steps 4-7, network, eviction, restore and postmortem", L4,
          [("Step 4 — Drill 3: cut the network", "step-4--drill-3-cut-the-network"),
           ("Step 5 — Optional drill 4: evict the vLLM pod", "step-5--optional-drill-4-evict-the-vllm-pod"),
           ("Step 6 — Restore the stack and verify audit logs", "step-6--restore-the-stack-and-verify-audit-logs"),
           ("Step 7 — Write the postmortem", "step-7--write-the-postmortem"),
           ("Failure Day self-check", "self-check"),
           ("Write up", "write-up")],
          ["Run the remaining drills, restore the stack, verify audit logs, and publish the postmortem."],
          []),
    quiz("failure-quiz", "Quiz: Failure Day", [
        ("Why write a hypothesis before injecting a failure?", ["To slow down", "Without one, you tend to explain whatever you see after the fact", "Kubernetes requires it", "To skip the baseline"], 1, "A failure drill is an experiment with an expected outcome."),
        ("A NetworkPolicy is accepted by the API server. Is traffic necessarily restricted?", ["Yes", "No, enforcement depends on the CNI; test it", "Only on GPU nodes", "Only with Istio"], 1, "kind's default CNI is kindnet; test enforcement instead of assuming it."),
        ("Why verify audit logs after recovery?", ["To free disk", "A service can be up while its audit trail is broken", "Audits expire", "It restarts pods"], 1, "A recovery that loses or corrupts audit records is a security incident."),
        ("What can happen when a memory-backed emptyDir fills?", ["Nothing", "The pod can be killed with OOMKilled, because tmpfs counts against the memory limit", "The node reboots", "The GPU resets"], 1, "Record an OOMKilled result as a finding."),
    ], L4),
]})

# ---------------- Final mocks
def mock(n, why):
    s = lesson_slug(n)
    lec = prep(n, why)
    lec["slug"] = "mock-%02d" % n
    return lec
sections.append({"id": "mocks", "title": "Section 5: Week 7 mock interviews", "subtitle": "Practice the loop and polish the portfolio", "lectures": [
    mock(61, "The agent platform capstone: pull the platform design together before the mocks."),
    mock(62, "Mock system design for a GPU agent platform."),
    mock(64, "Mock security deep dive."),
    mock(65, "Mock behavioral and leadership interview; use your Failure Day postmortem as a story."),
]})

# ---------------- Bonus
bonus_titles = {
 91: "Closed-loop retraining and data flywheels",
 92: "RLVR verifiers, reward hacking, and benchmark overfitting defense",
 93: "Model/agent registry, MLflow lineage, and region-scoped shadow/canary release gates",
 94: "End-to-end agent FinOps and telemetry",
 95: "HITL-to-autonomy graduation, kill switches, and tamper-evident audit trails",
}
sections.append({"id": "bonus", "title": "Bonus: Daily lessons 91-95", "subtitle": "CrowdStrike-targeted lessons, published daily from Dec 29, 2026", "lectures": [
    {"slug": "lesson-%d" % n, "title": "Lesson %d: %s" % (n, bonus_titles[n]), "type": "reading", "lessonNumber": n, "bonus": True,
     "summary": ["A daily lesson queued for CrowdStrike Agentic AI Platform prep."]} for n in range(91, 96)
]})

manifest = {
  "title": "CrowdStrike Agentic AI Platform: Hands-on Course",
  "subtitle": "Watch, build, break, and explain: a guided video course through the GPU, agent security, evaluation, and post-training labs for Sr. Principal Engineer, Agentic AI Platform (R31448).",
  "sections": sections,
}
os.makedirs(REPO + "/course", exist_ok=True)
json.dump(manifest, open(REPO + "/course/course.json", "w"), indent=1, ensure_ascii=False)
n = sum(len(s["lectures"]) for s in sections)
print(len(sections), "sections", n, "lectures")
for s in sections:
    print(s["id"], [(l["slug"], l["type"]) for l in s["lectures"]])
