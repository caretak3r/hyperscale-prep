#!/usr/bin/env bash
# Restore anything a drill may have left behind.
source "$(dirname "$0")/lib.sh"
guard
here="$(cd "$(dirname "$0")" && pwd)"
for node in "$CLUSTER-worker" "$CLUSTER-worker2"; do
  docker start "$node" >/dev/null 2>&1 || true
  docker exec "$node" tc qdisc del dev eth0 root 2>/dev/null || true
done
"${K[@]}" delete -f "$here/deny-ingress.yaml" --ignore-not-found
"${K[@]}" delete namespace failure-day --ignore-not-found
"${K[@]}" wait --for=condition=Ready nodes --all --timeout=180s
"${K[@]}" get nodes
"${K[@]}" get pods -A
