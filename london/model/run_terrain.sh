#!/usr/bin/env bash
# Terrain campaign (restart-safe; every step skips finished cells). Run from the repository root:
#   setsid nohup london/model/run_terrain.sh >> london/logs/runs/terrain_campaign.log 2>&1 &
#   GPU: London ST-PIGNN (75 fits) then attention (50) | Bengaluru V5 terrain (75), in parallel
#   CPU: London LightGBM terrain (75 fits)
set -uo pipefail
cd "$(dirname "$0")/../.."
L=london/logs/runs
stamp() { echo "[$(date -u +%FT%TZ)] $*"; }
stamp "start"
( LONDON_PROTOCOL=v3 PYTHONPATH=london/.deps:bangalore python -u london/model/train_terrain.py --stage all >> $L/protocol_v3_terrain.log 2>&1; stamp "london neural exit $?" ) &
( cd bangalore && mkdir -p final_blr_results/terrain_v6/logs && PYTHONPATH=.:../london/model python -u final_blr_results/terrain_v6/train_terrain.py --stage train >> final_blr_results/terrain_v6/logs/train.log 2>&1; stamp "bengaluru exit $?" ) &
( LONDON_PROTOCOL=v3 PYTHONPATH=london/.deps:bangalore python -u london/model/lgbm_terrain.py >> $L/protocol_v3_lgbm_terrain.log 2>&1; stamp "lgbm exit $?" ) &
wait
stamp "done"
