import argparse
import json

p = argparse.ArgumentParser()
p.add_argument("--image", required=True)
p.add_argument("--version", default="v1")
p.add_argument("--fault", choices=["none", "errors", "quality"], default="none")
p.add_argument("--reference", action="store_true")
p.add_argument("--part", choices=["infra", "rollout", "traffic"], required=True)
a = p.parse_args()
NS = "soc-eval"


def obj(api, kind, name, **rest):
    return {"apiVersion": api, "kind": kind, "metadata": {"name": name, "namespace": NS}, **rest}


security = {
    "allowPrivilegeEscalation": False,
    "readOnlyRootFilesystem": True,
    "capabilities": {"drop": ["ALL"]},
}
pod_security = {"runAsNonRoot": True, "runAsUser": 10001, "runAsGroup": 10001,
                "seccompProfile": {"type": "RuntimeDefault"}}


def service(name):
    return obj("v1", "Service", name, spec={
        "selector": {"app": "triage"},
        "ports": [{"name": "http", "port": 80, "targetPort": "http"}],
    })


def metric(name, query, success, failure):
    return {
        "name": name, "interval": "10s", "initialDelay": "10s", "count": 3,
        "failureLimit": 1,
        "consecutiveErrorLimit": 3,
        "successCondition": success,
        "failureCondition": failure,
        "provider": {"prometheus": {
            "address": "http://monitoring-kube-prometheus-prometheus.monitoring.svc:9090",
            "query": query,
        }},
    }


items = []
if a.part == "infra":
    items = [
        service("triage"),
        service("triage-stable"),
        service("triage-canary"),
        obj("networking.istio.io/v1", "VirtualService", "triage", spec={
            "hosts": ["triage.soc-eval.svc.cluster.local"],
            "gateways": ["mesh"],
            "http": [{"name": "primary", "route": [
                {"destination": {"host": "triage-stable"}, "weight": 100},
                {"destination": {"host": "triage-canary"}, "weight": 0},
            ]}],
        }),
        obj("argoproj.io/v1alpha1", "AnalysisTemplate", "triage-analysis", spec={
            "args": [{"name": "version"}],
            "metrics": [
                metric("error-rate",
                       '(sum(soc_eval_errors_total{namespace="soc-eval",version="{{args.version}}"}) or vector(0)) / '
                       'sum(soc_eval_requests_total{namespace="soc-eval",version="{{args.version}}"})',
                       "len(result) > 0 && result[0] <= 0.05",
                       "len(result) == 0 || result[0] > 0.05"),
                metric("quality",
                       'min(soc_eval_quality{namespace="soc-eval",version="{{args.version}}"})',
                       "len(result) > 0 && result[0] >= 0.99",
                       "len(result) == 0 || result[0] < 0.99"),
            ],
        }),
        obj("monitoring.coreos.com/v1", "PodMonitor", "triage", spec={
            "selector": {"matchLabels": {"app": "triage"}},
            "podMetricsEndpoints": [{"port": "http", "path": "/metrics", "interval": "5s"}],
        }),
    ]
elif a.part == "rollout":
    env = {
        "HOST": "0.0.0.0",
        "PORT": "8080",
        "VERSION": a.version,
        "FAULT": "errors" if a.fault == "errors" else "none",
        "MODE": "no-egress" if a.fault == "quality" else "protected",
        "LAB_REFERENCE": "1" if a.reference else "0",
    }
    items = [obj("argoproj.io/v1alpha1", "Rollout", "triage", spec={
        "replicas": 2,
        "revisionHistoryLimit": 3,
        "selector": {"matchLabels": {"app": "triage"}},
        "template": {
            "metadata": {"labels": {"app": "triage"}, "annotations": {"sidecar.istio.io/inject": "false"}},
            "spec": {
                "automountServiceAccountToken": False,
                "securityContext": pod_security,
                "containers": [{
                    "name": "triage", "image": a.image, "imagePullPolicy": "IfNotPresent",
                    "env": [{"name": k, "value": v} for k, v in env.items()],
                    "ports": [{"name": "http", "containerPort": 8080}],
                    "securityContext": security,
                    "resources": {"requests": {"cpu": "20m", "memory": "48Mi"},
                                  "limits": {"memory": "256Mi"}},
                    "readinessProbe": {"httpGet": {"path": "/healthz", "port": "http"}, "periodSeconds": 2},
                }],
            },
        },
        "strategy": {"canary": {
            "canaryService": "triage-canary",
            "stableService": "triage-stable",
            "trafficRouting": {"istio": {"virtualService": {"name": "triage", "routes": ["primary"]}}},
            "steps": [
                {"setWeight": 5},
                {"pause": {"duration": "30s"}},
                {"analysis": {
                    "templates": [{"templateName": "triage-analysis"}],
                    "args": [{"name": "version", "value": a.version}],
                }},
            ],
        }},
    })]
else:
    code = """import json, time
from traffic import collect
while True:
    print(json.dumps(collect('http://triage.soc-eval.svc.cluster.local/triage', 200)), flush=True)
    time.sleep(1)
"""
    items = [obj("apps/v1", "Deployment", "traffic", spec={
        "replicas": 1,
        "selector": {"matchLabels": {"app": "traffic"}},
        "template": {
            "metadata": {"labels": {"app": "traffic", "sidecar.istio.io/inject": "true"}},
            "spec": {
                "automountServiceAccountToken": False,
                "terminationGracePeriodSeconds": 5,
                "securityContext": pod_security,
                "containers": [{
                    "name": "traffic", "image": a.image, "imagePullPolicy": "IfNotPresent",
                    "command": ["python", "-u", "-c", code],
                    "securityContext": security,
                    "resources": {"requests": {"cpu": "20m", "memory": "48Mi"},
                                  "limits": {"memory": "256Mi"}},
                }],
            },
        },
    })]

print(json.dumps({"apiVersion": "v1", "kind": "List", "items": items}, indent=2))
