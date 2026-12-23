#!/usr/bin/env bash
# Bengaluru copy of run_v4.sh (protocol v4 amendment 1); also trains DCRNN and Graph WaveNet.
# Protocol v4 development (2025 validation only; 2026 stays locked). Restart-safe: every step skips finished cells.
#   GPU A: ST-PIGNN v2 (grid, seeds, local control)
#   GPU B: the v1 ST-PIGNN with daily lag (lr, lag stages), then the attention model (grid, seeds)
#   CPU:   simple baselines, then LightGBM (grid, seeds)
# Run from the repository root:  setsid nohup london/model/run_v4_blr.sh >> london/logs/runs/protocol_v4_blr_run.log 2>&1 &
set -uo pipefail
cd "$(dirname "$0")/../.."
export LONDON_PROTOCOL=v4_blr PYTHONPATH=london/.deps:bangalore
L=london/logs/runs
stamp() { echo "[$(date -u +%FT%TZ)] $*"; }
stamp "start"
( python -u london/model/train_v4.py --stage all >> $L/protocol_v4_blr_v2.log 2>&1; stamp "v2 exit $?" ) &
( python -u london/model/train.py --stage lr >> $L/protocol_v4_blr_training.log 2>&1 &&
  python -u london/model/train.py --stage lag >> $L/protocol_v4_blr_training.log 2>&1 &&
  python -u london/model/train_v2.py --stage grid >> $L/protocol_v4_blr_attn.log 2>&1 &&
  python -u london/model/train_v2.py --stage seeds >> $L/protocol_v4_blr_attn.log 2>&1; stamp "baseline neural exit $?" ) &
( python -u london/model/baselines.py --split validation > $L/protocol_v4_blr_baselines.log 2>&1 &&
  python -u london/model/lgbm.py --stage all >> $L/protocol_v4_blr_lgbm.log 2>&1; stamp "cpu exit $?" ) &
( python -u london/model/train_st_baselines.py --stage all >> $L/protocol_v4_blr_st.log 2>&1; stamp "st exit $?" ) &
wait
stamp "done"
