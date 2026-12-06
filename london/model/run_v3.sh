#!/usr/bin/env bash
# Protocol v3 training pipeline up to (not including) the 2025 unlock. Restart-safe: every step skips finished work.
#   GPU, in order: GINEConv-GRU stages (lr, graph, lag, cross, fairness), then attention (grid, seeds, self)
#   CPU, in parallel: baselines on 2024 validation, then LightGBM (grid, seeds)
#   Then: validation predictions and validation comparisons. 2025 stays locked.
# Run from the repository root:  setsid nohup london/model/run_v3.sh >> london/logs/runs/protocol_v3_run.log 2>&1 &
set -euo pipefail
cd "$(dirname "$0")/../.."
export LONDON_PROTOCOL=v3 PYTHONPATH=london/.deps:bangalore
L=london/logs/runs
stamp() { echo "[$(date -u +%FT%TZ)] $*"; }

stamp "CPU: baselines (2024 validation), then LightGBM"
( python -u london/model/baselines.py --split validation > $L/protocol_v3_baselines.log 2>&1 &&
  python -u london/model/lgbm.py --stage all >> $L/protocol_v3_lgbm.log 2>&1 ) &
CPU=$!

stamp "GPU: GINEConv-GRU stages"
python -u london/model/train.py --stage all >> $L/protocol_v3_training.log 2>&1
stamp "GPU: attention"
python -u london/model/train_v2.py --stage all >> $L/protocol_v3_attn.log 2>&1

stamp "waiting for CPU jobs"; wait $CPU
stamp "validation predictions and comparisons"
python -u london/model/score_test.py --split validation >> $L/protocol_v3_training.log 2>&1
python -u london/model/compare_v2.py predict --split validation >> $L/protocol_v3_attn.log 2>&1
python -u london/model/analyze.py --split validation > $L/protocol_v3_analyze_validation.log 2>&1
python -u london/model/compare_v2.py analyze --split validation >> $L/protocol_v3_analyze_validation.log 2>&1
stamp "done; next: compare_v2.py select --write, commit and push, then score 2025"
