#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

CLUSTER="${CLUSTER:-hyperscale-labs}"
GPU="${GPU:-1}"
NVKIND="${NVKIND:-0}"
export PATH="$PATH:$(go env GOPATH 2>/dev/null || echo "$HOME/go")/bin"

for c in docker kind kubectl helm python3 curl; do
  command -v "$c" >/dev/null || { echo "Missing required command: $c" >&2; exit 1; }
done
docker info >/dev/null

K=(kubectl --context "kind-$CLUSTER")
H=(--kube-context "kind-$CLUSTER")

if [[ "$GPU" == "1" ]]; then
  nvidia-smi -L
  runtime=$(docker info --format '{{.DefaultRuntime}}')
  if [[ "$runtime" != "nvidia" ]]; then
    echo "Docker default runtime is '$runtime', expected 'nvidia'. Run the host setup in the Lab 0 page." >&2
    exit 1
  fi
  docker run --rm -v /dev/null:/var/run/nvidia-container-devices/all ubuntu:24.04 nvidia-smi -L
fi

if ! kind get clusters | grep -Fxq "$CLUSTER"; then
  if [[ "$GPU" != "1" ]]; then
    kind create cluster --name "$CLUSTER" --config kind-cpu.yaml --wait 120s
  elif [[ "$NVKIND" == "1" ]]; then
    command -v nvkind >/dev/null || { echo "Install nvkind first, or run without NVKIND=1." >&2; exit 1; }
    nvkind cluster create --name "$CLUSTER" --config-template kind.yaml --wait 120s
  else
    kind create cluster --name "$CLUSTER" --config kind.yaml --wait 120s
  fi
fi

if [[ "$GPU" == "1" ]]; then
  WORKER="$CLUSTER-worker"
  # kind nodes are containers. Configure their inner containerd, as NVIDIA/nvkind
  # does, so that pods (not only the node) can see the GPU.
  if ! docker exec "$WORKER" sh -c 'command -v nvidia-ctk >/dev/null 2>&1'; then
    docker exec -i "$WORKER" bash -euo pipefail -s <<'INNER'
apt-get update
apt-get install -y gpg
curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey | gpg --dearmor --yes -o /usr/share/keyrings/nvidia-container-toolkit-keyring.gpg
curl -fsSL https://nvidia.github.io/libnvidia-container/stable/deb/nvidia-container-toolkit.list |
  sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#g' \
  > /etc/apt/sources.list.d/nvidia-container-toolkit.list
apt-get update
apt-get install -y nvidia-container-toolkit
INNER
  fi
  if ! docker exec "$WORKER" grep -q nvidia /etc/containerd/config.toml; then
    docker exec "$WORKER" nvidia-ctk runtime configure --runtime=containerd --config-source=file
    docker exec "$WORKER" systemctl restart containerd
  fi
  "${K[@]}" wait --for=condition=Ready nodes --all --timeout=180s
  "${K[@]}" apply -f runtimeclass.yaml
fi

helm repo add nvdp https://nvidia.github.io/k8s-device-plugin --force-update
helm repo add gpu-helm-charts https://nvidia.github.io/dcgm-exporter/helm-charts --force-update
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts --force-update

helm upgrade -i monitoring prometheus-community/kube-prometheus-stack \
  --version "${MONITORING_VERSION:-96.11.1}" \
  "${H[@]}" --namespace monitoring --create-namespace \
  -f monitoring-values.yaml --wait --timeout 10m
"${K[@]}" apply -f gpu-dashboard.yaml

if [[ "$GPU" == "1" ]]; then
  "${K[@]}" create namespace nvidia --dry-run=client -o yaml | "${K[@]}" apply -f -
  "${K[@]}" label namespace nvidia pod-security.kubernetes.io/enforce=privileged --overwrite
  helm upgrade -i nvidia-device-plugin nvdp/nvidia-device-plugin \
    --version "${DEVICE_PLUGIN_VERSION:-0.20.2}" \
    "${H[@]}" --namespace nvidia -f device-plugin-values.yaml --wait --timeout 5m

  count=""
  for i in $(seq 1 60); do
    count=$("${K[@]}" get node "$CLUSTER-worker" -o jsonpath='{.status.allocatable.nvidia\.com/gpu}')
    [[ -n "$count" && "$count" != "0" ]] && break
    sleep 2
  done
  if [[ -z "${count:-}" || "$count" == "0" ]]; then
    echo "The GPU worker does not advertise nvidia.com/gpu. Run make debug." >&2
    exit 1
  fi

  helm upgrade -i dcgm-exporter gpu-helm-charts/dcgm-exporter \
    --version "${DCGM_VERSION:-4.10.0}" \
    "${H[@]}" --namespace nvidia -f dcgm-values.yaml --wait --timeout 5m
  bash smoke.sh
fi
echo "Cluster $CLUSTER is ready (kubectl context kind-$CLUSTER)."
