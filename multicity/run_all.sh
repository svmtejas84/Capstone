#!/usr/bin/env bash
# The whole four-city test, unattended (multicity/PROTOCOL.md). Restart-safe: finished steps are skipped.
#   cd <worktree root> && setsid nohup bash multicity/run_all.sh >> multicity/logs/run.log 2>&1 < /dev/null &
# To stop: touch multicity/logs/STOP, then kill this script's own processes.
set -uo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH=multicity/.deps:london/.deps:bangalore PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
M=london/model; L=multicity/logs; mkdir -p $L
exec 9> $L/run.lock; flock -n 9 || { echo "already running"; exit 0; }
stamp() { echo "[$(date -u +%FT%TZ)] $*"; }
try() {  # try <log> <command...>: up to 8 attempts, resuming each time
  local log=$1; shift
  for k in $(seq 1 8); do
    [ -e $L/STOP ] && return 1
    "$@" >> "$log" 2>&1 9>&- && return 0
    stamp "attempt $k failed: $*"; sleep 120
  done; return 1
}
# cities.txt lists the cities to train, one per line. Nothing is selected or scored until all four are listed (amendment 2).
mapfile -t CITIES < <(grep -v "^#" multicity/cities.txt)
gpu_chain() {  # one city: both ST-PIGNN architectures, then DCRNN and Graph WaveNet
  export LONDON_PROTOCOL=v4_$1
  try $L/$1_transformer.log python -u $M/train_v4.py --stage grid &&
  try $L/$1_transformer.log python -u $M/train_v4.py --stage seeds &&
  try $L/$1_ginegru.log python -u $M/train.py --stage lr &&
  try $L/$1_ginegru.log python -u $M/train.py --stage lag &&
  try $L/$1_st.log python -u $M/train_st_baselines.py --stage all && touch $L/$1_GPU_DONE; stamp "$1 gpu chain exit $?"
}
cpu_chain() {
  for c in "${CITIES[@]}"; do
    export LONDON_PROTOCOL=v4_$c
    try $L/${c}_cpu.log python -u $M/baselines.py --split validation && try $L/${c}_cpu.log python -u $M/lgbm.py --stage all && touch $L/${c}_CPU_DONE
    stamp "$c cpu chain exit $?"
  done
}
stamp "start $(git rev-parse HEAD)"
stamp "cities: ${CITIES[*]}"
try $L/pull.log python -u multicity/pull_openaq.py --network "${CITIES[@]^}" || { stamp "PULL FAILED"; exit 1; }
for c in "${CITIES[@]}"; do
  [ -e london/results/protocol_v4_$c/arrays_summary.json ] || try $L/build.log python -u multicity/build_arrays.py $c || { stamp "BUILD FAILED $c"; exit 1; }
done
stamp "arrays ready"
# two GPU chains; cities 1 and 3 in one, 2 and 4 in the other
( for i in 0 2; do [ -n "${CITIES[$i]:-}" ] && gpu_chain "${CITIES[$i]}"; done ) &
( for i in 1 3; do [ -n "${CITIES[$i]:-}" ] && gpu_chain "${CITIES[$i]}"; done ) & cpu_chain & wait
for c in "${CITIES[@]}"; do
  [ -e $L/${c}_GPU_DONE ] && [ -e $L/${c}_CPU_DONE ] || { stamp "TRAINING INCOMPLETE $c"; exit 1; }
done
[ "${#CITIES[@]}" = 4 ] || { stamp "TRAINED ${CITIES[*]}; waiting for the data-rich cities in cities.txt. Rerun after they are added."; exit 0; }
# all four cities are selected, frozen and committed before any test period is unlocked
for c in "${CITIES[@]}"; do
  export LONDON_PROTOCOL=v4_$c
  try $L/select.log python -u multicity/score.py predict validation && try $L/select.log python -u multicity/score.py analyze validation &&
    try $L/select.log python -u multicity/score.py select || { stamp "SELECTION FAILED $c"; exit 1; }
done
S=$(for c in "${CITIES[@]}"; do echo london/results/protocol_v4_$c/VALIDATION_SELECTION.json; done)
if ! git ls-files --error-unmatch $S > /dev/null 2>&1; then
  git add -f $S multicity/results/*_validation.* && git commit -q -m "Four-city test: selections frozen on validation, before any test period is scored

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_017cXAzFeUmYjrrm3pJA7kKr" -- $S multicity/results || { stamp "COMMIT FAILED"; exit 1; }
fi
git diff --quiet HEAD -- $S || { stamp "SELECTION CHANGED AFTER THE FREEZE"; exit 1; }
git push -q origin HEAD:claude/project-thread-1c0yly || stamp "push failed; the freeze is committed locally"
for c in "${CITIES[@]}"; do
  export LONDON_PROTOCOL=v4_$c
  try $L/test.log python -u $M/baselines.py --split test && try $L/test.log python -u $M/lgbm.py --split test &&
    try $L/test.log python -u multicity/score.py predict test && try $L/test.log python -u multicity/score.py analyze test || { stamp "TEST FAILED $c"; exit 1; }
done
python multicity/score.py verdict && stamp "DONE"
