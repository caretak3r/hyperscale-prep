#!/usr/bin/env bash
# Drill 3: cut traffic to the Lab 1 pod.
#   drill-network.sh netem [seconds]   100% packet loss on the node interface of the Lab 1 pod
#   drill-network.sh policy            deny-all-ingress NetworkPolicy; shows whether the CNI enforces it
source "$(dirname "$0")/lib.sh"
guard
mode="${1:-netem}"
hold="${2:-60}"
here="$(cd "$(dirname "$0")" && pwd)"

probe() {
  timeout 45 "${K[@]}" -n soc-lab exec deployment/soc -c runner -- /opt/lab/lab demo 1 2>&1 | tail -5 \
    || echo "probe failed or timed out"
}

case "$mode" in
  netem)
    node=$(node_of soc-lab app=soc)
    [[ -n "$node" ]] || { echo "Lab 1 pod not found in soc-lab" >&2; exit 1; }
    if ! docker exec "$node" sh -c 'command -v tc' >/dev/null 2>&1; then
      echo "tc is not installed in $node. Installing iproute2 inside the kind node for this drill."
      docker exec "$node" sh -c 'apt-get update -qq && apt-get install -y -qq iproute2' >/dev/null
    fi
    restore() {
      log "removing netem from $node eth0"
      docker exec "$node" tc qdisc del dev eth0 root 2>/dev/null || true
      docker exec "$node" tc qdisc show dev eth0 || true
    }
    trap restore EXIT
    log "baseline demo"
    probe
    log "adding 100% packet loss on $node eth0 for $hold seconds"
    docker exec "$node" tc qdisc add dev eth0 root netem loss 100%
    docker exec "$node" tc qdisc show dev eth0
    end=$(( $(date +%s) + hold ))
    while (( $(date +%s) < end )); do
      printf '%s ' "$(date +%H:%M:%S)"
      "${K[@]}" get node "$node" --no-headers || true
      sleep 10
    done
    log "demo while the network is cut (expect failures or timeouts)"
    probe
    restore
    trap - EXIT
    log "demo after recovery"
    probe
    ;;
  policy)
    log "baseline demo"
    probe
    "${K[@]}" apply -f "$here/deny-ingress.yaml"
    sleep 5
    log "demo with deny-ingress NetworkPolicy applied"
    probe
    echo "If the demo still succeeds, this cluster's CNI is not enforcing NetworkPolicy."
    echo "Remove it with: kubectl --context $CTX delete -f $here/deny-ingress.yaml"
    ;;
  *) echo "usage: $0 netem|policy [seconds]" >&2; exit 2 ;;
esac
