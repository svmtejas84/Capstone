#!/usr/bin/env bash
# Forward test (docs/PROTOCOL_V4_FORWARD.md): pull once, build, check, score once. Run on or after 10 March 2027:
#   bash london/model/run_forward.sh            # the real forward test, window 23 Dec 2026 - 28 Feb 2027
#   bash london/model/run_forward.sh --dry-run  # no new data; 'test' = 1-22 Dec 2026 (already scored in v4)
set -euo pipefail
cd "$(dirname "$0")/../.."
export PYTHONPATH=london/.deps:bangalore
if [ "${1:-}" = "--dry-run" ]; then END=2026-12-22; SUF=fwdry; DRY=--dry-run; CHECK=--against-v4-test
else END=2027-02-28; SUF=fw; DRY=; CHECK=
  [ "$(date -u +%Y%m%d)" -ge 20270310 ] || { echo "the forward window is scored on or after 10 March 2027"; exit 1; }
  (cd bangalore && python3 scripts/pull_forward.py --end $END)
fi
# Bengaluru (primary)
(cd bangalore && PYTHONPATH=. python3 final_blr_results/journal_v4/build_data_v4_forward.py --end $END)
python3 london/model/convert_bengaluru_forward.py $DRY
export LONDON_PROTOCOL=v4_blr_$SUF
python3 london/model/check_forward_chain.py $CHECK
python3 london/model/lgbm.py --split test
python3 london/model/lgbm_departure.py --split test
python3 london/model/compare_backcast.py
# London (secondary)
(cd london/pipeline && PYTHONPATH=../.deps python3 forward_data.py all $DRY)
(cd london/model && LONDON_PROTOCOL=v4 python3 build_arrays_forward.py $DRY)
export LONDON_PROTOCOL=v4_$SUF
python3 london/model/check_forward_chain.py $CHECK
python3 london/model/lgbm.py --split test
python3 london/model/lgbm_departure.py --split test
python3 london/model/compare_backcast.py
echo FORWARD_DONE $SUF
