#!/usr/bin/env bash
# Departure-from-normal model and its controls, both cities (post-hoc, validation selection). Restart-safe.
cd "$(dirname "$0")/../.."
export PYTHONPATH=london/.deps:bangalore PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
LOG=london/logs/departure; mkdir -p $LOG
city() {
  local p=$1
  LONDON_PROTOCOL=$p python3 london/model/departure.py --stage grid >> $LOG/${p}_grid.log 2>&1 || exit 1
  for arm in full nograph shufwind; do
    LONDON_PROTOCOL=$p python3 london/model/departure.py --stage seeds --arms $arm >> $LOG/${p}_seeds_$arm.log 2>&1 &
    [ "$p" = v4_blr ] && wait
  done
  wait; echo "$p neural finished" >> $LOG/status.log
}
(LONDON_PROTOCOL=v4_blr python3 london/model/lgbm_departure.py >> $LOG/v4_blr_lgbm.log 2>&1; LONDON_PROTOCOL=v4 python3 london/model/lgbm_departure.py >> $LOG/v4_lgbm.log 2>&1; echo "lgbm finished" >> $LOG/status.log) &
city v4_blr &
city v4 &
wait
