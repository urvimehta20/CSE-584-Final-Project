#!/usr/bin/env bash
# Paper experiments in order. Interrupted runs resume (finished datasets are skipped).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
PY="${PY:-python}"
"$PY" pilot/run_phase1.py "$@"
"$PY" pilot/run_phase2.py "$@"
"$PY" pilot/run_phase3.py "$@"
"$PY" pilot/run_phase5.py "$@"
"$PY" pilot/run_phase5b.py "$@"
echo "Reports: pilot/results/PHASE{2,3,5,5B}_REPORT.md"
