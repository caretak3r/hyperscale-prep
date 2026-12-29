SHELL := /usr/bin/env bash
.PHONY: setup setup-serving data test test-reference baseline sft sft-stop sft-resume evaluate rl-weak rl-strict teacher distill export serve reward-demo load mock mock-load cost k8s-up k8s-down

REFERENCE ?= 0
export LAB_REFERENCE := $(REFERENCE)
PY := .venv/bin/python
CLUSTER ?= hyperscale-labs
K := kubectl --context kind-$(CLUSTER)
# VERIFIER=docker runs the verifier in a locked-down container. VERIFIER=local is a plain subprocess.
VERIFIER ?= docker
export VERIFIER

setup:
	uv venv .venv --python 3.13
	uv pip install --python .venv/bin/python --torch-backend=auto -r requirements.txt
	uv pip freeze --python .venv/bin/python > .venv/installed.txt
	docker pull python:3.13-slim

setup-serving:
	uv venv .venv-serving --python 3.13
	uv pip install --python .venv-serving/bin/python vllm==0.36.0

data:
	$(PY) data.py

test:
	$(PY) -m pytest -q $(if $(T),-k $(T),)

test-reference:
	LAB_REFERENCE=1 $(PY) -m pytest -q $(if $(T),-k $(T),)

baseline:
	$(PY) train.py evaluate --name base --data .state/test.jsonl

sft:
	$(PY) train.py train --stage sft --name sft --steps $(or $(STEPS),60) $(ARGS)

# Stop cleanly after half the steps to practice checkpoint resume.
sft-stop:
	$(PY) train.py train --stage sft --name sft --steps $(or $(STEPS),60) --stop-after $(or $(STOP_AFTER),30) $(ARGS)

sft-resume:
	$(PY) train.py train --stage sft --name sft --steps $(or $(STEPS),60) --resume $(ARGS)

evaluate:
	$(PY) train.py evaluate --adapter $$($(PY) train.py latest $(or $(RUN),sft)) --name $(or $(RUN),sft) --data .state/test.jsonl

rl-weak:
	$(PY) train.py train --stage rl --name rl-weak --init $$($(PY) train.py latest sft) --steps $(or $(STEPS),20) --reward weak $(ARGS)

rl-strict:
	$(PY) train.py train --stage rl --name rl-strict --init $$($(PY) train.py latest sft) --steps $(or $(STEPS),20) --reward strict $(ARGS)

teacher:
	$(PY) train.py evaluate --adapter $$($(PY) train.py latest rl-strict) --data .state/train.jsonl --limit $(or $(LIMIT),120) --name teacher-train --distill

distill:
	$(PY) train.py train --stage distill --name distill --steps $(or $(STEPS),60) $(ARGS)

export:
	$(PY) train.py export --adapter $$($(PY) train.py latest $(or $(RUN),distill)) --output .state/merged

serve:
	.venv-serving/bin/vllm serve .state/merged --served-model-name soc-model --host 127.0.0.1 --port 8000 --dtype bfloat16 --max-model-len 1024 --gpu-memory-utilization 0.80 --max-num-seqs 16 --no-enable-prefix-caching

reward-demo:
	$(PY) reward_demo.py

load:
	$(PY) loadtest.py $(ARGS)

mock:
	$(PY) mock_vllm.py

mock-load:
	$(PY) loadtest.py --url http://127.0.0.1:8001 --mock --concurrency 1,2 --requests 4

cost:
	$(PY) report.py --gpu-hour $(or $(GPU_HOUR),0.50) $(ARGS)

k8s-up:
	CLUSTER=$(CLUSTER) bash k8s/up.sh

k8s-down:
	$(K) delete namespace soc-serving --ignore-not-found
	$(K) -n monitoring delete prometheusrule soc-gpu-temperature --ignore-not-found
