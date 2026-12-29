#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
CLUSTER="${CLUSTER:-hyperscale-labs}"
K=(kubectl --context "kind-$CLUSTER")
MODEL_DIR="${MODEL_DIR:-.state/merged}"
if [[ ! -f "$MODEL_DIR/config.json" ]]; then
  echo "Merged model not found in $MODEL_DIR. Run make export first." >&2
  exit 1
fi

helm repo add kedacore https://kedacore.github.io/charts --force-update
helm --kube-context "kind-$CLUSTER" upgrade --install keda kedacore/keda \
  --version 2.21.2 -n keda --create-namespace --wait --timeout 5m

TAG="$(date +%s)"
MODEL_IMAGE="soc-vllm:$TAG"
QUEUE_IMAGE="soc-queue:$TAG"
docker build -f Dockerfile.vllm -t "$MODEL_IMAGE" "$MODEL_DIR"
docker build -f Dockerfile.queue -t "$QUEUE_IMAGE" .
kind load docker-image "$MODEL_IMAGE" "$QUEUE_IMAGE" --name "$CLUSTER"

.venv/bin/python - "$MODEL_IMAGE" "$QUEUE_IMAGE" > .state/serving.yaml <<'PY'
import sys, yaml
from pathlib import Path
docs = list(yaml.safe_load_all(Path("k8s/serving.yaml").read_text()))
for d in docs:
    if d["kind"] == "Deployment":
        d["spec"]["template"]["spec"]["containers"][0]["image"] = sys.argv[1] if d["metadata"]["name"] == "vllm" else sys.argv[2]
yaml.safe_dump_all(docs, sys.stdout, sort_keys=False)
PY
"${K[@]}" apply -f .state/serving.yaml
"${K[@]}" apply -f k8s/dashboard.yaml
"${K[@]}" -n soc-serving rollout status deployment/queue --timeout=180s
