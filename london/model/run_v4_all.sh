#!/usr/bin/env bash
# Everything protocol v4 needs before the 2026 unlock, restart-safe: run_v4.sh, the published baselines, and the
# Bengaluru 2026 pull (which resumes nothing, so it only runs while its output file is missing).
cd "$(dirname "$0")/../.."
L=london/logs/runs
export LONDON_PROTOCOL=v4 PYTHONPATH=london/.deps:bangalore
london/model/run_v4.sh >> $L/protocol_v4_run.log 2>&1 &
python -u london/model/train_st_baselines.py --stage all >> $L/protocol_v4_st.log 2>&1 &
if ! ls bangalore/data/raw/stations/2026_to_*.parquet >/dev/null 2>&1; then
  ( cd bangalore && PYTHONPATH=.:$DEPS python3 -u scripts/pull_stations_2026.py --end 2026-12-22 >> logs/pull_stations_2026.log 2>&1 ) &
fi
wait
