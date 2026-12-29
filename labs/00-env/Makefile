SHELL := /usr/bin/env bash
CLUSTER ?= hyperscale-labs
export CLUSTER
K := kubectl --context kind-$(CLUSTER)

.PHONY: up down smoke metrics prometheus grafana debug render

up:
	GPU=$(or $(GPU),1) NVKIND=$(or $(NVKIND),0) bash up.sh

down:
	kind delete cluster --name $(CLUSTER)

smoke:
	bash smoke.sh

metrics:
	$(K) get --raw '/api/v1/namespaces/monitoring/services/monitoring-kube-prometheus-prometheus:9090/proxy/api/v1/query?query=DCGM_FI_DEV_FB_USED_BYTES' | python3 -m json.tool

prometheus:
	$(K) -n monitoring port-forward --address 127.0.0.1 svc/monitoring-kube-prometheus-prometheus 9090:9090

grafana:
	@echo "Grafana password:"
	@$(K) -n monitoring get secret monitoring-grafana -o jsonpath='{.data.admin-password}' | base64 -d; echo
	$(K) -n monitoring port-forward --address 127.0.0.1 svc/monitoring-grafana 3000:80

debug:
	-docker info --format 'default runtime: {{.DefaultRuntime}}'
	-$(K) get nodes -o wide -L nvidia.com/gpu.present
	-$(K) get pods -A -o wide
	-$(K) -n nvidia logs ds/nvidia-device-plugin --tail=50
	-$(K) -n nvidia logs ds/dcgm-exporter --tail=50
	-$(K) get events -A --sort-by=.lastTimestamp | tail -40

render:
	helm template monitoring prometheus-community/kube-prometheus-stack --version 96.11.1 -n monitoring -f monitoring-values.yaml > /tmp/labs-monitoring.yaml
	helm template nvidia-device-plugin nvdp/nvidia-device-plugin --version 0.20.2 -n nvidia -f device-plugin-values.yaml > /tmp/labs-device-plugin.yaml
	helm template dcgm-exporter gpu-helm-charts/dcgm-exporter --version 4.10.0 -n nvidia -f dcgm-values.yaml > /tmp/labs-dcgm.yaml
