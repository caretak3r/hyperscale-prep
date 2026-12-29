SHELL := /usr/bin/env bash
.PHONY: baseline node-cpu node-gpu disk network-netem network-policy gpu cleanup

baseline:
	bash baseline.sh

node-cpu:
	bash drill-node.sh cpu $(or $(HOLD),120)

node-gpu:
	bash drill-node.sh gpu $(or $(HOLD),120)

disk:
	bash drill-disk.sh

network-netem:
	bash drill-network.sh netem $(or $(HOLD),60)

network-policy:
	bash drill-network.sh policy

gpu:
	bash drill-gpu.sh

cleanup:
	bash cleanup.sh
