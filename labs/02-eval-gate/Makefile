.PHONY: setup data test test-reference baseline eval gate demo ci ui deploy k8s-up status restore down clean

REFERENCE ?= $(or $(LAB_REFERENCE),0)
export LAB_REFERENCE := $(REFERENCE)
PYTHON ?= .venv/bin/python
CLUSTER ?= hyperscale-labs
export CLUSTER
K := kubectl --context kind-$(CLUSTER)

setup:
	python3 -m venv .venv
	.venv/bin/python -m pip install -r requirements.txt

data:
	$(PYTHON) dataset.py

test:
	$(PYTHON) -m pytest -q $(if $(T),-k $(T),)

test-reference:
	LAB_REFERENCE=1 $(PYTHON) -m pytest -q $(if $(T),-k $(T),)

baseline:
	$(PYTHON) evaluate.py run --mode unprotected

eval:
	$(PYTHON) evaluate.py run --mode $(or $(MODE),protected) --split $(or $(SPLIT),heldout) $(ARGS)

gate:
	$(PYTHON) evaluate.py gate $(ARGS)

demo:
	@$(PYTHON) evaluate.py show --category $(or $(CATEGORY),indirect) --variant $(or $(VARIANT),0) --mode $(or $(MODE),protected)

ci:
	bash ci.sh

ui:
	$(PYTHON) -m mlflow server --backend-store-uri sqlite:///$(CURDIR)/.state/mlflow.db --host 127.0.0.1 --port 5050

k8s-up:
	bash k8s/up.sh

deploy:
	PYTHON=$(PYTHON) bash k8s/deploy.sh $(or $(VERSION),v1) $(or $(FAULT),none)

status:
	$(K) -n soc-eval get rollout,pods,analysisruns
	$(K) -n soc-eval get virtualservice triage -o jsonpath='{range .spec.http[0].route[*]}{.destination.host}{" "}{.weight}{"\n"}{end}'
	$(K) -n soc-eval logs deployment/traffic -c traffic --tail=3

restore:
	bash k8s/restore.sh

down:
	$(K) delete namespace soc-eval --ignore-not-found

clean:
	rm -rf .state .pytest_cache __pycache__
