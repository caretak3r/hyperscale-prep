SHELL := /usr/bin/env bash
LAB_UID := $(shell id -u)
LAB_GID := $(shell id -g)
export LAB_UID LAB_GID
ifeq ($(REFERENCE),1)
export BUILD_TAGS := solution
export BUILD_VARIANT := reference
else
export BUILD_TAGS :=
export BUILD_VARIANT := current
endif

RUN := docker compose run --rm --no-deps -T runner /opt/lab/$(or $(AS),agent-a)
CLUSTER ?= hyperscale-labs

.PHONY: build test test-reference test-todo up down clean reset logs demo-1 demo-2 demo-3 autonomy verify-audit check-baseline k8s-up k8s-down

build:
	go build ./...

test:
	go test ./internal/soc -run '$(or $(T),.)' -count=1

test-reference:
	go test -tags solution ./internal/soc -count=1

up:
	REFERENCE=$(or $(REFERENCE),0) bash up.sh

# Stop containers and keep audit data, keys, and service state.
down:
	docker compose down

# Delete this lab's containers, volumes, keys, and audit data.
clean:
	docker compose --profile tools down --volumes
	rm -rf .state bin

logs:
	docker compose logs --tail=80 -f gateway1 gateway2

demo-1:
	docker compose run --rm --no-deps -T runner /opt/lab/lab demo 1

demo-2:
	docker compose run --rm --no-deps -T runner /opt/lab/lab demo 2

demo-3:
	docker compose run --rm --no-deps -T runner /opt/lab/lab demo 3

autonomy:
	docker compose run --rm --no-deps -T runner /opt/lab/lab demo autonomy

check-baseline:
	docker compose run --rm --no-deps -T runner /opt/lab/lab call -open -tool query_siem -resource ws-tenant-a -case baseline

call:
	$(RUN) $(ARGS)

verify-audit:
	docker compose run --rm --no-deps -T runner /opt/lab/verify-audit

k8s-up:
	CLUSTER=$(CLUSTER) bash k8s/up.sh

k8s-down:
	kubectl --context kind-$(CLUSTER) delete namespace soc-lab --ignore-not-found
