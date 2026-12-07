#!/usr/bin/env bash
# GPU part of the terrain campaign (restart-safe). London ST-PIGNN + attention, and Bengaluru, in parallel.
set -uo pipefail
cd "$(dirname "$0")/../.."
stamp() { echo "[$(date -u +%FT%TZ)] $*"; }
( LONDON_PROTOCOL=v3 PYTHONPATH=london/.deps:bangalore python -u london/model/train_terrain.py --stage all >> london/logs/runs/protocol_v3_terrain.log 2>&1; stamp "london neural exit $?" ) &
( cd bangalore && PYTHONPATH=.:../london/model python -u final_blr_results/terrain_v6/train_terrain.py --stage train >> final_blr_results/terrain_v6/logs/train.log 2>&1; stamp "bengaluru exit $?" ) &
wait; stamp "neural done"
