#!/usr/bin/env bash
# Drill 1: stop one kind worker container, watch recovery, then start it again.
# Usage: drill-node.sh cpu|gpu [seconds]
source "$(dirname "$0")/lib.sh"
guard
which="${1:-cpu}"
hold="${2:-120}"
case "$which" in
  cpu) node="$CLUSTER-worker2" ;;
  gpu) node="$CLUSTER-worker" ;;
  *) echo "usage: $0 cpu|gpu [seconds]" >&2; exit 2 ;;
esac
docker inspect "$node" >/dev/null

restore() {
  log "starting $node"
  docker start "$node" >/dev/null || true
  "${K[@]}" wait --for=condition=Ready "node/$node" --timeout=180s || true
}
trap restore EXIT

log "pods on $node before the drill"
"${K[@]}" get pods -A -o wide --field-selector "spec.nodeName=$node"
log "stopping kind node $node for $hold seconds"
start=$(date +%s)
docker stop "$node" >/dev/null

while (( $(date +%s) - start < hold )); do
  printf '%s ' "$(date +%H:%M:%S)"
  "${K[@]}" get node "$node" --no-headers 2>&1 | awk '{print $1, $2}' || true
  "${K[@]}" get pods -A --field-selector "spec.nodeName=$node" --no-headers 2>/dev/null \
    | awk '{printf "  %s/%s %s\n", $1, $2, $4}' || true
  sleep 10
done

restore
trap - EXIT
log "pods after recovery"
"${K[@]}" get pods -A -o wide
