#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
CLUSTER="${CLUSTER:-hyperscale-labs}"
VERSION="${1:?usage: deploy.sh VERSION [none|errors|quality]}"
FAULT="${2:-none}"
if [[ ! "$VERSION" =~ ^[a-z0-9][a-z0-9-]*$ ]]; then
  echo "VERSION must contain lowercase letters, digits, or hyphens" >&2
  exit 2
fi
K=(kubectl --context "kind-$CLUSTER")
PY="${PYTHON:-.venv/bin/python}"

# Re-evaluate and gate immediately before building the deployment artifact.
"$PY" evaluate.py run
"$PY" evaluate.py gate

IMAGE="soc-eval:$VERSION-$(date +%s)"
docker build -t "$IMAGE" .
kind load docker-image "$IMAGE" --name "$CLUSTER"

REF=()
if [[ "${LAB_REFERENCE:-0}" == 1 ]]; then REF=(--reference); fi
"$PY" k8s/render.py --part rollout --image "$IMAGE" --version "$VERSION" --fault "$FAULT" "${REF[@]}" > .state/rollout.json
"$PY" k8s/render.py --part traffic --image "$IMAGE" > .state/traffic.json

if "${K[@]}" -n soc-eval get rollout triage >/dev/null 2>&1; then
  # Preserve the approved previous deployment so the learner can restore it.
  status=$("${K[@]}" -n soc-eval get rollout triage -o jsonpath='{.status.phase}')
  if [[ "$status" == "Healthy" ]]; then
    cp .state/current-rollout.json .state/previous-rollout.json
  fi
  "$PY" -c 'import json; r=json.load(open(".state/rollout.json"))["items"][0]; print(json.dumps({"spec":{"template":r["spec"]["template"],"strategy":r["spec"]["strategy"]}}))' > .state/patch.json
  "${K[@]}" -n soc-eval patch rollout triage --type merge --patch-file .state/patch.json
else
  "${K[@]}" apply -f .state/rollout.json
  cp .state/rollout.json .state/previous-rollout.json
fi
cp .state/rollout.json .state/current-rollout.json

if ! "${K[@]}" -n soc-eval get deployment traffic >/dev/null 2>&1; then
  "${K[@]}" apply -f .state/traffic.json
fi
echo "Submitted $VERSION ($FAULT). Image: $IMAGE"
