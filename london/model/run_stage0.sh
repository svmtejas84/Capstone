#!/usr/bin/env bash
# Stage 0 wind check, start to finish, unattended. Restart-safe: finished cells are skipped, an interrupted cell resumes
# from its last epoch. Launch detached from the repository root, so it does not depend on any session staying open:
#   setsid nohup bash london/model/run_stage0.sh >> london/logs/runs/stage0_run.log 2>&1 < /dev/null &
# WORKERS (default 1) sets how many trainings share the GPU. To stop: touch london/logs/runs/stage0_STOP, then kill the workers.
set -uo pipefail
cd "$(dirname "$0")/../.."
export LONDON_PROTOCOL=v4 PYTHONPATH=london/.deps:bangalore PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
L=london/logs/runs; mkdir -p "$L"
S=london/model/stage0_controls.py
exec 9> "$L/stage0_run.lock"
flock -n 9 || { echo "stage 0 is already running"; exit 0; }
stamp() { echo "[$(date -u +%FT%TZ)] $*"; }
stamp "start, commit $(git rev-parse HEAD), workers ${WORKERS:-1}"
for attempt in $(seq 1 12); do
  [ -e "$L/stage0_STOP" ] && { stamp "stop file found"; exit 0; }
  pids=()
  for w in $(seq 1 "${WORKERS:-1}"); do
    python -u $S train >> "$L/stage0_train_$w.log" 2>&1 9>&- &
    pids+=($!); sleep 20
  done
  ok=1; for p in "${pids[@]}"; do wait "$p" || ok=0; done
  stamp "attempt $attempt ended (ok=$ok), finished cells $(python $S status 2>/dev/null)"
  [ "$ok" = 1 ] && break
  sleep 300
done
[ "$ok" = 1 ] || { stamp "GAVE UP after repeated failures, see $L/stage0_train_*.log"; exit 1; }
python -u $S predict && python -u $S analyze && stamp "DONE" || { stamp "SCORING FAILED"; exit 1; }
