# Lesson 94 lab. REFERENCE=1 runs reference/solution.py instead of exercises.py.
REFERENCE ?= 0
export LAB_REFERENCE := $(REFERENCE)
PY ?= python3

.PHONY: test test-reference list baseline drill security sre clean

test:
	$(PY) lab.py test

test-reference:
	LAB_REFERENCE=1 $(PY) lab.py test

list:
	$(PY) lab.py list

baseline drill security sre:
	$(PY) lab.py run $@

clean:
	rm -rf .state __pycache__ reference/__pycache__

lint:
	$(PY) -m py_compile *.py reference/*.py

.PHONY: lint
