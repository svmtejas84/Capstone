#!/usr/bin/env bash
# Protocol v4 amendment 2: out-of-fold LightGBM, then the hybrid grid and seeds, both cities in parallel.
# Restart-safe: every stage skips finished cells. Usage: bash london/model/run_v4_hybrid.sh
cd "$(dirname "$0")/../.."
export PYTHONPATH=london/.deps:bangalore PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
LOG=london/logs/v4_hybrid; mkdir -p $LOG
city() {
  local p=$1
  LONDON_PROTOCOL=$p python3 london/model/lgbm_oof.py >> $LOG/${p}_oof.log 2>&1 || exit 1
  LONDON_PROTOCOL=$p python3 london/model/hybrid.py --stage grid >> $LOG/${p}_grid.log 2>&1 || exit 1
  for arm in hv2 hv2_local hattn; do
    LONDON_PROTOCOL=$p python3 london/model/hybrid.py --stage seeds --arms $arm >> $LOG/${p}_seeds_$arm.log 2>&1 &
    [ "$p" = v4_blr ] && wait
  done
  wait
  echo "$p finished" >> $LOG/status.log
}
city v4_blr &
city v4 &
wait
