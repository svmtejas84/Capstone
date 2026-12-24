#!/usr/bin/env bash
# Protocol v4: the single 2026 scoring, after VALIDATION_SELECTION.json is committed. Usage: bash london/model/run_v4_test.sh v4|v4_blr
set -e
cd "$(dirname "$0")/../.."
export PYTHONPATH=london/.deps:bangalore PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True LONDON_PROTOCOL=$1
SEL=london/results/protocol_$1/VALIDATION_SELECTION.json
git ls-files --error-unmatch $SEL > /dev/null   # the selection must be committed
git diff --quiet HEAD -- $SEL
python3 london/model/baselines.py --split test
python3 london/model/lgbm.py --split test
python3 london/model/compare_v4.py predict --split test
python3 london/model/compare_v4.py analyze --split test
