#!/usr/bin/env bash
# Both cities, restart-safe, at most 4 GPU jobs at once (8 at once ran out of GPU memory on 23 Dec):
#   London: v2 | DCRNN+GWNet | v1 lag -> attention     (+ LightGBM on CPU, already complete)
#   Bengaluru: one chain: v2 -> DCRNN+GWNet -> v1 lr/lag -> attention   (baselines and LightGBM already complete)
cd "$(dirname "$0")/../.."
L=london/logs/runs
stamp() { echo "[$(date -u +%FT%TZ)] $*"; }
export PYTHONPATH=london/.deps:bangalore
LONDON_PROTOCOL=v4 bash london/model/run_v4.sh >> $L/protocol_v4_run.log 2>&1 &
LONDON_PROTOCOL=v4 python -u london/model/train_st_baselines.py --stage all >> $L/protocol_v4_st.log 2>&1 &
( export LONDON_PROTOCOL=v4_blr
  python -u london/model/train_v4.py --stage all >> $L/protocol_v4_blr_v2.log 2>&1; stamp "blr v2 exit $?"
  python -u london/model/train_st_baselines.py --stage all >> $L/protocol_v4_blr_st.log 2>&1; stamp "blr st exit $?"
  python -u london/model/train.py --stage lr >> $L/protocol_v4_blr_training.log 2>&1 &&
  python -u london/model/train.py --stage lag >> $L/protocol_v4_blr_training.log 2>&1 &&
  python -u london/model/train_v2.py --stage grid >> $L/protocol_v4_blr_attn.log 2>&1 &&
  python -u london/model/train_v2.py --stage seeds >> $L/protocol_v4_blr_attn.log 2>&1; stamp "blr neural exit $?" ) >> $L/protocol_v4_blr_run.log 2>&1 &
wait
