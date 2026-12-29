#!/usr/bin/env bash
# Shared helpers for the Failure Day drills. Every drill is scoped to the
# hyperscale-labs kind cluster and refuses to run anywhere else.
set -euo pipefail

CLUSTER="${CLUSTER:-hyperscale-labs}"
CTX="kind-$CLUSTER"
K=(kubectl --context "$CTX")
OUT="${OUT:-$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/.state}"
mkdir -p "$OUT"

need() { command -v "$1" >/dev/null || { echo "Missing required command: $1" >&2; exit 1; }; }

guard() {
  need docker; need kubectl
  if ! kubectl config get-contexts -o name | grep -Fxq "$CTX"; then
    echo "Context $CTX not found. Failure Day only runs against the kind cluster from Lab 0." >&2
    exit 1
  fi
}

stamp() { date +%Y%m%d-%H%M%S; }

# Node that runs a given pod label, or empty if none.
node_of() {
  local ns="$1" selector="$2"
  "${K[@]}" -n "$ns" get pods -l "$selector" -o jsonpath='{.items[0].spec.nodeName}' 2>/dev/null || true
}

log() { printf '[%s] %s\n' "$(date +%H:%M:%S)" "$*"; }
