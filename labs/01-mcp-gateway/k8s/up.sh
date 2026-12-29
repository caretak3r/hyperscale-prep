#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
CLUSTER="${CLUSTER:-hyperscale-labs}"
K=(kubectl --context "kind-$CLUSTER" -n soc-lab)
export LAB_UID="$(id -u)" LAB_GID="$(id -g)"

mkdir -p .state/k8s-keys
chmod 700 .state
docker compose build gateway1
IMAGE="soc-mcp-gateway:${BUILD_VARIANT:-current}"
docker tag "$IMAGE" soc-mcp-gateway:current
kind load docker-image soc-mcp-gateway:current --name "$CLUSTER"

kubectl --context "kind-$CLUSTER" apply -f k8s/namespace.yaml
"${K[@]}" create configmap spire-conf --from-file=spire/server.conf --from-file=spire/agent.conf --dry-run=client -o yaml | "${K[@]}" apply -f -
"${K[@]}" apply -f k8s/spire-server.yaml
"${K[@]}" rollout status deployment/spire-server --timeout=180s

server() { "${K[@]}" exec deployment/spire-server -- /opt/spire/bin/spire-server "$@"; }
ready=0
for i in $(seq 1 60); do
  if server healthcheck -socketPath /run/spire/server/private/api.sock >/dev/null 2>&1; then ready=1; break; fi
  sleep 1
done
[[ "$ready" == 1 ]] || { echo "SPIRE server did not start" >&2; exit 1; }

while read -r role id; do
  if out=$(server entry create -socketPath /run/spire/server/private/api.sock \
      -parentID spiffe://soc.local/host -spiffeID "$id" -selector "unix:path:/opt/lab/$role" 2>&1); then
    echo "registered $id"
  elif grep -q AlreadyExists <<<"$out"; then
    :
  else
    echo "$out" >&2; exit 1
  fi
done <<'ENTRIES'
gateway spiffe://soc.local/gateway
mock spiffe://soc.local/mock
operator spiffe://soc.local/operator
agent-a spiffe://soc.local/tenant/tenant-a/agent/triage
agent-b spiffe://soc.local/tenant/tenant-b/agent/triage
analyst-a spiffe://soc.local/tenant/tenant-a/analyst/alice
analyst-b spiffe://soc.local/tenant/tenant-b/analyst/bob
ENTRIES

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
if ! "${K[@]}" get secret soc-spire-bootstrap >/dev/null 2>&1; then
  server bundle show -socketPath /run/spire/server/private/api.sock -format pem > "$tmp/bundle.crt"
  server token generate -socketPath /run/spire/server/private/api.sock -spiffeID spiffe://soc.local/host -output json |
    python3 -c 'import json,sys; print(json.load(sys.stdin)["value"])' > "$tmp/join-token"
  "${K[@]}" create secret generic soc-spire-bootstrap --from-file="$tmp/bundle.crt" --from-file="$tmp/join-token"
fi

docker run --rm -u "$LAB_UID:$LAB_GID" -e KEY_DIR=/keys -v "$PWD/.state/k8s-keys:/keys" "$IMAGE" /opt/lab/lab keys
if ! "${K[@]}" get secret soc-gateway-keys >/dev/null 2>&1; then
  d=.state/k8s-keys
  "${K[@]}" create secret generic soc-gateway-keys \
    --from-file="$d/audit.key" --from-file="$d/audit.pub" \
    --from-file="$d/analyst-a.pub" --from-file="$d/analyst-b.pub" --from-file="$d/release.pub"
fi
"${K[@]}" create secret generic soc-runner-keys --from-file=.state/k8s-keys --dry-run=client -o yaml | "${K[@]}" apply -f -

"${K[@]}" apply -f k8s/stack.yaml
# Local tag stays constant, so restart to pick up the rebuilt image.
"${K[@]}" rollout restart deployment/soc
"${K[@]}" rollout status deployment/soc --timeout=300s
"${K[@]}" exec deployment/soc -c runner -- /opt/lab/lab fga-init
echo "Lab 1 is running in namespace soc-lab."
echo "Run a demo: kubectl --context kind-$CLUSTER -n soc-lab exec deployment/soc -c runner -- /opt/lab/lab demo 1"
