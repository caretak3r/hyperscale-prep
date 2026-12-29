#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
CLUSTER="${CLUSTER:-hyperscale-labs}"
K=(kubectl --context "kind-$CLUSTER")

helm repo add argo https://argoproj.github.io/argo-helm --force-update
helm --kube-context "kind-$CLUSTER" upgrade --install argo-rollouts argo/argo-rollouts \
  --version 2.44.2 -n argo-rollouts --create-namespace --wait --timeout 5m

helm --kube-context "kind-$CLUSTER" upgrade --install istio-base oci://ghcr.io/istio/release/charts/base \
  --version 1.32.2 -n istio-system --create-namespace --wait --timeout 5m
helm --kube-context "kind-$CLUSTER" upgrade --install istiod oci://ghcr.io/istio/release/charts/istiod \
  --version 1.32.2 -n istio-system --wait --timeout 5m

"${K[@]}" create namespace soc-eval --dry-run=client -o yaml | "${K[@]}" apply -f -
python3 k8s/render.py --part infra --image unused | "${K[@]}" apply -f -
