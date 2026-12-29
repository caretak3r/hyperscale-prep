#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PYTHON="${PYTHON:-.venv/bin/python}"
"$PYTHON" -m pytest -q
"$PYTHON" dataset.py
"$PYTHON" evaluate.py run --mode "${MODE:-protected}"
"$PYTHON" evaluate.py gate
