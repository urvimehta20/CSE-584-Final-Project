#!/usr/bin/env bash
# Phase 1: foundation. Run from anywhere:
#   bash pilot/run_phase1.sh --smoke        # ~1,000 docs per BEIR dataset, minutes
#   bash pilot/run_phase1.sh                # full run (CQADupStack embedding is the long step)
#   nohup bash pilot/run_phase1.sh > pilot/logs/phase1_full.log 2>&1 &   # full run in background
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH=src
export TOKENIZERS_PARALLELISM=false

SMOKE_ARGS=()
TAG=""
if [[ "${1:-}" == "--smoke" ]]; then
  SMOKE_ARGS=(--smoke "${2:-1000}")
  TAG="_smoke"
fi
mkdir -p logs

echo "== [1/5] Export ClimRetrieve to BEIR format (R, G_annotated, G_full)"
python src/data_beir.py export-climretrieve

echo "== [2/5] Download BEIR datasets (skipped if already present)"
python src/data_beir.py download scifact cqadupstack

echo "== [3/5] ClimRetrieve embeddings: import existing bge-small arrays into the cache"
python src/embed_cache.py --dataset climretrieve/R climretrieve/G_annotated climretrieve/G_full

echo "== [4/5] Embed SciFact and CQADupStack with bge-small  (log: logs/phase1_embed${TAG}.log)"
python src/embed_cache.py --dataset scifact cqadupstack --model bge-small ${SMOKE_ARGS[@]+"${SMOKE_ARGS[@]}"} \
  2>&1 | tee "logs/phase1_embed${TAG}.log"

echo "== [5/5] Acceptance checks"
python src/phase1_checks.py ${SMOKE_ARGS[@]+"${SMOKE_ARGS[@]}"} --verify-import
echo "Done. Send back results/phase1_checks${TAG}.txt and results/phase1_summary${TAG}.json"
