#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
CLUSTER="${CLUSTER:-hyperscale-labs}"
K=(kubectl --context "kind-$CLUSTER")
"${K[@]}" delete pod gpu-smoke --ignore-not-found --wait=true
"${K[@]}" apply -f smoke.yaml
phase=""
for i in $(seq 1 90); do
  phase=$("${K[@]}" get pod gpu-smoke -o jsonpath='{.status.phase}')
  [[ "$phase" == "Succeeded" || "$phase" == "Failed" ]] && break
  sleep 2
done
"${K[@]}" logs gpu-smoke || true
if [[ "${phase:-}" != "Succeeded" ]]; then
  "${K[@]}" describe pod gpu-smoke >&2
  exit 1
fi
