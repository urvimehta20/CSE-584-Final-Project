#!/usr/bin/env bash
# Filter v2 experiments. Uses cached embeddings in data/processed (no network, CPU only, ~1 min).
set -euo pipefail
cd "$(dirname "$0")"
PY="${PY:-.venv/bin/python}"
export PYTHONPATH=src
"$PY" -W ignore src/fv2.py
"$PY" -W ignore src/fv2_sensitivity.py
"$PY" -W ignore src/fv2_stress.py | tee results/filter_v2_stress.txt
"$PY" -W ignore src/fv2_report.py > /dev/null
echo "Wrote results/FILTER_V2_REPORT.md"
